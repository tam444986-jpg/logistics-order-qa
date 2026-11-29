"""Run a local data quality audit of order and shipment CSV exports."""

import argparse
import csv
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
SCHEMA = """
CREATE TABLE orders (
    order_id TEXT PRIMARY KEY NOT NULL CHECK (trim(order_id) <> ''),
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'SHIPPED', 'CANCELLED')),
    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0)
);

-- The staging table retains duplicates and missing order references for auditing.
CREATE TABLE shipments (
    shipment_id TEXT NOT NULL CHECK (trim(shipment_id) <> ''),
    order_id TEXT NOT NULL CHECK (trim(order_id) <> ''),
    shipped_qty INTEGER NOT NULL
);
"""


def read_records(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        if next(reader, None) != columns:
            raise ValueError(f"{path.name}: expected columns {', '.join(columns)}")

        for line, row in enumerate(reader, start=2):
            if len(row) != len(columns):
                raise ValueError(f"{path.name}, row {line}: incorrect number of columns")
            first, second, quantity = (field.strip() for field in row)
            try:
                yield first, second, int(quantity)
            except ValueError as error:
                raise ValueError(f"{path.name}, row {line}: quantity must be an integer") from error


def inspect(database, orders, shipments):
    database.executescript(SCHEMA)
    database.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
    database.executemany("INSERT INTO shipments VALUES (?, ?, ?)", shipments)
    query = (ROOT / "audit.sql").read_text(encoding="utf-8")
    return database.execute(query).fetchall()


def audit_csv(data_dir):
    orders = read_records(data_dir / "orders.csv", ["order_id", "status", "ordered_qty"])
    shipments = read_records(
        data_dir / "shipments.csv", ["shipment_id", "order_id", "shipped_qty"]
    )
    database = sqlite3.connect(":memory:")
    try:
        return inspect(database, orders, shipments)
    finally:
        database.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "findings.csv")
    args = parser.parse_args()

    try:
        findings = audit_csv(args.data_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8-sig", newline="") as report:
            writer = csv.writer(report)
            writer.writerow(["rule", "entity_type", "entity_id", "detail"])
            # Force text in Excel if user-supplied identifiers resemble formulas.
            for rule, entity_type, entity_id, detail in findings:
                if entity_id.startswith(("=", "+", "-", "@")):
                    entity_id = "'" + entity_id
                writer.writerow([rule, entity_type, entity_id, detail])
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Audit failed: {error}\n")

    print(f"{len(findings)} finding(s). Report: {args.output}")


if __name__ == "__main__":
    main()
