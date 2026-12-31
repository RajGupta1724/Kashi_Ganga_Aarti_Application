"""Dry-run friendly reporting scaffold for a Django SQLite source."""
import argparse
import sqlite3


TABLES = ["main_booking", "main_testimonial", "main_servicereview", "main_galleryimage"]


parser = argparse.ArgumentParser()
parser.add_argument("--source", default="db.sqlite3")
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()

connection = sqlite3.connect(args.source)
for table in TABLES:
    try:
        count = connection.execute(f'Select count(*) from "{table}"').fetchone()[0]
        print(f"{table}: {count}")
    except sqlite3.Error as exc:
        print(f"{table}: unavailable ({exc})")
connection.close()
