# US Bonds Scanner

Look up US Treasury bonds from the FiscalData **Treasury Securities Auctions Data (Updated)** dataset — filter by maturity date, yield, interest rate, type, term, auction/issue date, TIPS, and CUSIP.

Source: https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/treasury-securities-auctions-data-updated

Verified API endpoints (from FiscalData metadata):

- Auction results: `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/treasury_securities_auctions_v2` (11,244 rows, 1979-11-15 → 2027-01-05)
- Upcoming auctions: `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/upcoming_auctions_v2`

Stdlib-only Python — no dependencies.

## Usage

```bash
# Bonds maturing in H1 2027, Notes, yield >= 3%
python3 us_bonds_scanner.py search --maturity-from 2027-01-01 --maturity-to 2027-06-01 --type Note --min-yield 3.0

# JSON output (for agents / piping)
python3 us_bonds_scanner.py search --maturity-from 2027-01-01 --maturity-to 2027-06-01 --format json

# Lookup one security
python3 us_bonds_scanner.py get 91282CET4

# Announced, not-yet-auctioned securities
python3 us_bonds_scanner.py upcoming
```

### Filters

| Flag | Meaning |
|---|---|
| `--maturity-from` / `--maturity-to` | Maturity date range |
| `--auction-from` / `--auction-to` | Competitive auction close date range |
| `--issue-from` / `--issue-to` | Issue date range |
| `--type Bill\|Note\|Bond` (repeatable) | Security type |
| `--min-yield` / `--max-yield` | `high_yield` range |
| `--min-rate` / `--max-rate` | `int_rate` (coupon) range |
| `--term-min-years` / `--term-max-years` | `security_term_year` range |
| `--inflation-protected` / `--no-inflation-protected` | TIPS or not |
| `--cash-management-bill` | Cash Management Bills only |
| `--cusip` | Exact CUSIP |
| `--fields` | Comma-separated fields to return |
| `--sort` | `maturity_date` (default), `comp_auction_close_date`, `issue_date`, `high_yield`, `int_rate`, `record_date` — descending |
| `--limit` | Max rows (default 100; `0` = unlimited) |
| `--page-size` | Rows per API page (default 100) |
| `--format table\|json\|csv` | Output format |

## Caveats

- Results are **auction issuance results** (yield/rate at auction), not current secondary-market prices/yields.
- Bills usually have `high_yield` = null — use `high_discnt_margin` / `high_price` instead.
- `upcoming` is released "as needed" and may lag; check `comp_auction_close_date` / `issue_date` before calling something upcoming.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Agent skill

`.claude/skills/us-bonds-scanner/SKILL.md` — agents use the CLI instead of scraping the FiscalData website.
