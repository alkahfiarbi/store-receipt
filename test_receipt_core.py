#!/usr/bin/env python3
"""Unit tests for the deterministic layer (no model needed).
Run: python3 -m unittest test_receipt_core -v"""
import unittest

from receipt_core import (format_table, format_wa_reorder, normalize_items,
                          parse_price, repair_single_price,
                          rescale_if_needed, validate)


class TestParsePrice(unittest.TestCase):
    def test_indonesian_formats(self):
        cases = {"72.000": 72000, "Rp72.000": 72000, "17.500": 17500,
                 "30rb": 30000, "30 ribu": 30000, "1,5jt": 1500000,
                 "164.500": 164500, "3500": 3500, 72000: 72000}
        for raw, want in cases.items():
            self.assertEqual(parse_price(raw), want, raw)

    def test_collapsed_json_number(self):
        # JSON 164.5 is Indonesian "164.500" with the separator eaten.
        self.assertEqual(parse_price(164.5), 164500)
        self.assertEqual(parse_price(19.5), 19500)

    def test_rescale_thousands(self):
        items = normalize_items([
            {"name": "Beras", "qty": 1, "unit_price": 72.0,
             "line_total": 72.0, "uncertain": False},
            {"name": "Kopi", "qty": 1, "unit_price": 24.0,
             "line_total": 24.0, "uncertain": False}])
        items, rescaled = rescale_if_needed(items, 96000)
        self.assertTrue(rescaled)
        self.assertEqual(items[0]["unit_price"], 72000)

    def test_unreadable(self):
        for raw in [None, "", "?", "abc"]:
            self.assertIsNone(parse_price(raw), repr(raw))


class TestNormalizeValidate(unittest.TestCase):
    def test_string_prices_and_total_match(self):
        items = normalize_items([
            {"name": "Beras", "qty": 1, "unit_price": "72.000",
             "line_total": "72.000", "uncertain": False},
            {"name": "Indomie", "qty": 10, "unit_price": "3.500",
             "line_total": None, "uncertain": False},
        ])
        self.assertEqual(items[1]["line_total"], 35000)
        check = validate(items, 107000)
        self.assertEqual(check["computed_total"], 107000)
        self.assertTrue(check["matches"])
        self.assertEqual(check["warnings"], [])

    def test_mismatch_and_uncertain_flagged(self):
        items = normalize_items([
            {"name": "Sabun", "qty": 5, "unit_price": None,
             "line_total": None, "uncertain": True},
            {"name": "Susu", "qty": 4, "unit_price": 19500,
             "line_total": 78000, "uncertain": False},
        ])
        check = validate(items, 171500)
        self.assertFalse(check["matches"])
        self.assertTrue(any("Sabun" in w for w in check["warnings"]))

    def test_repair_single_price_nota(self):
        # "3 telur 84rb": model read 84rb as unit price; stated total
        # proves it was the line total.
        items = normalize_items([
            {"name": "beras", "qty": 1, "unit_price": "30rb",
             "line_total": "30rb", "uncertain": False},
            {"name": "telur", "qty": 3, "unit_price": "84rb",
             "line_total": "252rb", "uncertain": False}])
        items, notes = repair_single_price(items, 114000)
        self.assertEqual(items[1]["line_total"], 84000)
        self.assertEqual(items[1]["unit_price"], 28000)
        self.assertTrue(items[1]["uncertain"])
        self.assertTrue(notes)
        self.assertTrue(validate(items, 114000)["matches"])

    def test_derive_unit_price(self):
        items = normalize_items([{"name": "Telur", "qty": 3,
                                  "unit_price": None, "line_total": 84000,
                                  "uncertain": False}])
        self.assertEqual(items[0]["unit_price"], 28000)


class TestFormat(unittest.TestCase):
    def test_table_and_wa(self):
        items = normalize_items([
            {"name": "Beras Premium 5kg", "qty": 1, "unit_price": 72000,
             "line_total": 72000, "uncertain": False},
            {"name": "Sabun Mandi", "qty": 5, "unit_price": None,
             "line_total": None, "uncertain": True},
        ])
        table = format_table("WARUNG BAROKAH", items, 72000)
        self.assertIn("72.000", table)
        self.assertIn("(?)", table)
        wa = format_wa_reorder("WARUNG BAROKAH", items)
        self.assertIn("*DAFTAR BELANJA ULANG*", wa)
        self.assertIn("(cek lagi)", wa)


if __name__ == "__main__":
    unittest.main()
