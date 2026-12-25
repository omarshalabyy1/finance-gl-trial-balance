"""Headline numbers of the ledger model, computed from the clean tables in output/ by joining them back to one flat list of ledger lines.

The numbers were captured once, before the model was redesigned, and saved in powerbi/baseline.json. After every rebuild this script
recomputes them from the current tables and fails if one differs, so a redesign cannot change a figure.

    python analysis/baseline.py          # compare output/ with powerbi/baseline.json
    python analysis/baseline.py --print  # print the headline numbers only

Standard library only. `flat_rows()` reads the normalized layout; `headline(rows)` does not depend on the layout.
"""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
BASELINE = ROOT / "powerbi" / "baseline.json"
IS_LINES = ["Sales", "Sales Returns", "Cost of Sales", "Operating Expenses", "Depreciation & Amortization", "Non-operating Items",
            "Interest Expense", "Taxation"]
FIELDS = ("date", "country", "region", "account", "account_group", "sub_class_2", "sub_class", "class", "report", "is_line", "type",
          "entry_no", "posting_no", "amount", "debit", "credit")


def read(name):
    with open(OUT / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def flat_rows():
    """One tuple per ledger line with every attribute resolved by name (FIELDS order)."""
    acct = {r["account_key"]: tuple(r[c] for c in ("account", "account_group", "sub_class_2", "sub_class", "class", "report", "income_statement_line"))
            for r in read("dim_account.csv")}
    country = {r["country_key"]: (r["country"], r["region"]) for r in read("dim_country.csv")}
    types = {r["type_key"]: r["transaction_type"] for r in read("dim_transaction_type.csv")}
    rows = []
    for r in read("fact_gl.csv"):
        a, g, s2, s, c, rep, line = acct[r["account_key"]]
        ctry, reg = country[r["country_key"]]
        rows.append((r["date"], ctry, reg, a, g, s2, s, c, rep, line, types[r["type_key"]],
                     int(r["entry_no"]), int(r["posting_no"]), int(r["amount"]), int(r["debit"]), int(r["credit"])))
    return rows


def statement(rows):
    t = defaultdict(int)
    for r in rows:
        if r[9]:
            t[r[9]] += r[13]
    t = {n: t.get(n, 0) for n in IS_LINES}
    t["Net Sales"] = t["Sales"] + t["Sales Returns"]
    t["Gross Profit"] = t["Net Sales"] + t["Cost of Sales"]
    t["Operating Profit"] = t["Gross Profit"] + t["Operating Expenses"] + t["Depreciation & Amortization"]
    t["Net Profit"] = t["Operating Profit"] + t["Non-operating Items"] + t["Interest Expense"] + t["Taxation"]
    return t


def sides(rows, key):
    out = defaultdict(lambda: {"lines": 0, "debits": 0, "credits": 0})
    for r in rows:
        o = out[key(r)]
        o["lines"] += 1
        o["debits"] += r[14]
        o["credits"] += r[15]
    return {k: {**v, "balance": v["debits"] - v["credits"]} for k, v in sorted(out.items())}


def balance_by_account(rows, up_to):
    out = defaultdict(int)
    for r in rows:
        if r[0] <= up_to:
            out[r[3]] += r[14] - r[15]
    return dict(sorted(out.items()))


def headline(rows):
    fingerprint = hashlib.sha256("\n".join(sorted("|".join(str(x) for x in r) for r in rows)).encode()).hexdigest()
    years = sorted({r[0][:4] for r in rows})
    return {
        "fact_rows": len(rows),
        "fact_fingerprint_sha256": fingerprint,
        "total_debits": sum(r[14] for r in rows),
        "total_credits": sum(r[15] for r in rows),
        "raw_amount_sum": sum(r[13] for r in rows),
        "postings": len({r[12] for r in rows}),
        "by_class_all_years": sides(rows, lambda r: r[7]),
        "by_report_all_years": sides(rows, lambda r: r[8]),
        "by_country_all_years": sides(rows, lambda r: r[1]),
        "by_region_all_years": sides(rows, lambda r: r[2]),
        "by_year": sides(rows, lambda r: r[0][:4]),
        "by_class_2020": sides([r for r in rows if r[0].startswith("2020")], lambda r: r[7]),
        "by_country_2020": sides([r for r in rows if r[0].startswith("2020")], lambda r: r[1]),
        "statement_all_years": statement(rows),
        "statement_by_year": {y: statement([r for r in rows if r[0].startswith(y)]) for y in years},
        "net_profit_by_country_by_year": {y: {c: statement([r for r in rows if r[0].startswith(y) and r[1] == c])["Net Profit"]
                                              for c in sorted({r[1] for r in rows})} for y in years},
        "trial_balance_2020_by_account": {k: {"debits": v["debits"], "credits": v["credits"]} for k, v in sides(
            [r for r in rows if r[0].startswith("2020")], lambda r: r[3]).items()},
        "balance_by_account_year_end": {y: balance_by_account(rows, f"{y}-12-31") for y in years},
    }


def snapshot_year_end(snapshot_rows, account_name):
    """Balance by account at each year end, read from the monthly balance table (not from the ledger lines)."""
    out = defaultdict(lambda: defaultdict(int))
    for r in snapshot_rows:
        if r["month_end"].endswith("-12-31"):
            out[r["month_end"][:4]][account_name[r["account_key"]]] += int(r["closing_balance"])
    return {y: dict(sorted((a, v) for a, v in d.items())) for y, d in sorted(out.items())}


if __name__ == "__main__":
    now = headline(flat_rows())
    snap = snapshot_year_end(read("fact_monthly_balance.csv"), {r["account_key"]: r["account"] for r in read("dim_account.csv")})
    if "--print" in sys.argv:
        print(json.dumps(now, indent=1))
        sys.exit(0)
    before = json.loads(BASELINE.read_text(encoding="utf-8"))
    bad = [k for k in now if before.get(k) != now[k]]
    for k in bad:
        print("DIFFERENT:", k)
    # the monthly balance table must give the same year-end balances as the ledger lines did before the redesign
    # (accounts with a zero balance are not in the monthly table when they never had a line; compare non-zero accounts and the totals)
    nz = lambda d: {y: {a: v for a, v in x.items() if v} for y, x in d.items()}
    snap_ok = nz(snap) == nz(before["balance_by_account_year_end"])
    if not snap_ok:
        bad.append("monthly balance year-end balances")
        print("DIFFERENT: monthly balance year-end balances")
    print(f"baseline check: {len(now) + 1 - len(bad)} of {len(now) + 1} headline groups identical")
    sys.exit(1 if bad else 0)
