import requests
import sqlite3
import os

BASE_URL = "https://api.restcountries.com/countries/v5"

def get_countries():
    headers = {
        "Authorization": "Bearer " + os.environ["REST_COUNTRIES_API_KEY"]
    }

    params = {
        "limit": 25
    }

    response = requests.get(
        BASE_URL, headers=headers, params=params, timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return data["data"]["objects"]


def main():
    create_tables()

    countries = get_countries()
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

        print(name, code, region, area, capital, latitude, longitude)

def create_tables():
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

if __name__ == "__main__":
    main()