"""Write powerbi/06-checks.md: what every card and table must show, computed from output/checks.json (never typed by hand).

Run from the repo root after analysis/prepare.py:  python analysis/write_checks.py
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
import baseline as B  # noqa: E402
c = json.loads((ROOT / "output" / "checks.json").read_text(encoding="utf-8"))
Y = c["by_year"]
cur, prev = Y["2020"], Y["2019"]
IS, IS0 = cur["income_statement"], prev["income_statement"]


def m(x):
    return f"{x / 1e6:,.1f}M" if abs(x) >= 1e6 else f"{x / 1e3:,.0f}K"


def n(x):
    return f"{x:,}"


def pct(x):
    return f"{x * 100:.1f}%"


def change(a, b):
    return (a - b) / abs(b)


def badge(d):
    return ("▲ " if d >= 0 else "▼ ") + pct(abs(d))


tb = c["trial_balance_last_year"]
tot_d = sum(v["debit"] for v in tb.values())
tot_c = sum(v["credit"] for v in tb.values())
tot_bd = sum(v["balance_to_date"] for v in tb.values() if v["balance_to_date"] > 0)
tot_bc = -sum(v["balance_to_date"] for v in tb.values() if v["balance_to_date"] < 0)
assert tot_d == tot_c == cur["debits"] and tot_bd == tot_bc, "the trial balance totals must agree"
share = cur["accounts_used"] / c["tables"]["Account"]

# the trial balance columns read the Monthly Balance table: its closing balances at 31 December 2020, account by account (all countries), must equal the
# balance to date from the ledger lines. This is the logic of the measures Closing Balance, Closing Debit Balance and Closing Credit Balance.
with open(ROOT / "output" / "dim_account.csv", encoding="utf-8", newline="") as f:
    acct_name = {r["account_key"]: r["account"] for r in csv.DictReader(f)}
with open(ROOT / "output" / "fact_monthly_balance.csv", encoding="utf-8", newline="") as f:
    snap = list(csv.DictReader(f))
last_month = max(r["month_end"] for r in snap)
close = defaultdict(int)
for r in snap:
    if r["month_end"] == last_month:
        close[acct_name[r["account_key"]]] += int(r["closing_balance"])
assert last_month == "2020-12-31"
assert {a: v for a, v in close.items() if v} == {a: v["balance_to_date"] for a, v in tb.items() if v["balance_to_date"]}, "monthly balance differs from the ledger"
assert sum(max(v, 0) for v in close.values()) == tot_bd and -sum(min(v, 0) for v in close.values()) == tot_bc

# baseline: the numbers captured before the redesign against the numbers of the current tables
before = json.loads((ROOT / "powerbi" / "baseline.json").read_text(encoding="utf-8"))
now = B.headline(B.flat_rows())
groups_same = sum(before[k] == now[k] for k in now)
assert groups_same == len(now), "the redesign changed a headline number: run analysis/baseline.py"
lines = ["# 6. Checks", "",
         "The numbers each page must show. Every value below is computed by `analysis/write_checks.py` from `output/checks.json`,",
         "which `analysis/prepare.py` writes from the source workbook. If a card shows anything else, the build is wrong.", "",
         "Slicers as the report opens: Year 2020 on every page, everything else cleared. Amounts are shown as stored.", "",
         "## Row counts (Data view)", "", "| # | Table | Rows |", "|---|---|---|"]
for i, (t, k) in enumerate(c["tables"].items(), 1):
    lines.append(f"| C{i} | `{t}` | {n(k)} |")
mbk = c["monthly_balance"]
lines += ["", f"`Date` is a calculated table, one row per day from {c['date_range']['start']} to {c['date_range']['end']} ({n(c['date_range']['days'])} days).",
          f"`Monthly Balance`: {n(mbk['account_country_pairs'])} account and country pairs x {mbk['months']} month-ends; "
          f"{n(mbk['closing_balances_rebuilt_from_ledger_lines'])} closing balances rebuilt from the ledger lines, {mbk['closing_balances_that_differ']} differ; "
          f"closing balances net to zero in every country and month ({mbk['country_months_not_netting_to_zero']} do not).", "",
          "## Facts about the ledger", "",
          f"- {n(c['gl_lines'])} ledger lines in {n(c['postings'])} postings (one date, one country, one transaction type); every posting balances.",
          f"- Debits {n(c['debits_total'])} and credits {n(c['credits_total'])} over the whole period; they are equal.",
          f"- The stored amounts sum to {n(c['raw_amount_sum'])}, not zero: the stored amount is in natural sign, which is why debit and credit are derived.",
          f"- The entry number is not a key: {n(c['entries'])} entry numbers (whole part), but {n(c['entry_numbers_distinct_as_stored'])} distinct values as stored, "
          "because a stored 1.10 reads as 1.1.",
          f"- The monthly closing entry was checked for {c['closing_keys_checked']} months x countries: profit equals the amount moved to retained earnings every time "
          f"({n(c['closing_transfer_total'])} in total, which is the net profit of all three years).", ""]
k = len(c["tables"]) + 1


def table(title, header, rows):
    global k
    out = ["", f"## {title}", "", "| # | " + " | ".join(header) + " |", "|---|" + "---|" * len(header)]
    for r in rows:
        out.append(f"| C{k} | " + " | ".join(r) + " |")
        k += 1
    return out


lines += table("Trial balance page (Year 2020, all countries)", ["Visual", "Must show"], [
    ["Debits card", f"{m(cur['debits'])}, reference Credits {m(cur['credits'])}, badge ✓ Balanced"],
    ["Net profit card", f"{m(IS['Net Profit'])}, reference Closing entry {m(IS['Net Profit'])}, badge ✓ Matches closing entry"],
    ["Postings card", f"{n(cur['postings'])}, reference Lines {n(cur['lines'])}, badge {cur['lines'] / cur['postings']:.1f} lines each"],
    ["Accounts used card", f"{cur['accounts_used']}, reference In chart {c['tables']['Account']}, badge {share * 100:.0f}% of chart"]])
lines += table("Trial balance table (Year 2020; amounts, then balances to 31 Dec 2020)", ["Account", "Debits", "Credits", "Debit balance", "Credit balance"], [
    [a, n(v["debit"]), n(v["credit"]), n(max(v["balance_to_date"], 0)), n(max(-v["balance_to_date"], 0))] for a, v in tb.items()]
    + [["**Total**", f"**{n(tot_d)}**", f"**{n(tot_c)}**", f"**{n(tot_bd)}**", f"**{n(tot_bc)}**"]])
lines += table("Income statement page (Year 2020 against 2019, all countries)", ["Line", "2020", "2019", "Change"], [
    [name, n(IS[name]), n(IS0[name]), f"{change(IS[name], IS0[name]) * 100:+.1f}%"] for name in
    ["Sales", "Sales Returns", "Net Sales", "Cost of Sales", "Gross Profit", "Operating Expenses", "Depreciation & Amortization", "Operating Profit",
     "Non-operating Items", "Interest Expense", "Taxation", "Net Profit"]])
lines += table("Income statement cards (Year 2020)", ["Card", "Must show"], [
    [name, f"{m(IS[name])}, prior year {m(IS0[name])}, {badge(change(IS[name], IS0[name]))}"] for name in ["Net Sales", "Gross Profit", "Operating Profit", "Net Profit"]])
lines += table("Net profit by country (Year 2020)", ["Country", "Net profit"], [[a, n(v)] for a, v in c["net_profit_by_country_last_year"].items()])
lines += table("Account drill-down page (Year 2020, no account filter)", ["Visual", "Must show"], [
    ["Debits card", f"{m(cur['debits'])}, reference Credits {m(cur['credits'])}, badge Net debit 0"],
    ["Net movement card", "0, reference Balance to date 0, badge Net debit"],
    ["Postings card", f"{n(cur['postings'])}, reference Lines {n(cur['lines'])}"]])
lines += ["", "Pick one account in the Account slicer: the postings table then lists only that account's lines, and Debits and Credits in the table add up to the cards."]


def row(label, a, b):
    return [label, n(a) if isinstance(a, int) else str(a), n(b) if isinstance(b, int) else str(b), "identical" if a == b else "DIFFERENT"]


bl = [row("Ledger lines", before["fact_rows"], now["fact_rows"]), row("Debits, whole period", before["total_debits"], now["total_debits"]),
      row("Credits, whole period", before["total_credits"], now["total_credits"]), row("Stored amounts, sum", before["raw_amount_sum"], now["raw_amount_sum"]),
      row("Postings", before["postings"], now["postings"]),
      row("SHA-256 of the ledger lines (first 16 characters)", before["fact_fingerprint_sha256"][:16], now["fact_fingerprint_sha256"][:16])]
for y in ("2018", "2019", "2020"):
    bl.append(row(f"Net profit {y}", before["statement_by_year"][y]["Net Profit"], now["statement_by_year"][y]["Net Profit"]))
bl.append(row("Net profit, all years", before["statement_all_years"]["Net Profit"], now["statement_all_years"]["Net Profit"]))
for k_, v in before["by_class_all_years"].items():
    bl.append(row(f"Balance to date, class {k_}", v["balance"], now["by_class_all_years"][k_]["balance"]))
for k_, v in before["by_country_all_years"].items():
    bl.append(row(f"Debits, country {k_}", v["debits"], now["by_country_all_years"][k_]["debits"]))
lines += ["", "## Baseline before and after the redesign", "",
          "`powerbi/baseline.json` holds the headline numbers captured from the tables before the model was redesigned (7 tables, 4 relationships). "
          f"`analysis/baseline.py` recomputes {len(now)} groups from the current tables and fails if one differs; today {groups_same} of {len(now)} are identical. "
          "The sample below is written from both sides. Year-end balances of every account are also read from `Monthly Balance` and compared.", ""]
lines += table("Baseline against now", ["Number", "Before", "After", "Result"], bl)
lines += ["", "## If a number is off", "", "| Symptom | Likely cause |", "|---|---|",
          "| Every amount is zero or blank | `OutputFolder` points to the wrong folder: set it to the full path of `output\\`, then Refresh |",
          "| Debits and credits differ | the debit and credit columns were rebuilt from the amount with a different rule; rerun `analysis/prepare.py` |",
          "| Closing balances are blank | `Date` is not marked as the date table, or the relationship from `Monthly Balance`[Month End] to `Date`[Date] is missing |",
          "| Net profit and closing entry differ | an account that is not profit and loss is inside the income statement lines: check `Income Statement Line` |", ""]
(ROOT / "powerbi" / "06-checks.md").write_text("\n".join(lines), encoding="utf-8")
print("wrote powerbi/06-checks.md,", k - 1, "check rows")
