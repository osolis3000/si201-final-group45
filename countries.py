import requests
import sqlite3
import os

BASE_URL = "https://api.restcountries.com/countries/v5"

def get_countries(offset=0):
    """
    Retrieve up to 25 countries from REST Countries API.

    Args:
        offset (int): num of API records to skip.

    Returns:
        list: list of country dictionaries.
    """

    headers = {
        "Authorization": "Bearer " + os.environ["REST_COUNTRIES_API_KEY"]
    }

    params = {
        "limit": 25,
        "offset": offset
    }

    response = requests.get(
        BASE_URL, headers=headers, params=params, timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return data["data"]["objects"]

def create_tables():
    """
    Create the Regions and Countries tables in project.sqlite
    if they do not already exist.

    The tables are connected through an integer region_id.

    Returns:
        None
    """
    conn = sqlite3.connect("project.sqlite")
    cur = conn.cursor()

    cur.execute("PRAGMA foreign_keys = ON")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Regions (
            region_id INTEGER PRIMARY KEY,
            region_name TEXT UNIQUE NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS Countries (
            country_id INTEGER PRIMARY KEY,
            country_name TEXT UNIQUE NOT NULL,
            country_code TEXT UNIQUE NOT NULL,
            region_id INTEGER NOT NULL,
            area REAL,
            capital TEXT,
            latitude REAL,
            longitude REAL,
            FOREIGN KEY (region_id)
                REFERENCES Regions(region_id)
        )
    """)

    conn.commit()
    conn.close()

def store_countries(countries):
    """
    Extract and store country information in the database.
    Skip duplicate / incomplete records and limit each 
    execution to max of 25 new database rows.

    Args:
        countries (list): list of country dictionaries.

    Returns:
        int: total num of new rows inserted.
    """
    conn = sqlite3.connect("project.sqlite")
    cur = conn.cursor()

    cur.execute("PRAGMA foreign_keys = ON")

    rows_added = 0
    countries_added = 0

    for country in countries:

        name = country["names"]["common"]
        code = country["codes"]["alpha_3"]
        region = country["region"]
        area = country["area"]["kilometers"]

        capitals = country.get("capitals") or []

        if not code or not capitals:
            continue

        coordinates = capitals[0].get("coordinates") or {}

        latitude = coordinates.get("lat")
        longitude = coordinates.get("lng")

        if latitude is None or longitude is None:
            continue

        if not region or not area or area <= 0:
            continue

        capital = capitals[0]["name"]

        cur.execute("""
            SELECT country_id FROM Countries
            WHERE country_code = ?
        """, (code,))

        if cur.fetchone() is not None:
            continue

        cur.execute("""
            SELECT region_id FROM Regions
            WHERE region_name = ?
        """, (region,))

        result = cur.fetchone()

        if result is None:
            rows_needed = 2
        else:
            rows_needed = 1

        if rows_added + rows_needed > 25:
            break

        if result is None:
            cur.execute("""
                INSERT INTO Regions (region_name)
                VALUES (?)
            """, (region,))

            region_id = cur.lastrowid
            rows_added += 1

        else:
            region_id = result[0]

        cur.execute("""
            INSERT INTO Countries
            (country_name, country_code, region_id,
             area, capital, latitude, longitude)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, code, region_id, area,
              capital, latitude, longitude))

        rows_added += 1
        countries_added += 1

    conn.commit()
    conn.close()

    print("Countries added:", countries_added)
    print("Total rows added:", rows_added)

    return rows_added

def main():
    """
    Create database tables, retrieve country data,
    use paganation to locate new records to store.

    Returns:
        None
    """
    create_tables()

    offset = 0

    while True:
        countries = get_countries(offset)

        if not countries:
            print("No more countries available.")
            break

        rows_added = store_countries(countries)

        if rows_added > 0:
            break

        offset += 25 

if __name__ == "__main__":
    main()