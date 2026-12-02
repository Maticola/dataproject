#!/usr/bin/env python3
"""A simple menu for adding and exploring sleep data.

Run with: .venv/bin/python sleep_menu.py
"""

import csv
import sqlite3
from datetime import date
from pathlib import Path

from analyse_sleep_data import load_sleep_data, make_charts, summary_by_category
from load_sleep_data import EXPECTED_COLUMNS, create_tables, load_csv, validate_row


PROJECT_DIR = Path(__file__).resolve().parent
CSV_FILE = PROJECT_DIR / "my_data.csv"
DATABASE = PROJECT_DIR / "sleep_log.db"
IMAGE_FOLDER = PROJECT_DIR / "DataImages"


def rebuild_database():
    """Create a fresh database from the CSV file."""
    with sqlite3.connect(DATABASE) as connection:
        create_tables(connection)
        return load_csv(CSV_FILE, connection)


def add_today():
    """Ask for one row, validate it, then add it to the CSV."""
    print("\nAdd a sleep record (press Enter to cancel).")
    entered_date = input(f"Date [{date.today().isoformat()}]: ").strip() or date.today().isoformat()
    row = {
        "date": entered_date,
        "bedtime": input("Bedtime (HH:MM): ").strip(),
        "wake_time": input("Wake time (HH:MM): ").strip(),
        "hours_slept": input("Hours slept (for example 7.5): ").strip(),
        "mood": input("Mood, 1 to 5: ").strip(),
        "worked": input("Did you work? (y/n): ").strip(),
        "caffeine_after_noon": input("Caffeine after noon? (y/n): ").strip(),
    }

    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        if any(existing["date"] == entered_date for existing in csv.DictReader(file)):
            print("A row for that date already exists. Nothing was added.")
            return

    clean_row, errors = validate_row(row)
    if errors:
        print("\nThat row was not saved:")
        for error in errors:
            print(f"- {error}")
        return

    with CSV_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EXPECTED_COLUMNS)
        writer.writerow(clean_row)
    valid, invalid = rebuild_database()
    print(f"Saved. The database now contains {valid} valid row(s) and {invalid} invalid row(s).")


def make_graphs():
    """Generate all four charts from the current database."""
    df = load_sleep_data(DATABASE)
    make_charts(df, IMAGE_FOLDER)
    print(f"\nFour charts were saved in: {IMAGE_FOLDER}")


def analyse_data():
    """Let the user choose one of three simple analysis queries."""
    df = load_sleep_data(DATABASE)
    print("\nANALYSE DATA")
    print("1: Overall summary")
    print("2: Show nights with less than five hours of sleep")
    print("3: Compare caffeine after noon")
    choice = input("Enter a number (or press Enter to return): ").strip()

    if choice == "1":
        print(f"\nNumber of days: {len(df)}")
        print(f"Average sleep: {df['hours_slept'].mean():.2f} hours")
        print(f"Average mood: {df['mood'].mean():.2f} / 5")
        print("\nBy work status:")
        print(summary_by_category(df, "worked_label").to_string())
    elif choice == "2":
        short_sleep = df[df["hours_slept"] < 5][["date", "hours_slept", "mood", "caffeine_after_noon"]]
        print("\nNights with less than five hours of sleep:")
        print(short_sleep.to_string(index=False))
    elif choice == "3":
        print("\nBy caffeine status:")
        print(summary_by_category(df, "caffeine_label").to_string())
    elif choice:
        print("Please choose 1, 2, or 3.")


def main():
    rebuild_database()
    while True:
        print("\nMAIN MENU")
        print("=========")
        print("1: Input a row")
        print("2: Graph data")
        print("3: Analyse data")
        choice = input("\nEnter a number (or press Enter to exit): ").strip()

        if choice == "1":
            add_today()
        elif choice == "2":
            make_graphs()
        elif choice == "3":
            analyse_data()
        elif choice == "":
            print("Goodbye!")
            break
        else:
            print("Please choose 1, 2, or 3.")


if __name__ == "__main__":
    main()
