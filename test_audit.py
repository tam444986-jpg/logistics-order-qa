"""Verify the six seeded findings and three business-rule edge cases."""

from contextlib import closing
import sqlite3
import unittest

from audit import ROOT, audit_csv, inspect


class OrderAuditTests(unittest.TestCase):
    def test_sample_flags_exactly_the_six_seeded_findings(self):
        findings = audit_csv(ROOT / "data")
        self.assertEqual(
            [(rule, entity) for rule, _, entity, _ in findings],
            [
                ("CANCELLED_ORDER_SHIPPED", "O1004"),
                ("CLOSED_ORDER_SHORT", "O1006"),
                ("DUPLICATE_SHIPMENT", "S009"),
                ("INVALID_SHIPMENT_QTY", "S007"),
                ("ORPHAN_SHIPMENT", "S006"),
                ("OVER_SHIPPED", "O1003"),
            ],
        )

    def test_valid_split_shipments_and_open_partial_order(self):
        orders = [("O1", "SHIPPED", 10), ("O2", "OPEN", 10)]
        shipments = [("S1", "O1", 4), ("S2", "O1", 6), ("S3", "O2", 4)]
        with closing(sqlite3.connect(":memory:")) as db:
            self.assertEqual(inspect(db, orders, shipments), [])

    def test_closed_order_with_no_shipments(self):
        with closing(sqlite3.connect(":memory:")) as db:
            findings = inspect(db, [("O1", "SHIPPED", 1)], [])
        self.assertEqual(findings[0][0], "CLOSED_ORDER_SHORT")
        self.assertEqual(len(findings), 1)

    def test_duplicate_rows_do_not_inflate_shipped_quantity(self):
        orders = [("O1", "SHIPPED", 5)]
        shipments = [("S1", "O1", 5), ("S1", "O1", 5), ("S2", "O1", 5)]
        with closing(sqlite3.connect(":memory:")) as db:
            findings = inspect(db, orders, shipments)
        self.assertEqual(findings, [("DUPLICATE_SHIPMENT", "SHIPMENT", "S1", "Rows: 2")])
