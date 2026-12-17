 """
SI 201 Final Project - Data Processing & Visualization
Performs SQL JOINs across project tables, calculates regional averages and
population densities, writes results to a text file, and creates 3 charts.
"""

import sqlite3
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from typing import List, Tuple

DB_PATH = "project_data.db"
OUTPUT_TXT = "calculations_report.txt"


def fetch_regional_stats(conn: sqlite3.Connection) -> List[Tuple]:
    """
    SQL JOIN across countries, regions, weather (or capital temp), and world_bank_population.
    Computes average population and average capital-city temperature per region.
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            c.region,
            COUNT(wb.country_id) AS country_count,
            AVG(wb.population) AS avg_population,
            AVG(c.capital_temp) AS avg_temp
        FROM countries c
        INNER JOIN world_bank_population wb ON c.id = wb.country_id
        WHERE c.region IS NOT NULL
        GROUP BY c.region
        ORDER BY avg_population DESC
    """)
    return cursor.fetchall()


def fetch_country_density(conn: sqlite3.Connection) -> List[Tuple]:
    """
    SQL JOIN to fetch country-level population and land area,
    computing population density (population / land_area).
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            c.name,
            c.region,
            wb.population,
            c.land_area,
            CAST(wb.population AS REAL) / c.land_area AS density
        FROM countries c
        INNER JOIN world_bank_population wb ON c.id = wb.country_id
        WHERE c.land_area IS NOT NULL AND c.land_area > 0
        ORDER BY density DESC
    """)
    return cursor.fetchall()


def write_calculations_to_file(
    regional_stats: List[Tuple],
    density_rows: List[Tuple],
    filepath: str = OUTPUT_TXT,
) -> None:
    """Write formatted, self-explanatory calculation results to a text file."""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("SI 201 FINAL PROJECT - CALCULATION RESULTS\n")
        f.write("=" * 55 + "\n\n")

        f.write("1. AVERAGE POPULATION & CAPITAL TEMPERATURE BY REGION\n")
        f.write("-" * 55 + "\n")
        f.write(f"{'Region':<25} {'Count':>5} {'Avg Pop':>16} {'Avg Temp (C)':>14}\n")
        for region, count, avg_pop, avg_temp in regional_stats:
            temp_str = f"{avg_temp:.2f}" if avg_temp is not None else "N/A"
            f.write(f"{region:<25} {count:>5} {avg_pop:>16,.0f} {temp_str:>14}\n")

        f.write("\n\n2. POPULATION DENSITY (PEOPLE PER SQ KM) - TOP 20\n")
        f.write("-" * 55 + "\n")
        f.write(f"{'Country':<25} {'Region':<18} {'Density':>12}\n")
        for name, region, pop, area, density in density_rows[:20]:
            f.write(f"{name:<25} {str(region):<18} {density:>12,.2f}\n")

    print(f"Calculations saved to {filepath}")


def create_visualizations(
    regional_stats: List[Tuple], density_rows: List[Tuple]
) -> None:
    """Generate and save the three required Matplotlib charts."""
    regions = [row[0] for row in regional_stats]
    avg_pops = [row[2] / 1e6 for row in regional_stats]  # In millions
    avg_temps = [row[3] if row[3] is not None else 0 for row in regional_stats]

    # Chart 1: Bar chart - Average Population by Region
    plt.figure(figsize=(10, 6))
    bars = plt.bar(regions, avg_pops, color="#2E86AB", edgecolor="#1B4F72", linewidth=0.8)
    plt.title("Average Population by Geographic Region", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Geographic Region", fontsize=11)
    plt.ylabel("Average Population (Millions)", fontsize=11)
    plt.xticks(rotation=30, ha="right")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    for bar, val in zip(bars, avg_pops):
        plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1, f"{val:.1f}M",
                 ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig("chart1_avg_population_by_region.png", dpi=150)
    plt.close()

    # Chart 2: Bar chart - Average Capital-City Temperature by Region
    plt.figure(figsize=(10, 6))
    colors = ["#E76F51" if t >= 20 else "#457B9D" for t in avg_temps]
    bars = plt.bar(regions, avg_temps, color=colors, edgecolor="#264653", linewidth=0.8)
    plt.title("Average Capital-City Temperature by Geographic Region", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Geographic Region", fontsize=11)
    plt.ylabel("Average Temperature (°C)", fontsize=11)
    plt.xticks(rotation=30, ha="right")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    for bar, val in zip(bars, avg_temps):
        plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3, f"{val:.1f}°C",
                 ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig("chart2_avg_temp_by_region.png", dpi=150)
    plt.close()

    # Chart 3: Scatter plot - Population vs. Land Area (log-log for readability)
    pops = [row[2] for row in density_rows]
    areas = [row[3] for row in density_rows]

    plt.figure(figsize=(10, 6))
    plt.scatter(areas, pops, alpha=0.7, color="#2A9D8F", edgecolors="#1D3557", s=60)
    plt.xscale("log")
    plt.yscale("log")
    plt.title("Population vs. Land Area (Log-Log Scale)", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Land Area (sq km, log scale)", fontsize=11)
    plt.ylabel("Population (log scale)", fontsize=11)
    plt.grid(True, which="both", linestyle="--", alpha=0.4)
    plt.gca().yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{x:,.0f}"))
    plt.tight_layout()
    plt.savefig("chart3_population_vs_land_area.png", dpi=150)
    plt.close()

    print("Saved 3 charts: chart1_avg_population_by_region.png, chart2_avg_temp_by_region.png, chart3_population_vs_land_area.png")


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    regional_stats = fetch_regional_stats(conn)
    density_rows = fetch_country_density(conn)
    conn.close()

    write_calculations_to_file(regional_stats, density_rows)
    create_visualizations(regional_stats, density_rows)


if __name__ == "__main__":
    main()