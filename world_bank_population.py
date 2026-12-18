"""
Name: Romello Thompson
UMID: 84397784
AI Usage: google gemini for getting the code for the project running and for the code to fetch the data from the World Bank API


SI 201 Final Project - : World Bank API Collector
Fetches population statistics (indicator: SP.POP.TOTL) from the World Bank API v2
and stores them in the shared SQLite database, limited to 25 new records per run.
"""

import sqlite3
import requests
from typing import List, Tuple, Optional

DB_PATH = "project.sqlite"
WB_BASE_URL = "https://api.worldbank.org/v2"
INDICATOR = "SP.POP.TOTL"  # Total Population
MAX_RECORDS_PER_RUN = 25


def init_world_bank_table(conn: sqlite3.Connection) -> None:
    """
    Create the world_bank_population table if it does not exist.
    Uses an integer foreign key (country_id) to link to the shared Countries table
    without duplicating country name or region strings.
    """
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS world_bank_population (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_id INTEGER NOT NULL UNIQUE,
            year INTEGER NOT NULL,
            population INTEGER NOT NULL,
            FOREIGN KEY (country_id) REFERENCES Countries(country_id)
        )
    """)
    conn.commit()


def get_countries_missing_population(
    conn: sqlite3.Connection, limit: int = MAX_RECORDS_PER_RUN
) -> List[Tuple[int, str]]:
    """
    Select up to `limit` countries from the shared `Countries` table that do not
    yet have a record in `world_bank_population`.
    Returns a list of (country_id, country_code) tuples.
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.country_id, c.country_code
        FROM Countries c
        LEFT JOIN world_bank_population wb ON c.country_id = wb.country_id
        WHERE wb.country_id IS NULL AND c.country_code IS NOT NULL
        ORDER BY c.country_id ASC
        LIMIT ?
    """, (limit,))
    return cursor.fetchall()


def fetch_latest_population(iso_code: str) -> Optional[Tuple[int, int]]:
    """
    Query the World Bank API v2 for the most recent non-null population figure
    for a given ISO-2 or ISO-3 country code.
    Returns (year, population) or None if unavailable.
    """
    url = f"{WB_BASE_URL}/country/{iso_code}/indicator/{INDICATOR}"
    params = {
        "format": "json",
        "per_page": 10,  # Fetch last ~10 years to find most recent non-null value
        "mrv": 5,        # Most recent 5 values
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # World Bank v2 returns [metadata, data_list]
        if not isinstance(data, list) or len(data) < 2 or not data[1]:
            return None

        for entry in data[1]:
            val = entry.get("value")
            year = entry.get("date")
            if val is not None and year is not None:
                return int(year), int(val)

    except (requests.RequestException, ValueError, TypeError) as e:
        print(f"  [!] Error fetching {iso_code}: {e}")

    return None


def fetch_all_populations() -> dict:
    """
    Fetch the latest population for all countries in a SINGLE API request.
    Returns a dict mapping iso_code (e.g. 'USA') -> (year, population).
    """
    url = f"{WB_BASE_URL}/country/all/indicator/{INDICATOR}"
    params = {
        "format": "json",
        "per_page": 350,
        "mrv": 1,  # Most recent value only
    }
    response = requests.get(url, params=params, timeout=45)
    response.raise_for_status()
    data = response.json()

    pop_map = {}
    if isinstance(data, list) and len(data) >= 2 and data[1]:
        for entry in data[1]:
            iso3 = entry.get("countryiso3code")
            val = entry.get("value")
            year = entry.get("date")
            if iso3 and val is not None and year is not None:
                pop_map[iso3.upper()] = (int(year), int(val))
    return pop_map


def collect_and_store_population_data(db_path: str = DB_PATH) -> int:
    conn = sqlite3.connect(db_path)
    init_world_bank_table(conn)

    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM world_bank_population")
    print(f"Current World Bank records in DB: {cursor.fetchone()[0]}")

    targets = get_countries_missing_population(conn, limit=MAX_RECORDS_PER_RUN)
    if not targets:
        print("All countries in the database already have World Bank population data!")
        conn.close()
        return 0

    print("Fetching population data from World Bank API (single bulk request)...")
    try:
        pop_map = fetch_all_populations()
    except (requests.RequestException, ValueError) as e:
        print(f"  [!] Bulk API request failed: {e}")
        conn.close()
        return 0

    inserted = 0
    for country_id, iso_code in targets:
        result = pop_map.get(iso_code.upper())
        if result is None:
            print(f"  [-] No population data found for {iso_code} (country_id={country_id})")
            continue

        year, population = result
        cursor.execute("""
            INSERT OR IGNORE INTO world_bank_population (country_id, year, population)
            VALUES (?, ?, ?)
        """, (country_id, year, population))

        if cursor.rowcount > 0:
            inserted += 1
            print(f"  [+] Added {iso_code} (id={country_id}): {population:,} ({year})")

    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM world_bank_population")
    print(f"\nRun complete: {inserted} new records added. Total records: {cursor.fetchone()[0]}")
    conn.close()
    return inserted


if __name__ == "__main__":
    collect_and_store_population_data()
