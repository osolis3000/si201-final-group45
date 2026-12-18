"""
SI 201 Final Project - Data Processing & Visualization
Performs SQL JOINs across Regions, Countries, and world_bank_population,
calculates regional average population, writes results to a text file,
and creates a custom-styled bar chart.
"""

import sqlite3
import matplotlib.pyplot as plt
from typing import List, Tuple

DB_PATH = "project.sqlite"
OUTPUT_TXT = "calculations_report.txt"


def fetch_regional_stats(conn: sqlite3.Connection) -> List[Tuple]:
    """
    SQL JOIN across Regions, Countries, and world_bank_population.
    Computes country count and average population per geographic region.
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            r.region_name,
            COUNT(wb.country_id) AS country_count,
            AVG(wb.population) AS avg_population
        FROM Countries c
        INNER JOIN Regions r ON c.region_id = r.region_id
        INNER JOIN world_bank_population wb ON c.country_id = wb.country_id
        GROUP BY r.region_name
        ORDER BY avg_population DESC
    """)
    return cursor.fetchall()


def write_calculations_to_file(
    regional_stats: List[Tuple],
    filepath: str = OUTPUT_TXT,
) -> None:
    """Write formatted, self-explanatory calculation results to a text file."""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("SI 201 FINAL PROJECT - REGIONAL POPULATION AVERAGES\n")
        f.write("=" * 55 + "\n\n")
        f.write(f"{'Region':<25} {'Count':>5} {'Avg Population':>20}\n")
        f.write("-" * 55 + "\n")
        for region, count, avg_pop in regional_stats:
            f.write(f"{region:<25} {count:>5} {avg_pop:>20,.0f}\n")

    print(f"Calculations saved to {filepath}")


def create_visualizations(regional_stats: List[Tuple]) -> None:
    """Generate and save the styled Average Population by Region bar chart."""
    regions = [row[0] for row in regional_stats]
    avg_pops = [row[2] / 1e6 for row in regional_stats]  # In millions

    # Set a custom serif font across the chart
    plt.rcParams["font.family"] = "Georgia"

    # Custom color palette (deep plum, teal, coral, amber, sage, slate)
    palette = ["#5E548E", "#2A9D8F", "#E76F51", "#E9C46A", "#457B9D", "#6D597A"]
    bar_colors = [palette[i % len(palette)] for i in range(len(regions))]

    plt.figure(figsize=(10, 6), facecolor="#F8F9FA")
    ax = plt.gca()
    ax.set_facecolor("#FFFFFF")

    bars = plt.bar(
        regions,
        avg_pops,
        color=bar_colors,
        edgecolor="#2B2D42",
        linewidth=1.1,
        zorder=3,
    )

    plt.title(
        "Average National Population Across Global Regions (2025)",
        fontsize=15,
        fontweight="bold",
        color="#2B2D42",
        pad=16,
    )
    plt.xlabel("Geographic Region", fontsize=12, fontweight="bold", color="#3A3D52", labelpad=10)
    plt.ylabel("Average Population (Millions)", fontsize=12, fontweight="bold", color="#3A3D52", labelpad=10)
    plt.xticks(rotation=25, ha="right", color="#2B2D42", fontsize=10)
    plt.yticks(color="#2B2D42", fontsize=10)

    # Clean up chart borders and add subtle gridlines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#ADB5BD")
    ax.spines["bottom"].set_color("#ADB5BD")
    plt.grid(axis="y", linestyle=":", color="#CED4DA", linewidth=1, zorder=0)

    # Value labels above each bar
    max_val = max(avg_pops) if avg_pops else 1
    for bar, val in zip(bars, avg_pops):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + (max_val * 0.02),
            f"{val:.1f}M",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#2B2D42",
        )

    plt.ylim(0, max_val * 1.15)
    plt.tight_layout()
    plt.savefig("chart1_avg_population_by_region.png", dpi=150)
    plt.close()

    print("Saved chart: chart1_avg_population_by_region.png")


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    regional_stats = fetch_regional_stats(conn)
    conn.close()

    write_calculations_to_file(regional_stats)
    create_visualizations(regional_stats)


if __name__ == "__main__":
    main()