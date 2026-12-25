"""Read the general ledger workbook, build the clean model tables in output/ and write output/checks.json.

Every number the README and powerbi/06-checks.md quote comes from this run; the script stops when a rule it relies on does not hold.
Run from the repo root with isolated mode (the workbook is downloaded data):  python -I analysis/prepare.py
"""
import calendar
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import load_config  # noqa: E402

cfg = load_config()
OUT = cfg["output_dir"]
OUT.mkdir(exist_ok=True)
RULES = cfg["rules"]


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


wb = openpyxl.load_workbook(cfg["input_dir"] / cfg["input"], read_only=True, data_only=True)
sheet = lambda key: list(wb[cfg["sheets"][key]].iter_rows(values_only=True))

# ------------------------------------------------------------------ sheets
raw_gl = sheet("gl")
assert [h for h in raw_gl[0][:6]] == ["EntryNo", "Date", "Territory_key", "Account_key", "Details", "Amount"], raw_gl[0]
assert all(v is None or str(v).strip() == "" for r in raw_gl for v in r[6:]), "columns 7 to 12 of GL must be empty (one stray blank cell is allowed)"
gl = [r[:6] for r in raw_gl[1:]]
assert all(v is not None for r in gl for v in r), "GL has blanks"
assert all(float(r[5]) == int(r[5]) and r[5] != 0 for r in gl), "amounts must be whole and non-zero"

coa_rows = sheet("accounts")
coa = {r[0]: dict(report=r[1], klass=r[2], subclass=r[3], subclass2=r[4], group=r[5], name=r[6]) for r in coa_rows[1:]}
assert len({a["name"] for a in coa.values()}) == len(coa), "account names must be unique"
terr = {r[0]: dict(country=r[1], region=r[2]) for r in sheet("territory")[1:]}
cal = [r[0].date() for r in sheet("calendar")[1:]]
first, last = min(r[1] for r in gl).date(), max(r[1] for r in gl).date()
assert cal == [first + timedelta(days=i) for i in range((last - first).days + 1)] and len(cal) == 1096, "calendar sheet is not the GL date range"
assert {r[3] for r in gl} <= set(coa) and {r[2] for r in gl} <= set(terr)


# ------------------------------------------------------------------ debit and credit
def debit_positive(acct, amount):
    """Amount is stored in natural sign. Debit-positive value: the amount for assets, minus the amount for every other class."""
    return amount if coa[acct]["klass"] == RULES["debit_positive_class"] else -amount


# ------------------------------------------------------------------ postings: one date, one territory, one transaction type
groups = sorted({(r[1], r[2], r[4]) for r in gl})
posting_no = {g: i + 1 for i, g in enumerate(groups)}
net = defaultdict(float)
for e, d, t, a, det, amt in gl:
    net[posting_no[(d, t, det)]] += debit_positive(a, amt)
unbalanced = [k for k, v in net.items() if abs(v) > 0.005]
assert not unbalanced, f"{len(unbalanced)} postings do not balance"

types = sorted({r[4] for r in gl})
type_key = {t: i + 1 for i, t in enumerate(types)}
assert sorted(terr) == list(range(1, len(terr) + 1)), "territory keys must already be 1 to n"
# surrogate account keys, numbered in chart order (so the key also sorts the account); the source account number is kept as account_code
akey = {code: i + 1 for i, code in enumerate(sorted(coa))}
fact, deb_total, cre_total = [], 0, 0
for i, (e, d, t, a, det, amt) in enumerate(gl, 1):
    v = debit_positive(a, amt)
    deb, cre = (v, 0) if v > 0 else (0, -v)
    deb_total += deb
    cre_total += cre
    fact.append([i, d.date().isoformat(), t, akey[a], type_key[det], int(e), posting_no[(d, t, det)], int(amt), int(deb), int(cre)])
assert deb_total == cre_total
write("fact_gl.csv", ["line_key", "date", "country_key", "account_key", "type_key", "entry_no", "posting_no", "amount", "debit", "credit"], fact)

# the same rule must also hold for every month and every territory
for label, keyf in (("month", lambda r: (r[1].year, r[1].month)), ("territory", lambda r: r[2])):
    s = defaultdict(float)
    for r in gl:
        s[keyf(r)] += debit_positive(r[3], r[5])
    assert all(abs(v) < 0.005 for v in s.values()), label

# ------------------------------------------------------------------ closing entry: profit moved to retained earnings
CLOSE = RULES["closing_account_key"]
pl_net, closing = defaultdict(float), defaultdict(float)
for e, d, t, a, det, amt in gl:
    k = (d.year, d.month, t)
    if coa[a]["report"] == "Profit and Loss":
        pl_net[k] += amt
    if a == CLOSE:
        closing[k] += amt
keys = set(pl_net) | set(closing)
assert all(abs(pl_net[k] + closing[k]) < 0.005 for k in keys), "profit does not match the closing entry"

# ------------------------------------------------------------------ monthly balance: periodic snapshot, account x country x month
# One row for every account and country that ever posts, for every month from the first to the last month of the ledger. The balance is carried
# forward, so a month without a line still has a row. Debit-positive: a positive balance is a debit balance.
month_ends = [date(y, m, calendar.monthrange(y, m)[1]) for y in range(first.year, last.year + 1) for m in range(1, 13)
              if (y, m) >= (first.year, first.month) and (y, m) <= (last.year, last.month)]
month_index = {(me.year, me.month): i for i, me in enumerate(month_ends)}
movement = defaultdict(int)
for r in fact:
    movement[(r[3], r[2], month_index[(int(r[1][:4]), int(r[1][5:7]))])] += r[8] - r[9]
pairs = sorted({(r[3], r[2]) for r in fact})
snapshot = []
running = {p: 0 for p in pairs}
for mi, me in enumerate(month_ends):
    for p in pairs:
        running[p] += movement.get((p[0], p[1], mi), 0)
        snapshot.append([me.isoformat(), p[0], p[1], running[p]])
write("fact_monthly_balance.csv", ["month_end", "account_key", "country_key", "closing_balance"], snapshot)
# independent proof: rebuild every closing balance from the raw ledger lines (date order, stored amount and class rule), not from the fact rows
gl_by_date, cum, at, bad_close = sorted(gl, key=lambda r: r[1]), defaultdict(int), 0, 0
snap_at = {(r[0], r[1], r[2]): r[3] for r in snapshot}
for me in month_ends:
    while at < len(gl_by_date) and gl_by_date[at][1].date() <= me:
        e, d, t, a, det, amt = gl_by_date[at]
        cum[(akey[a], t)] += int(debit_positive(a, amt))
        at += 1
    bad_close += sum(cum[p] != snap_at[(me.isoformat(), p[0], p[1])] for p in pairs)
assert bad_close == 0, f"{bad_close} closing balances differ from the ledger lines"
unbalanced_country_months = sum(1 for me in month_ends for t in terr
                                if sum(snap_at[(me.isoformat(), p[0], p[1])] for p in pairs if p[1] == t) != 0)
assert unbalanced_country_months == 0, "closing balances must net to zero in every country and month"

# ------------------------------------------------------------------ dimensions
IS_LINES = [n for n, _ in RULES["income_statement_lines"]]


def is_line(a):
    c = coa[a]
    if c["report"] != "Profit and Loss":
        return ""
    if a == 210:
        return "Sales"
    if a == 220:
        return "Sales Returns"
    if c["subclass"] == "Cost of Sales":
        return "Cost of Sales"
    if c["subclass"] == "Operating Expenses":
        return "Operating Expenses"
    if c["subclass"] == "Depreciation & Amortization":
        return "Depreciation & Amortization"
    if c["klass"] == "Non-operating":
        return "Non-operating Items"
    if c["subclass"] == "Interest Expense":
        return "Interest Expense"
    if c["subclass"] == "Taxation":
        return "Taxation"
    raise AssertionError(a)


def level(field, parent_field):
    """Names of one chart level in chart order, each with exactly one parent (a name under two parents would need a different key)."""
    parent = {}
    for k in sorted(coa):
        assert parent.setdefault(coa[k][field], coa[k][parent_field]) == coa[k][parent_field], (field, coa[k][field])
    return parent, {n: i + 1 for i, n in enumerate(parent)}


grp_p, grp_k = level("group", "subclass2")
sc2_p, sc2_k = level("subclass2", "subclass")
sc_p, sc_k = level("subclass", "klass")
cls_p, cls_k = level("klass", "report")
rep_k = {n: i + 1 for i, n in enumerate(dict.fromkeys(cls_p.values()))}  # report order: Balance Sheet, Profit and Loss, Adjusting
# star schema: the whole chart of accounts is one dimension; every level is a column of Account, with its key to sort it
def chain(c):
    g = c["group"]
    sc2 = grp_p[g]
    sc = sc2_p[sc2]
    cls = sc_p[sc]
    rep = cls_p[cls]
    return [grp_k[g], g, sc2_k[sc2], sc2, sc_k[sc], sc, cls_k[cls], cls, rep, rep_k[rep]]


write("dim_account.csv", ["account_key", "account_code", "account", "account_group_key", "account_group", "sub_class_2_key", "sub_class_2",
                          "sub_class_key", "sub_class", "class_key", "class", "report", "report_order", "income_statement_line"],
      [[akey[k], k, c["name"], *chain(c), is_line(k)] for k, c in sorted(coa.items())])
region_key = {n: i + 1 for i, n in enumerate(dict.fromkeys(v["region"] for _, v in sorted(terr.items())))}
write("dim_country.csv", ["country_key", "country", "region_key", "region"],
      [[k, v["country"], region_key[v["region"]], v["region"]] for k, v in sorted(terr.items())])
write("dim_transaction_type.csv", ["type_key", "transaction_type"], [[type_key[t], t] for t in types])
write("dim_statement_line.csv", ["line_order", "line", "line_kind"], [[i + 1, n, kd] for i, (n, kd) in enumerate(RULES["income_statement_lines"])])
for stale in ("dim_territory.csv", "dim_is_line.csv", "dim_account_group.csv", "dim_sub_class_2.csv", "dim_sub_class.csv", "dim_class.csv",
              "dim_region.csv"):  # tables of earlier layouts
    (OUT / stale).unlink(missing_ok=True)

# ------------------------------------------------------------------ header and line: what the entry and posting numbers support (M3)
whole_groups = defaultdict(list)
for e, d, t, a, det, amt in gl:
    whole_groups[(d, t, int(e))].append((det, debit_positive(a, amt)))
m3 = {"entry_numbers_as_stored": len({r[0] for r in gl}), "entry_numbers_whole_part": len({int(r[0]) for r in gl}),
      "date_country_entry_groups": len(whole_groups),
      "date_country_entry_groups_balanced": sum(abs(sum(v for _, v in g)) < 0.005 for g in whole_groups.values()),
      "date_country_entry_groups_one_line": sum(len(g) == 1 for g in whole_groups.values()),
      "date_country_entry_groups_mixed_types": sum(len({det for det, _ in g}) > 1 for g in whole_groups.values()),
      "postings": len(groups), "postings_balanced": len(groups) - len(unbalanced),
      "lines_per_posting_min": min(Counter(posting_no[(r[1], r[2], r[4])] for r in gl).values()),
      "lines_per_posting_max": max(Counter(posting_no[(r[1], r[2], r[4])] for r in gl).values())}

# ------------------------------------------------------------------ numbers for the checks file
acct_line = {k: is_line(k) for k in coa}
years = sorted({r[1].year for r in gl})


def lines_for(rows):
    t = defaultdict(float)
    for e, d, ter, a, det, amt in rows:
        if acct_line[a]:
            t[acct_line[a]] += amt
    t = {n: int(t.get(n, 0)) for n in IS_LINES if n not in ("Net Sales", "Gross Profit", "Operating Profit", "Net Profit")}
    t["Net Sales"] = t["Sales"] + t["Sales Returns"]
    t["Gross Profit"] = t["Net Sales"] + t["Cost of Sales"]
    t["Operating Profit"] = t["Gross Profit"] + t["Operating Expenses"] + t["Depreciation & Amortization"]
    t["Net Profit"] = t["Operating Profit"] + t["Non-operating Items"] + t["Interest Expense"] + t["Taxation"]
    return t


checks = {
    "gl_lines": len(gl), "postings": len(groups), "journals_unbalanced": len(unbalanced), "entries": len({int(r[0]) for r in gl}),
    "entry_numbers_distinct_as_stored": len({r[0] for r in gl}),
    "tables": {"General Ledger": len(fact), "Monthly Balance": len(snapshot), "Date": len(cal), "Account": len(coa), "Country": len(terr),
               "Transaction Type": len(types), "Statement Line": len(IS_LINES)},
    "monthly_balance": {"rows": len(snapshot), "account_country_pairs": len(pairs), "months": len(month_ends), "first_month_end": month_ends[0].isoformat(),
                        "last_month_end": month_ends[-1].isoformat(), "closing_balances_rebuilt_from_ledger_lines": len(snapshot),
                        "closing_balances_that_differ": bad_close, "country_months_not_netting_to_zero": unbalanced_country_months,
                        "zero_balance_rows": sum(1 for r in snapshot if r[3] == 0)},
    "header_line_probe": m3,
    "account_chain": {"accounts": len(coa), "account_groups": len(grp_k), "sub_class_2": len(sc2_k), "sub_class": len(sc_k), "classes": len(cls_k),
                      "reports": len(rep_k), "regions": len(region_key), "countries": len(terr)},
    "date_range": {"start": first.isoformat(), "end": last.isoformat(), "days": len(cal)},
    "debits_total": int(deb_total), "credits_total": int(cre_total), "raw_amount_sum": int(sum(r[5] for r in gl)),
    "closing_keys_checked": len(keys), "accounts_used": len({r[3] for r in gl}),
    "by_year": {},
}
for y in years:
    rows = [r for r in gl if r[1].year == y]
    d = sum(max(debit_positive(r[3], r[5]), 0) for r in rows)
    checks["by_year"][y] = {"lines": len(rows), "postings": len({(r[1], r[2], r[4]) for r in rows}), "accounts_used": len({r[3] for r in rows}),
                            "debits": int(d),
                            "credits": int(d), "income_statement": lines_for(rows)}
checks["net_profit_by_country_last_year"] = {
    terr[t]["country"]: lines_for([r for r in gl if r[1].year == years[-1] and r[2] == t])["Net Profit"] for t in sorted(terr)}
tb = {}
for k in sorted(coa):
    mv = [debit_positive(r[3], r[5]) for r in gl if r[3] == k and r[1].year == years[-1]]
    to_date = sum(debit_positive(r[3], r[5]) for r in gl if r[3] == k)
    if mv or to_date:
        tb[coa[k]["name"]] = {"debit": int(sum(v for v in mv if v > 0)), "credit": int(-sum(v for v in mv if v < 0)), "balance_to_date": int(to_date)}
checks["trial_balance_last_year"] = tb
checks["closing_transfer_total"] = int(-sum(v for v in closing.values()))
checks["transaction_types"] = dict(Counter(r[4] for r in gl).most_common())
(OUT / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
print(json.dumps({k: checks[k] for k in ("gl_lines", "postings", "entries", "entry_numbers_distinct_as_stored", "debits_total", "credits_total",
                                          "raw_amount_sum", "closing_keys_checked", "accounts_used", "closing_transfer_total")}, indent=1))
for y in years:
    print(y, json.dumps(checks["by_year"][y]["income_statement"]))
print("prepare OK")
