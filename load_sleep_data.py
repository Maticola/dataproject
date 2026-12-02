#!/usr/bin/env python3
"""Validate my_data.csv, load valid records into SQLite, and run example queries.

Usage:
    python3 load_sleep_data.py
    python3 load_sleep_data.py --csv my_data.csv --database sleep_log.db
"""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


EXPECTED_COLUMNS = [
    "date",
    "bedtime",
    "wake_time",
    "hours_slept",
    "mood",
    "worked",
    "caffeine_after_noon",
]
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def parse_date(value: str) -> str:
    if not DATE_RE.fullmatch(value):
        raise ValueError("must use YYYY-MM-DD")
    return datetime.strptime(value, DATE_FORMAT).date().isoformat()


def parse_time(value: str, field: str) -> str:
    if not TIME_RE.fullmatch(value):
        raise ValueError(f"{field} must use HH:MM")
    return datetime.strptime(value, TIME_FORMAT).time().strftime(TIME_FORMAT)


def elapsed_hours(bedtime: str, wake_time: str) -> Decimal:
    """Return sleep duration, allowing bedtime to occur on the prior day."""
    start = datetime.strptime(bedtime, TIME_FORMAT)
    end = datetime.strptime(wake_time, TIME_FORMAT)
    minutes = (end - start).total_seconds() / 60
    if minutes <= 0:
        minutes += 24 * 60
    return Decimal(str(minutes / 60)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def validate_row(row: dict[str, str | None]) -> tuple[dict[str, object] | None, list[str]]:
    """Clean whitespace/case and return either a typed row or validation errors."""
    errors: list[str] = []
    cleaned = {key: (value or "").strip() for key, value in row.items()}
    missing = [column for column in EXPECTED_COLUMNS if not cleaned.get(column)]
    if missing:
        return None, [f"missing required value(s): {', '.join(missing)}"]

    try:
        date = parse_date(cleaned["date"])
        bedtime = parse_time(cleaned["bedtime"], "bedtime")
        wake_time = parse_time(cleaned["wake_time"], "wake_time")
    except ValueError as error:
        errors.append(str(error))
        date = bedtime = wake_time = ""

    try:
        hours = Decimal(cleaned["hours_slept"])
        if hours.as_tuple().exponent != -1:
            errors.append("hours_slept must have exactly one decimal place")
        if not Decimal("0.1") <= hours <= Decimal("16.0"):
            errors.append("hours_slept must be between 0.1 and 16.0")
    except InvalidOperation:
        errors.append("hours_slept must be a decimal number")
        hours = Decimal("0")

    try:
        mood = int(cleaned["mood"])
        if str(mood) != cleaned["mood"] or not 1 <= mood <= 5:
            errors.append("mood must be an integer from 1 to 5")
    except ValueError:
        errors.append("mood must be an integer from 1 to 5")
        mood = 0

    worked = cleaned["worked"].lower()
    caffeine = cleaned["caffeine_after_noon"].lower()
    if worked not in {"y", "n"}:
        errors.append("worked must be y or n")
    if caffeine not in {"y", "n"}:
        errors.append("caffeine_after_noon must be y or n")

    if bedtime and wake_time and hours and elapsed_hours(bedtime, wake_time) != hours:
        errors.append("hours_slept does not match the duration between bedtime and wake_time")

    if errors:
        return None, errors
    return {
        "date": date,
        "bedtime": bedtime,
        "wake_time": wake_time,
        "hours_slept": float(hours),
        "mood": mood,
        "worked": worked,
        "caffeine_after_noon": caffeine,
    }, []


def create_tables(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        DROP TABLE IF EXISTS sleep_log;
        DROP TABLE IF EXISTS validation_issues;

        CREATE TABLE sleep_log (
            date TEXT PRIMARY KEY CHECK(date(date) IS NOT NULL),
            bedtime TEXT NOT NULL,
            wake_time TEXT NOT NULL,
            hours_slept REAL NOT NULL CHECK(hours_slept BETWEEN 0.1 AND 16.0),
            mood INTEGER NOT NULL CHECK(mood BETWEEN 1 AND 5),
            worked TEXT NOT NULL CHECK(worked IN ('y', 'n')),
            caffeine_after_noon TEXT NOT NULL CHECK(caffeine_after_noon IN ('y', 'n'))
        );

        CREATE TABLE validation_issues (
            line_number INTEGER NOT NULL,
            raw_row TEXT NOT NULL,
            issue TEXT NOT NULL
        );
        """
    )


def load_csv(csv_path: Path, connection: sqlite3.Connection) -> tuple[int, int]:
    valid_rows = invalid_rows = 0
    with csv_path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(f"CSV header must be: {','.join(EXPECTED_COLUMNS)}")

        for line_number, raw_row in enumerate(reader, start=2):
            row, errors = validate_row(raw_row)
            if errors:
                connection.execute(
                    "INSERT INTO validation_issues VALUES (?, ?, ?)",
                    (line_number, str(raw_row), "; ".join(errors)),
                )
                invalid_rows += 1
                continue
            try:
                connection.execute(
                    """INSERT INTO sleep_log
                    (date, bedtime, wake_time, hours_slept, mood, worked, caffeine_after_noon)
                    VALUES (:date, :bedtime, :wake_time, :hours_slept, :mood, :worked, :caffeine_after_noon)""",
                    row,
                )
                valid_rows += 1
            except sqlite3.IntegrityError as error:
                connection.execute(
                    "INSERT INTO validation_issues VALUES (?, ?, ?)",
                    (line_number, str(raw_row), f"database constraint: {error}"),
                )
                invalid_rows += 1
    connection.commit()
    return valid_rows, invalid_rows


QUERIES = {
    "Average sleep and mood by workday": """
        SELECT worked, COUNT(*) AS days,
               ROUND(AVG(hours_slept), 2) AS average_sleep,
               ROUND(AVG(mood), 2) AS average_mood
        FROM sleep_log
        GROUP BY worked
        ORDER BY worked DESC;
    """,
    "Days with less than five hours of sleep": """
        SELECT date, hours_slept, mood, caffeine_after_noon
        FROM sleep_log
        WHERE hours_slept < 5.0
        ORDER BY hours_slept ASC, date ASC;
    """,
    "Caffeine use summary": """
        SELECT caffeine_after_noon, COUNT(*) AS days,
               ROUND(AVG(hours_slept), 2) AS average_sleep
        FROM sleep_log
        GROUP BY caffeine_after_noon
        ORDER BY average_sleep ASC;
    """,
}


def print_queries(connection: sqlite3.Connection) -> None:
    for title, query in QUERIES.items():
        print(f"\n{title}")
        for result in connection.execute(query):
            print(dict(result))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=Path(__file__).with_name("my_data.csv"))
    parser.add_argument("--database", type=Path, default=Path(__file__).with_name("sleep_log.db"))
    arguments = parser.parse_args()

    with sqlite3.connect(arguments.database) as connection:
        connection.row_factory = sqlite3.Row
        create_tables(connection)
        valid, invalid = load_csv(arguments.csv, connection)
        print(f"Loaded {valid} valid row(s); flagged {invalid} invalid row(s).")
        print_queries(connection)


if __name__ == "__main__":
    main()
