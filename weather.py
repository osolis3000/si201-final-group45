import os
import sqlite3
import requests

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
DB_NAME = "project.sqlite"
START_DATE = "2026-11-01"
END_DATE = "2026-11-30"
BATCH_LIMIT = 25


def set_up_database(db_name):
    """
    Sets up a SQLite database connection and cursor (from HW7 pattern).
    """
    path = os.path.dirname(os.path.abspath(__file__))
    conn = sqlite3.connect(os.path.join(path, db_name))
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")
    return cur, conn


def set_up_weather_table(cur, conn):
    
    # Creates the Weather table with a foreign key referencing Countries(country_id).
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Weather (
            country_id INTEGER PRIMARY KEY,
            avg_temp_c REAL,
            max_temp_c REAL,
            min_temp_c REAL,
            FOREIGN KEY (country_id)
                REFERENCES Countries(country_id)
        )
    """)
    conn.commit()


def get_unprocessed_countries(cur, limit=BATCH_LIMIT):
    
    # Selects up to `limit` countries from Countries that do not yet have a row in Weather.
    
    cur.execute("""
        SELECT c.country_id, c.latitude, c.longitude
        FROM Countries c
        LEFT JOIN Weather w ON c.country_id = w.country_id
        WHERE w.country_id IS NULL
          AND c.latitude IS NOT NULL
          AND c.longitude IS NOT NULL
        LIMIT ?
    """, (limit,))
    return cur.fetchall()


def fetch_historical_weather(country_batch):
    
    # Sends a bulk GET request to Open-Meteo for a batch of capital coordinates
    # and returns a list of (country_id, avg_temp_c, max_temp_c, min_temp_c) tuples.
    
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
        "timezone": "UTC",
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        print(f"API request failed: {exc}")
        return []

    # Open-Meteo returns a dict for 1 location and a list of dicts for multiple locations
    results_list = data if isinstance(data, list) else [data]
    weather_records = []

    for (country_id, _, _), location_data in zip(country_batch, results_list):
        daily = location_data.get("daily", {})
        means = [t for t in daily.get("temperature_2m_mean", []) if t is not None]
        maxes = [t for t in daily.get("temperature_2m_max", []) if t is not None]
        mins = [t for t in daily.get("temperature_2m_min", []) if t is not None]

        if not means or not maxes or not mins:
            continue

        avg_temp = round(sum(means) / len(means), 2)
        max_temp = round(max(maxes), 2)
        min_temp = round(min(mins), 2)
        weather_records.append((country_id, avg_temp, max_temp, min_temp))

    return weather_records


def store_weather(weather_records, cur, conn, limit=BATCH_LIMIT):
    
    # Inserts up to `limit` (max 25) weather records into the Weather table
    # using INSERT OR IGNORE and explicit rowcount tracking.
    
    rows_added = 0
    for record in weather_records:
        cur.execute("""
            INSERT OR IGNORE INTO Weather
            (country_id, avg_temp_c, max_temp_c, min_temp_c)
            VALUES (?, ?, ?, ?)
        """, record)

        if cur.rowcount > 0:
            rows_added += 1
        if rows_added >= limit:
            break

    conn.commit()
    print("Weather rows added:", rows_added)
    return rows_added


def main():
    cur, conn = set_up_database(DB_NAME)
    set_up_weather_table(cur, conn)

    country_batch = get_unprocessed_countries(cur, BATCH_LIMIT)
    if not country_batch:
        print("All available countries already have weather records.")
        conn.close()
        return

    weather_records = fetch_historical_weather(country_batch)
    store_weather(weather_records, cur, conn, BATCH_LIMIT)
    conn.close()


if __name__ == "__main__":
    main()