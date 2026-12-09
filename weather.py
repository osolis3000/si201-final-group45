import sqlite3
import requests

DB_NAME = "project.sqlite"
BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Fixed 30-day historical window (November 2026)
START_DATE = "2026-11-01"
END_DATE = "2026-11-30"
BATCH_LIMIT = 25


def create_weather_table():
    """Creates the Weather table linked to Countries via integer country_id."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Weather (
            weather_id INTEGER PRIMARY KEY,
            country_id INTEGER UNIQUE NOT NULL,
            avg_temp_c REAL NOT NULL,
            max_temp_c REAL NOT NULL,
            min_temp_c REAL NOT NULL,
            FOREIGN KEY (country_id)
                REFERENCES Countries(country_id)
        )
    """)

    conn.commit()
    conn.close()


def get_unprocessed_countries(limit=BATCH_LIMIT):
    """Selects up to 25 countries that do not yet have weather data stored."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    cur.execute("""
        SELECT c.country_id, c.latitude, c.longitude
        FROM Countries c
        LEFT JOIN Weather w ON c.country_id = w.country_id
        WHERE w.country_id IS NULL
          AND c.latitude IS NOT NULL
          AND c.longitude IS NOT NULL
        ORDER BY c.country_id ASC
        LIMIT ?
    """, (limit,))

    rows = cur.fetchall()
    conn.close()
    return rows


def fetch_historical_weather(country_batch):
    """
    Calls Open-Meteo Archive API for a batch of up to 25 (country_id, lat, lon) tuples.
    Returns a list of tuples: (country_id, avg_temp_c, max_temp_c, min_temp_c).
    """
    if not country_batch:
        return []

    latitudes = ",".join(str(row[1]) for row in country_batch)
    longitudes = ",".join(str(row[2]) for row in country_batch)

    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min",
        "timezone": "UTC"
    }

    response = requests.get(BASE_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    # Open-Meteo returns a dict when 1 coordinate is passed, or a list of dicts for multiple
    locations_data = data if isinstance(data, list) else [data]

    results = []
    for (country_id, _, _), loc in zip(country_batch, locations_data):
        daily = loc.get("daily", {})
        means = [t for t in daily.get("temperature_2m_mean", []) if t is not None]
        maxes = [t for t in daily.get("temperature_2m_max", []) if t is not None]
        mins = [t for t in daily.get("temperature_2m_min", []) if t is not None]

        if not means or not maxes or not mins:
            continue

        avg_temp = round(sum(means) / len(means), 2)
        max_temp = round(max(maxes), 2)
        min_temp = round(min(mins), 2)

        results.append((country_id, avg_temp, max_temp, min_temp))

    return results


def store_weather(weather_records):
    """Inserts up to 25 weather records into the Weather table."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    rows_added = 0

    for record in weather_records:
        if rows_added >= BATCH_LIMIT:
            break

        cur.execute("""
            INSERT OR IGNORE INTO Weather
            (country_id, avg_temp_c, max_temp_c, min_temp_c)
            VALUES (?, ?, ?, ?)
        """, record)

        if cur.rowcount > 0:
            rows_added += 1

    cur.execute("SELECT COUNT(*) FROM Weather")
    total_rows = cur.fetchone()[0]

    conn.commit()
    conn.close()

    print(f"Weather rows added this run: {rows_added}")
    print(f"Total Weather rows in database: {total_rows}")


def main():
    create_weather_table()
    batch = get_unprocessed_countries(BATCH_LIMIT)

    if not batch:
        print("No new countries available to process. Run countries.py first or collection is complete.")
        return

    weather_records = fetch_historical_weather(batch)
    store_weather(weather_records)


if __name__ == "__main__":
    main()