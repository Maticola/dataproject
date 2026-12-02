#!/usr/bin/env python3
"""Analyse the SQLite sleep log with pandas and save charts in DataImages/.

Run ``python3 load_sleep_data.py`` first to create ``sleep_log.db``, then run:
    python3 analyse_sleep_data.py
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Save figures without requiring a desktop display.
import matplotlib.pyplot as plt
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent


def load_sleep_data(database: Path) -> pd.DataFrame:
    """Load the sleep_log SQLite table into a pandas DataFrame."""
    with sqlite3.connect(database) as conn:
        df = pd.read_sql("SELECT * FROM sleep_log ORDER BY date", conn)
    df["date"] = pd.to_datetime(df["date"])
    df["worked_label"] = df["worked"].map({"y": "Worked", "n": "Did not work"})
    df["caffeine_label"] = df["caffeine_after_noon"].map(
        {"y": "Caffeine after noon", "n": "No caffeine after noon"}
    )
    return df


def summary_by_category(df: pd.DataFrame, category: str) -> pd.DataFrame:
    """Return the number of days and mean sleep and mood for a category."""
    return (
        df.groupby(category, observed=True)
        .agg(days=("date", "size"), average_sleep=("hours_slept", "mean"), average_mood=("mood", "mean"))
        .round(2)
    )


def sleep_mood_correlation(df: pd.DataFrame) -> float:
    """Return Pearson's correlation between sleep duration and mood."""
    return df["hours_slept"].corr(df["mood"])


def make_charts(df: pd.DataFrame, output_dir: Path) -> None:
    """Create time-series, category, distribution, and relationship charts."""
    output_dir.mkdir(exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(df["date"], df["hours_slept"], marker="o", color="#2878b5", label="Hours slept")
    ax1.set_ylabel("Hours slept", color="#2878b5")
    ax1.set_ylim(0, 10)
    ax2 = ax1.twinx()
    ax2.plot(df["date"], df["mood"], marker="s", color="#d95f02", label="Mood")
    ax2.set_ylabel("Mood (1–5)", color="#d95f02")
    ax2.set_ylim(0, 5.5)
    ax1.set_title("Sleep duration and mood over time")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(output_dir / "sleep_and_mood_over_time.png", dpi=160)
    plt.close(fig)

    category_means = df.groupby("worked_label", observed=True)[["hours_slept", "mood"]].mean()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    category_means["hours_slept"].plot.bar(ax=axes[0], color="#2878b5", rot=0)
    axes[0].set_title("Average sleep by work status")
    axes[0].set_ylabel("Hours slept")
    axes[0].set_xlabel("")
    category_means["mood"].plot.bar(ax=axes[1], color="#d95f02", rot=0)
    axes[1].set_title("Average mood by work status")
    axes[1].set_ylabel("Mood (1–5)")
    axes[1].set_xlabel("")
    fig.tight_layout()
    fig.savefig(output_dir / "workday_comparison.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(df["hours_slept"], bins=6, edgecolor="white", color="#5aa469")
    ax.axvline(df["hours_slept"].mean(), color="#b22222", linestyle="--", label="Mean")
    ax.set_title("Distribution of nightly sleep")
    ax.set_xlabel("Hours slept")
    ax.set_ylabel("Number of nights")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "sleep_distribution.png", dpi=160)
    plt.close(fig)

    colours = df["caffeine_after_noon"].map({"y": "#b22222", "n": "#2878b5"})
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(df["hours_slept"], df["mood"], c=colours, s=70, alpha=0.8)
    for label, colour in [("Caffeine after noon", "#b22222"), ("No caffeine after noon", "#2878b5")]:
        ax.scatter([], [], c=colour, s=70, label=label)
    ax.set_title("Mood compared with sleep duration")
    ax.set_xlabel("Hours slept")
    ax.set_ylabel("Mood (1–5)")
    ax.set_yticks(range(1, 6))
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "sleep_mood_relationship.png", dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=PROJECT_DIR / "sleep_log.db")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "DataImages")
    args = parser.parse_args()
    if not args.database.exists():
        parser.error(f"database not found: {args.database}. Run load_sleep_data.py first.")

    df = load_sleep_data(args.database)
    make_charts(df, args.output_dir)
    print(f"Analysed {len(df)} days.")
    print("\nBy work status:")
    print(summary_by_category(df, "worked_label").to_string())
    print("\nBy caffeine status:")
    print(summary_by_category(df, "caffeine_label").to_string())
    print(f"\nSleep/mood correlation: {sleep_mood_correlation(df):.2f}")


if __name__ == "__main__":
    main()
