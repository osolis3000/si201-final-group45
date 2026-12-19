import sqlite3
import matplotlib.pyplot as plt


DB_NAME = "project.sqlite"


def calculate_density(db_name):
    """
    Calculate population density for each country using
    population and area information from the database.

    Args:
        db_name (str): name of the SQLite database.

    Returns:
        list: tuples containign country name, population,
              area, year, and population density.
    """

    conn = sqlite3.connect(db_name)
    cur = conn.cursor()

    cur.execute("""
        SELECT Countries.country_name,
               world_bank_population.population,
               Countries.area,
               world_bank_population.year,
               CAST(world_bank_population.population AS REAL)
               / Countries.area AS density
        FROM Countries
        JOIN world_bank_population
        ON Countries.country_id = world_bank_population.country_id
        WHERE Countries.area > 0
        AND world_bank_population.population IS NOT NULL
        ORDER BY density DESC
    """)

    results = cur.fetchall()

    conn.close()

    return results


def write_density_results(results):
    """
    Write population density calculations to a text file.

    Args:
        results (list): population density calculation results.

    Returns:
        None
    """

    with open("population_density.txt", "w", encoding="utf-8") as file:

        file.write("Population Density by Country\n")
        file.write("Population density = Population / Area (km²)\n")
        file.write("Density is measured in people per km².\n\n")

        file.write(f"{'Country':<35} {'Population':>15} "
                   f"{'Area (km²)':>15} {'Year':>8} {'Density':>15}\n")

        file.write("-" * 95 + "\n")

        for row in results:

            country = row[0]
            population = row[1]
            area = row[2]
            year = row[3]
            density = row[4]

            file.write(f"{country:<35} {population:>15,} "
                       f"{area:>15,.2f} {year:>8} "
                       f"{density:>15,.2f}\n")

    print("Results saved to population_density.txt")


def plot_density(results):
    """
    Create horizontal bar chart displaying ten
    countries with the highest population densities
    in the collected dataset.

    Args:
        results (list): population density calculation results.

    Returns:
        None
    """

    top_ten = results[:10]

    countries = []
    densities = []

    for row in top_ten:
        countries.append(row[0])
        densities.append(row[4])

    plt.figure(figsize=(12, 7))

    bars = plt.barh(countries, densities, color="#527E91")

    plt.title("Top 10 Countries by Population Density in Our Dataset",
              fontsize=16, fontweight="bold")

    plt.xlabel("Population Density (People per km²)", fontsize=12)
    plt.ylabel("Country", fontsize=12)

    plt.gca().invert_yaxis()

    plt.grid(axis="x", linestyle="--", alpha=0.4)

    for bar in bars:
        width = bar.get_width()

        plt.text(width, bar.get_y() + bar.get_height() / 2,
                 f" {width:,.2f}", va="center", fontsize=10)

    plt.xlim(0, max(densities) * 1.25)

    plt.tight_layout()

    plt.savefig("population_density.png", dpi=300)

    print("Chart saved to population_density.png")

    plt.show()


def main():
    """
    Calculate population density, save results,and
    generate the visualization.
    """

    results = calculate_density(DB_NAME)

    if not results:
        print("No matching population and country data found.")
        return

    print("Countries analyzed:", len(results))

    write_density_results(results)

    plot_density(results)


if __name__ == "__main__":
    main()