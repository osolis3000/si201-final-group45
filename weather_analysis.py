import os
import sqlite3
import matplotlib.pyplot as plt

DB_NAME = "project.sqlite"
OUTPUT_TXT = "regional_weather_summary.txt"
OUTPUT_CHART = "avg_temp_by_region.png"


def get_db_path(db_name):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, db_name)


def calculate_regional_weather(db):
    
    #Joins Weather, Countries, and Regions to calculate average, peak max, and lowest min
    
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    cur.execute("""
        SELECT
            r.region_name,
            COUNT(w.country_id) AS country_count,
            ROUND(AVG(w.avg_temp_c), 2) AS region_avg_temp,
            ROUND(MAX(w.max_temp_c), 2) AS region_max_temp,
            ROUND(MIN(w.min_temp_c), 2) AS region_min_temp
        FROM Weather w
        INNER JOIN Countries c ON w.country_id = c.country_id
        INNER JOIN Regions r ON c.region_id = r.region_id
        GROUP BY r.region_id, r.region_name
        ORDER BY region_avg_temp DESC
    """)

    rows = cur.fetchall()
    conn.close()
    return rows


def write_summary_to_file(regional_data, filename=OUTPUT_TXT):

    #Writes the calculated regional weather summary to a .txt file
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write("Average Capital-City Temperature by Geographic Region (Nov 2026)\n")
        f.write("-" * 68 + "\n")
        for idx, (region, count, avg_t, max_t, min_t) in enumerate(regional_data, start=1):
            f.write(
                f"{idx}) {region:<12} (n={count:<2}) - "
                f"Avg: {avg_t:>5.2f} C | Max: {max_t:>5.2f} C | Min: {min_t:>6.2f} C\n"
            )

    print(f"Saved summary to {filename}")


def plot_regional_temperatures(regional_data, filename=OUTPUT_CHART):
    
    #Creates and saves a customized Matplotlib bar chart of average regional temperatures.
    
    regions = [row[0] for row in regional_data]
    counts = [row[1] for row in regional_data]
    avg_temps = [row[2] for row in regional_data]

    colors = ["#2b5c8f", "#388e3c", "#f57c00", "#00838f", "#6a1b9a", "#c62828"]
    bar_colors = [colors[i % len(colors)] for i in range(len(regions))]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(regions, avg_temps, color=bar_colors, edgecolor="#222222", width=0.58, zorder=3)

    ax.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)
    ax.axhline(0, color="#444444", linewidth=1, zorder=2)

    ax.set_title(
        "Average Capital-City Temperature by Geographic Region (Nov 2026)",
        fontsize=14,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("Geographic Region (with Sample Size)", fontsize=11, fontweight="bold", labelpad=10)
    ax.set_ylabel("Mean Temperature (°C)", fontsize=11, fontweight="bold")

    tick_labels = [f"{reg}\n(n={cnt})" for reg, cnt in zip(regions, counts)]
    ax.set_xticks(range(len(regions)))
    ax.set_xticklabels(tick_labels, fontsize=10)

    y_min = min(0, min(avg_temps) - 4)
    y_max = max(avg_temps) + 4
    ax.set_ylim(y_min, y_max)

    for bar, temp in zip(bars, avg_temps):
        y_pos = bar.get_height() + 0.4 if temp >= 0 else bar.get_height() - 1.4
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            y_pos,
            f"{temp:.1f}°C",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#111111",
        )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    print(f"Saved chart to {filename}")
    plt.show()


def main():
    db_path = get_db_path(DB_NAME)
    regional_data = calculate_regional_weather(db_path)

    if not regional_data:
        print("No joined weather data found. Make sure Countries and Weather are populated.")
        return

    write_summary_to_file(regional_data)
    plot_regional_temperatures(regional_data)


if __name__ == "__main__":
    main()