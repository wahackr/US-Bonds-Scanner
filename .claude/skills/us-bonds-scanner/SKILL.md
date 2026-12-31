---
name: us-bonds-scanner
description: Look up US Treasury bonds (auction results, yields, maturity dates, CUSIPs) via the FiscalData Treasury Securities Auctions Data API. Use when the user asks to find bonds matching requirements such as maturity date, yield, interest rate, security type, term, auction/issue date, inflation-protected (TIPS), or cash management bills.
---

# US Bonds Scanner

Use the CLI in this repo — do **not** scrape fiscaldata.treasury.gov HTML or guess API URLs. The API endpoints are verified:

- Auction results (historical + recent): `.../v1/accounting/od/treasury_securities_auctions_v2`
- Upcoming auctions (announced, not yet auctioned): `.../v1/accounting/od/upcoming_auctions_v2`

Base: `https://api.fiscaldata.treasury.gov/services/api/fiscal_service`

## How to run

```bash
python3 us_bonds_scanner.py search --maturity-from 2027-01-01 --maturity-to 2027-06-01 --type Note --min-yield 3.0 --format json
python3 us_bonds_scanner.py get 91282CET4
python3 us_bonds_scanner.py upcoming --format json
```

Use `--format json` when you need to parse results; `--format table` (default) for display; `--format csv` for files.

## Translate user requirements → flags

| Requirement | Flag(s) |
|---|---|
| Maturity between dates | `--maturity-from` / `--maturity-to` |
| Auction date range | `--auction-from` / `--auction-to` (`comp_auction_close_date`) |
| Issue date range | `--issue-from` / `--issue-to` |
| Yield at auction ≥ / ≤ | `--min-yield` / `--max-yield` (`high_yield`) |
| Coupon / interest rate ≥ / ≤ | `--min-rate` / `--max-rate` (`int_rate`) |
| Type: Bill / Note / Bond | `--type` (repeatable) |
| Term ≥ / ≤ years | `--term-min-years` / `--term-max-years` |
| Inflation-protected (TIPS) | `--inflation-protected` / `--no-inflation-protected` |
| Cash Management Bill | `--cash-management-bill` |
| Exact security | `get <CUSIP>` or `search --cusip <CUSIP>` |
| Upcoming auctions | `upcoming` subcommand |

Notes on mapping:

- "Yield" in auction data = `high_yield` (highest yield bid). Bills often have `high_yield` = null — they are priced by discount margin (`high_discnt_margin`) / price, not yield. Do not drop bill results solely for null yield; report `high_discnt_margin` instead.
- "Coupon" = `int_rate`. TIPS coupons are real (inflation-adjusted) rates.
- `--limit` defaults to 100; use `--limit 0` for all matches. `--page-size` defaults to 100.
- `--sort` defaults to `maturity_date` descending; other options: `comp_auction_close_date`, `issue_date`, `high_yield`, `int_rate`, `record_date`.

## Reporting results

Report, per bond: CUSIP, security type/description, auction date, issue date, maturity date, `high_yield`, `int_rate`, `high_discnt_margin` (for bills), offering amount, term.

State clearly:

- These are **auction issuance results** (yield/rate at auction), **not current secondary-market prices or yields**. Do not present them as buyable prices today.
- `upcoming` lists announced auctions whose `record_date` may lag — check `comp_auction_close_date` and `issue_date` before claiming something is still upcoming.

## If no results

Say so, then loosen one constraint at a time (e.g. drop `--min-yield`, widen maturity range) and re-run. Do not invent bonds.

## Field reference (default output)

`cusip`, `security_type`, `security_desc`, `comp_auction_close_date`, `issue_date`, `maturity_date`, `high_yield`, `int_rate`, `high_discnt_margin`, `avg_yield`, `offering_amt`, `inflation_protected`, `security_term`. Use `--fields` with any of the ~295 API fields (e.g. `high_price`, `low_yield`, `avg_rate`, `security_term_year`).
