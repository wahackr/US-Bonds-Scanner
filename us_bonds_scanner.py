#!/usr/bin/env python3
"""US Treasury bond lookup tool.

Queries the FiscalData "Treasury Securities Auctions Data (Updated)"
API (treasury_securities_auctions_v2) and the "Upcoming Auctions"
API (upcoming_auctions_v2). Stdlib only -- no dependencies.

Examples:
  python3 us_bonds_scanner.py search --maturity-from 2027-01-01 --maturity-to 2027-06-01 --type Note --min-yield 3.0
  python3 us_bonds_scanner.py get 91282CET4
  python3 us_bonds_scanner.py upcoming --format json
  python3 us_bonds_scanner.py search --cusip 91282CET4 --format csv
"""

import argparse
import csv
import json
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError

BASE_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
AUCTIONS_ENDPOINT = f"{BASE_URL}/v1/accounting/od/treasury_securities_auctions_v2"
UPCOMING_ENDPOINT = f"{BASE_URL}/v1/accounting/od/upcoming_auctions_v2"

DEFAULT_FIELDS = [
    "cusip", "security_type", "security_desc", "comp_auction_close_date",
    "issue_date", "maturity_date", "high_yield", "int_rate",
    "high_discnt_margin", "avg_yield", "offering_amt", "inflation_protected",
    "security_term",
]
UPCOMING_FIELDS = [
    "record_date", "security_type", "security_term", "reopening", "cusip",
    "offering_amt", "announcemt_date", "comp_auction_close_date", "issue_date",
]
SORT_FIELDS = [
    "maturity_date", "comp_auction_close_date", "issue_date",
    "high_yield", "int_rate", "record_date",
]
NUMERIC_FIELDS = {"high_yield", "int_rate", "high_discnt_margin", "avg_yield",
                  "offering_amt", "security_term_year", "security_term_week"}


def parse_date(value):
    """Validate YYYY-MM-DD; return value unchanged."""
    import datetime
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid date: {value!r} (expected YYYY-MM-DD)")
    if len(value) != 10:
        raise argparse.ArgumentTypeError(f"invalid date: {value!r} (expected YYYY-MM-DD)")
    return value


def parse_number(value):
    try:
        return float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid number: {value!r}")


def build_filters(args, filters):
    """Append server-side filters from CLI args. `filters` is a list of
    'field:op:value' strings (FiscalData filter syntax)."""
    def range_filter(field, lo, hi):
        if lo is not None:
            filters.append(f"{field}:gte:{lo}")
        if hi is not None:
            filters.append(f"{field}:lte:{hi}")

    range_filter("maturity_date", args.maturity_from, args.maturity_to)
    range_filter("comp_auction_close_date", args.auction_from, args.auction_to)
    range_filter("issue_date", args.issue_from, args.issue_to)
    range_filter("high_yield", args.min_yield, args.max_yield)
    range_filter("int_rate", args.min_rate, args.max_rate)
    for t in args.type or []:
        filters.append(f"security_type:eq:{t.title() if len(t) > 1 else t.upper()}")
    if args.cusip:
        filters.append(f"cusip:eq:{args.cusip.strip().upper()}")
    if args.inflation_protected is not None:
        filters.append(f"inflation_protected:eq:{'Yes' if args.inflation_protected else 'No'}")
    if args.cash_management_bill is not None:
        filters.append(f"cash_management_bill:eq:{'Yes' if args.cash_management_bill else 'No'}")
    if args.term_min_years is not None:
        filters.append(f"security_term_year:gte:{args.term_min_years}")
    if args.term_max_years is not None:
        filters.append(f"security_term_year:lte:{args.term_max_years}")
    return filters


def fetch_page(endpoint, params, timeout=30):
    url = endpoint + "?" + urlencode(params)
    try:
        with urlopen(url, timeout=timeout) as resp:
            return json.load(resp)
    except URLError as e:
        raise SystemExit(f"API request failed: {e} (url: {url})") from e


def fetch_all(endpoint, filters, fields, sort, page_size, limit):
    """Fetch all matching pages. Returns (rows, total_count, truncated)."""
    rows, total = [], None
    page = 1
    while True:
        params = {"format": "json", "page[number]": page, "page[size]": page_size}
        if filters:
            params["filter"] = ",".join(filters)
        if fields:
            params["fields"] = ",".join(fields)
        if sort:
            params["sort"] = sort
        resp = fetch_page(endpoint, params)
        if total is None:
            total = resp.get("meta", {}).get("total-count")
        rows.extend(resp.get("data", []))
        if limit and len(rows) >= limit:
            return rows[:limit], total, True
        if len(resp.get("data", [])) < page_size:
            return rows, total, False
        page += 1


def normalize_row(row, fields):
    out = {}
    for f in fields:
        v = row.get(f)
        if v == "null" or v is None:
            out[f] = None
        elif f in NUMERIC_FIELDS and isinstance(v, str):
            try:
                out[f] = float(v)
            except ValueError:
                out[f] = v
        else:
            out[f] = v
    return out


def emit(rows, fields, fmt):
    if fmt == "json":
        print(json.dumps(rows, indent=2))
    elif fmt == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if v is None else v) for k, v in r.items()})
    else:  # table
        if not rows:
            print("No matching bonds.")
            return
        widths = {f: max(len(f), max(len(str(r.get(f, ""))) for r in rows)) for f in fields}
        print(" | ".join(f"{f:<{widths[f]}}" for f in fields))
        print(" | ".join("-" * widths[f] for f in fields))
        for r in rows:
            print(" | ".join(f"{str(r.get(f, '')):<{widths[f]}}" for f in fields))


def cmd_search(args):
    filters = build_filters(args, [])
    sort = f"-{args.sort}" if not args.sort.startswith("-") else args.sort
    rows, total, truncated = fetch_all(
        AUCTIONS_ENDPOINT, filters, args.fields or DEFAULT_FIELDS,
        sort, args.page_size, args.limit,
    )
    rows = [normalize_row(r, args.fields or DEFAULT_FIELDS) for r in rows]
    if not rows:
        print("No matching bonds.", file=sys.stderr)
        return 1
    if truncated and total is not None and len(rows) < total:
        print(f"Showing first {len(rows)} of {total} matches (use --limit 0 for all).",
              file=sys.stderr)
    emit(rows, args.fields or DEFAULT_FIELDS, args.format)
    return 0


def cmd_upcoming(args):
    rows, total, truncated = fetch_all(
        UPCOMING_ENDPOINT, [], UPCOMING_FIELDS, "-comp_auction_close_date",
        args.page_size, args.limit,
    )
    rows = [normalize_row(r, UPCOMING_FIELDS) for r in rows]
    if not rows:
        print("No upcoming auctions listed.", file=sys.stderr)
        return 1
    emit(rows, UPCOMING_FIELDS, args.format)
    return 0


def build_parser():
    p = argparse.ArgumentParser(description="Look up US Treasury bonds from FiscalData.")
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(sp):
        sp.add_argument("--format", choices=["table", "json", "csv"], default="table")
        sp.add_argument("--page-size", type=int, default=100)
        sp.add_argument("--limit", type=int, default=100,
                        help="max rows to return (0 = unlimited)")

    s = sub.add_parser("search", help="Search auctioned Treasury securities")
    add_common(s)
    s.add_argument("--maturity-from", type=parse_date)
    s.add_argument("--maturity-to", type=parse_date)
    s.add_argument("--auction-from", type=parse_date)
    s.add_argument("--auction-to", type=parse_date)
    s.add_argument("--issue-from", type=parse_date)
    s.add_argument("--issue-to", type=parse_date)
    s.add_argument("--type", action="append",
                   help="security type, e.g. Bill, Note, Bond (repeatable)")
    s.add_argument("--cusip")
    s.add_argument("--min-yield", type=parse_number)
    s.add_argument("--max-yield", type=parse_number)
    s.add_argument("--min-rate", type=parse_number)
    s.add_argument("--max-rate", type=parse_number)
    s.add_argument("--inflation-protected", action="store_true")
    s.add_argument("--no-inflation-protected", action="store_true")
    s.add_argument("--cash-management-bill", action="store_true")
    s.add_argument("--term-min-years", type=int)
    s.add_argument("--term-max-years", type=int)
    s.add_argument("--fields", help="comma-separated field names to return")
    s.add_argument("--sort", default="maturity_date",
                   choices=SORT_FIELDS, help="sort field (descending)")
    s.set_defaults(inflation_protected=None, cash_management_bill=None)

    g = sub.add_parser("get", help="Look up one security by CUSIP")
    add_common(g)
    g.add_argument("cusip")
    g.set_defaults(limit=1)

    u = sub.add_parser("upcoming", help="List upcoming (announced, not yet auctioned) securities")
    add_common(u)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "search":
        if args.no_inflation_protected:
            args.inflation_protected = False
        return cmd_search(args)
    if args.command == "get":
        args.cusip = args.cusip
        # cmd_get needs the search-shaped namespace; build one.
        args.type = None
        args.maturity_from = args.maturity_to = None
        args.auction_from = args.auction_to = None
        args.issue_from = args.issue_to = None
        args.min_yield = args.max_yield = args.min_rate = args.max_rate = None
        args.inflation_protected = None
        args.cash_management_bill = None
        args.term_min_years = args.term_max_years = None
        args.fields = None
        args.sort = "maturity_date"
        args.limit = 1
        return cmd_search(args)
    if args.command == "upcoming":
        return cmd_upcoming(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
