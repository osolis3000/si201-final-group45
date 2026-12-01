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
    countries = get_countries()

    for country in countries:

        code = country["codes"]["alpha_3"]
        capitals = country.get("capitals") or []

        if not code or not capitals:
            continue



if __name__ == "__main__":
    main()