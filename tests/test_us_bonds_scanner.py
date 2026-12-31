import unittest
from unittest.mock import patch
import sys
sys.path.insert(0, ".")
import us_bonds_scanner as ub


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        import json
        return json.dumps(self.payload).encode()


def _fake_fetch(payloads):
    state = {"i": 0}

    def fake(url, timeout=30):
        p = payloads[state["i"]]
        state["i"] += 1
        return FakeResponse(p)

    return fake


class TestFilters(unittest.TestCase):
    def test_build_filters(self):
        args = type("A", (), {})()
        for attr in ["maturity_from", "maturity_to", "auction_from", "auction_to",
                     "issue_from", "issue_to", "min_yield", "max_yield",
                     "min_rate", "max_rate", "type", "cusip", "inflation_protected",
                     "cash_management_bill", "term_min_years", "term_max_years"]:
            setattr(args, attr, None)
        args.maturity_from = "2027-01-01"
        args.maturity_to = "2027-06-01"
        args.min_yield = 3.0
        args.type = ["note", "Bond"]
        args.cusip = "91282cet4"
        args.inflation_protected = True
        filters = ub.build_filters(args, [])
        self.assertIn("maturity_date:gte:2027-01-01", filters)
        self.assertIn("maturity_date:lte:2027-06-01", filters)
        self.assertIn("high_yield:gte:3.0", filters)
        self.assertIn("security_type:eq:Note", filters)
        self.assertIn("security_type:eq:Bond", filters)
        self.assertIn("cusip:eq:91282CET4", filters)
        self.assertIn("inflation_protected:eq:Yes", filters)


class TestNormalize(unittest.TestCase):
    def test_null_and_numeric(self):
        row = {"cusip": "X", "high_yield": "null", "int_rate": "2.625",
               "offering_amt": "48000000000"}
        out = ub.normalize_row(row, ["cusip", "high_yield", "int_rate", "offering_amt"])
        self.assertIsNone(out["high_yield"])
        self.assertEqual(out["int_rate"], 2.625)
        self.assertEqual(out["offering_amt"], 48000000000.0)


class TestFetchAll(unittest.TestCase):
    def test_pagination(self):
        payloads = [
            {"meta": {"total-count": 3}, "data": [{"cusip": "A"}, {"cusip": "B"}]},
            {"meta": {"total-count": 3}, "data": [{"cusip": "C"}]},
        ]
        with patch("us_bonds_scanner.urlopen", _fake_fetch(payloads)):
            rows, total, truncated = ub.fetch_all(
                ub.AUCTIONS_ENDPOINT, [], ["cusip"], "-maturity_date", 2, 0)
            self.assertEqual([r["cusip"] for r in rows], ["A", "B", "C"])
            self.assertEqual(total, 3)
            self.assertFalse(truncated)


if __name__ == "__main__":
    unittest.main()
