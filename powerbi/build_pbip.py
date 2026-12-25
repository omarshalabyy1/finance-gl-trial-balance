"""Write the Power BI project (gl-trial-balance.pbip) from output/ (analysis/prepare.py), powerbi/measures.py and the page layout below.

Run from the repo root, after analysis/prepare.py:  python powerbi/build_pbip.py [--no-backgrounds]
Writes: TMDL semantic model, PBIR report, theme and the drawn page backgrounds (Pillow, no browser).
"""
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from config import load_config  # noqa: E402
from measures import M as MEASURES  # noqa: E402
import pbip_lib as L  # noqa: E402
import pil_render as R  # noqa: E402
from diagram import write_diagram, write_layout  # noqa: E402
from pbip_lib import (chart, column, container, guid, in_filter, kpi_card, matrix, nav_button, slicer, textbox, top_n, write)  # noqa: E402

cfg = load_config()
checks = json.loads((cfg["output_dir"] / "checks.json").read_text(encoding="utf-8"))
brand = json.loads((HERE / "brand" / "brand.json").read_text(encoding="utf-8"))
st = L.Style(brand)
NAME = "gl-trial-balance"
REP, SEM = HERE / f"{NAME}.Report", HERE / f"{NAME}.SemanticModel"
BASE_THEME, CUSTOM_THEME = "CY26SU09", "LedgerTheme.json"
DEFAULT_YEAR = cfg["report"]["default_year"]
NO_BACKGROUNDS = "--no-backgrounds" in sys.argv
OUTPUT = str(cfg["output_dir"].absolute()) + "\\"


# ================================================================== semantic model
def col(name, dtype, source=None, hidden=False, fmt=None, m_type=None, summarize="none", **kw):
    c = {"name": name, "dtype": dtype, "hidden": hidden, "fmt": fmt, "summarize": summarize, **kw}
    if source:
        c["source"], c["m_type"] = source, m_type
    return c


def csv_table(name, file, columns, role, grain, desc, why):
    return {"name": name, "kind": "m", "role": role, "grain": grain, "desc": desc, "why": why, "columns": columns, "m": L.m_csv(file, columns)}


def key(name, source, desc):
    return col(name, "int64", source, True, "0", INT, key=True, desc=desc)


def fk(name, source, target):
    return col(name, "int64", source, True, "0", INT, desc=f"Key of the {target} this row belongs to. Hidden: use the {target} columns instead.")


NUM, TEXT, INT, DATE = "type number", "type text", "Int64.Type", "type date"
d0, d1 = (date.fromisoformat(checks["date_range"][k]) for k in ("start", "end"))
def level(name, stem, desc):
    """A level kept as columns of its dimension: the name, sorted by a hidden chart-order key."""
    return [col(f"{name} Key", "int64", f"{stem}_key", True, "0", INT, desc=f"Position of the {name.lower()} in the source order. Sorts the {name} column."),
            col(name, "string", stem, False, None, TEXT, sort_by=f"{name} Key", desc=desc)]


# Each table: name, kind, role, grain (one sentence), desc (shown in Power BI), why (rule M10), columns. Order = presentation order of the model.
TABLES = [
    csv_table("General Ledger", "fact_gl.csv", [
        key("Line Key", "line_key", "Surrogate key of the ledger line, numbered in source order."),
        col("Date", "dateTime", "date", True, "dd mmm yyyy", DATE, desc="Posting date of the line. Hidden join column to the Date table."),
        fk("Country Key", "country_key", "Country"),
        fk("Account Key", "account_key", "Account"),
        fk("Type Key", "type_key", "Transaction Type"),
        col("Entry No", "int64", "entry_no", False, "0", INT, desc="The entry number stored in the source, whole part only. It is not unique: the same number is used again on other dates and in other countries."),
        col("Posting No", "int64", "posting_no", False, "0", INT,
            desc="One date, one country and one transaction type, numbered by the preparation script. Every posting balances. A degenerate dimension: it is kept on the line."),
        col("Amount", "int64", "amount", True, "#,0;-#,0", INT, desc="Amount as stored in the source: assets and liabilities going up are plus, income is plus, expenses are minus."),
        col("Debit", "int64", "debit", True, "#,0", INT, desc="Debit side of the line, derived from the stored amount and the account class. Use the measure Debits."),
        col("Credit", "int64", "credit", True, "#,0", INT, desc="Credit side of the line, derived from the stored amount and the account class. Use the measure Credits.")],
        "Fact", "One row per ledger line: one date, one country, one account and one transaction type, with the amount as stored plus the debit and credit derived from it.",
        "The ledger lines: one signed amount per line, with the debit and credit derived from it. Hidden columns except the two numbers that identify a posting; use the measures.",
        "Fact of the ledger-entry process; every page reads it."),
    csv_table("Monthly Balance", "fact_monthly_balance.csv", [
        col("Month End", "dateTime", "month_end", True, "dd mmm yyyy", DATE, desc="Last day of the month the balance is for. Hidden join column to the Date table."),
        fk("Account Key", "account_key", "Account"),
        fk("Country Key", "country_key", "Country"),
        col("Closing Balance", "int64", "closing_balance", True, "#,0;-#,0;0",  INT,
            desc="Balance at the end of the month, debit-positive, since the first posting (the ledger has no opening balances). Not additive over months: use the measure Closing Balance.")],
        "Fact (periodic snapshot)", "One row per account, country and month-end, for every account and country that ever posts, in every month of the ledger; the balance is carried forward.",
        "Month-end balance of every account in every country. A periodic snapshot built from the ledger lines; the balance is semi-additive (add it across accounts, never across months).",
        "Second fact (M2): the trial balance columns and the balance line on the drill-down page read it."),
    {"name": "Date", "kind": "calculated", "category": "Time", "role": "Dimension",
     "grain": "One row per calendar day from the first to the last day of the ledger.",
     "desc": "Calendar: one row per day. Marked as the date table. The ledger lines join on the posting date, the monthly balance on the last day of the month.",
     "why": "Shared by both facts; Year slicer on every page, Month and Year Month on the charts.",
     "columns": [
        col("Date", "dateTime", fmt="dd mmm yyyy", key=True, calc=True, desc="Calendar day."),
        col("Year", "int64", fmt="0", calc=True, desc="Calendar year."),
        col("Quarter", "string", calc=True, desc="Quarter of the year, for example Qtr 2."),
        col("Month Number", "int64", fmt="0", hidden=True, calc=True, desc="Month of the year, 1 to 12. Sorts the Month column."),
        col("Month", "string", calc=True, sort_by="Month Number", desc="Month name, three letters."),
        col("Year Month Number", "int64", fmt="0", hidden=True, calc=True, desc="Year times 100 plus month. Sorts the Year Month column."),
        col("Year Month", "string", calc=True, sort_by="Year Month Number", desc="Year and month as yyyy-MM.")],
     "dax": f"""ADDCOLUMNS (
    CALENDAR ( DATE ( {d0.year}, {d0.month}, {d0.day} ), DATE ( {d1.year}, {d1.month}, {d1.day} ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Qtr " & QUARTER ( [Date] ),
    "Month Number", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year Month Number", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
    "Year Month", FORMAT ( [Date], "yyyy-MM" )
)"""},
    csv_table("Account", "dim_account.csv", [
        key("Account Key", "account_key", "Surrogate key of the account, numbered in chart-of-accounts order. Sorts the Account column."),
        col("Account Code", "int64", "account_code", False, "0", INT, desc="Account number in the source chart of accounts, for example 210."),
        col("Account", "string", "account", False, None, TEXT, sort_by="Account Key", desc="Account name, for example Cash at Bank, in chart order."),
        *level("Account Group", "account_group",
               "Group of accounts, for example Receivables or Staff Costs. Where the chart has no group for an account, the group repeats the account name."),
        *level("Sub Class 2", "sub_class_2", "Second-level sub class, for example Current Assets or Marketing."),
        *level("Sub Class", "sub_class", "Sub class, for example Assets, Liabilities, Sales or Operating Expenses."),
        *level("Class", "class", "Account class, for example Assets, Trading account or Operating account."),
        col("Report", "string", "report", False, None, TEXT, sort_by="Report Order",
            desc="Statement the account belongs to: Balance Sheet, Profit and Loss or Adjusting (the monthly closing entry)."),
        col("Report Order", "int64", "report_order", True, "0", INT, desc="Position of the report: balance sheet, profit and loss, adjusting. Sorts the Report column."),
        col("Income Statement Line", "string", "income_statement_line", True, None, TEXT,
            desc="Income statement line the account belongs to (Sales, Cost of Sales and so on). Empty for balance sheet and adjusting accounts. The income statement measures filter on it.")],
        "Dimension", "One row per account of the chart of accounts (54), whether or not it has lines.",
        "The chart of accounts in one table: each account with its account group, sub classes, class and report.",
        "Both facts join to it; the drill-down and class slicers, the trial balance rows, the top-8 treemap and the measure Profit Transferred use it."),
    csv_table("Country", "dim_country.csv", [
        key("Country Key", "country_key", "Surrogate key of the country (the source territory key, already 1 to 7)."),
        col("Country", "string", "country", False, None, TEXT, sort_by="Country Key", desc="Country of the entity that books the line. The ledger has no departments: the entity is the country."),
        *level("Region", "region", "North America, Europe or Oceania.")],
        "Dimension", "One row per country (7), the entity that books the lines.",
        "The countries (the source calls them territories), each with its region.",
        "Both facts join to it; Country slicer and the country bar charts."),
    csv_table("Transaction Type", "dim_transaction_type.csv", [
        key("Type Key", "type_key", "Surrogate key of the transaction type, numbered alphabetically."),
        col("Transaction Type", "string", "transaction_type", False, None, TEXT, desc="What the posting was for, for example Cash Sales or Credit Expenses.")],
        "Dimension", "One row per transaction type (31).",
        "The kind of posting. Only the ledger lines carry it: the monthly balance is not split by type.",
        "Top-8 transaction types chart on the trial balance page."),
    csv_table("Statement Line", "dim_statement_line.csv", [
        col("Line Order", "int64", "line_order", True, "0", INT, desc="Position of the line in the income statement. Sorts the Line column."),
        col("Line", "string", "line", False, None, TEXT, sort_by="Line Order",
            desc="Row of the income statement, from Sales to Net Profit. The measure Line Amount reads the row and returns its amount."),
        col("Line Kind", "string", "line_kind", True, None, TEXT, desc="Line, subtotal or total.")],
        "Disconnected axis", "One row per line of the income statement (12).",
        "Disconnected on purpose: it only supplies the twelve rows of the income statement table. Four of them are subtotals of several accounts, so a relationship cannot filter them; the measure Line Amount picks the amount for each row.",
        "Rows of the income statement table; read by the measures Line Amount, Line Amount PY and Line vs PY %."),
    {"name": "_Measures", "kind": "m", "role": "Measures", "grain": "No rows: holds the measures only.", "why": "",
     "desc": "All measures of the model, in display folders. No data.",
     "columns": [col("Column1", "string", "Column1", True, desc="Placeholder column that lets the table exist. Hidden.")],
     "m": "let\n    Source = #table ( type table [Column1 = text], {} )\nin\n    Source", "measures": MEASURES},
]
# every relationship: many side first, one side second; all one to many, single direction, active
REL = [("General Ledger", "Date", "Date", "Date"), ("General Ledger", "Account Key", "Account", "Account Key"),
       ("General Ledger", "Country Key", "Country", "Country Key"), ("General Ledger", "Type Key", "Transaction Type", "Type Key"),
       ("Monthly Balance", "Month End", "Date", "Date"), ("Monthly Balance", "Account Key", "Account", "Account Key"),
       ("Monthly Balance", "Country Key", "Country", "Country Key")]
roles = {t["name"]: t["role"] for t in TABLES}
assert all(roles[f].startswith("Fact") and roles[t] == "Dimension" for f, _, t, _ in REL), "star schema: every relationship goes from a fact to a dimension"

# every table, column and measure carries a description (M11)
assert all(t.get("desc") for t in TABLES) and all(c.get("desc") for t in TABLES for c in t["columns"]) and all(m.get("desc") for m in MEASURES)

dax = ["// Every measure of the model. Written by build_pbip.py from powerbi/measures.py; edit that file, not this one.", ""]
folder = None
for m in MEASURES:
    if m["folder"] != folder:
        folder = m["folder"]
        dax += [f"// ===== Display folder: {folder}", ""]
    dax += [f"// {m['desc']}" + (f" Format: {m['fmt']}" if m.get("fmt") else ""), f"{m['name']} =", m["expr"], ""]
write(HERE / "03-measures.dax", "\n".join(dax))

subprocess.run([sys.executable, str(HERE / "make_theme.py"),
                str(HERE / "brand" / "brand.json"), str(HERE / "theme.json"), "--name", "LedgerTheme"], check=True)

tj = HERE / "theme.json"  # the callout (KPI value) is 22 pt so it fits above the reference line
theme = json.loads(tj.read_text(encoding="utf-8"))
theme["textClasses"]["callout"]["fontSize"] = 22
tj.write_text(json.dumps(theme, indent=2), encoding="utf-8")

# ================================================================== page layout (1280 x 720)
X0, CW, G = 216, 1048, 16
KY, KH = 88, 112
Y1, H1, Y2, H2 = 212, 232, 460, 250
NAV = [("Home", "pg00Home", "home"), ("Trial balance", "pg01Trial", "table"), ("Income", "pg02Income", "chart-column"),
       ("Drill-down", "pg03Drill", "filter")]
TILES = {"pg01Trial": ("Trial balance", "Debits, credits and balances by account", "table"),
         "pg02Income": ("Income statement", "Every line, month by month, against last year", "chart-column"),
         "pg03Drill": ("Account drill-down", "From an account to its postings", "filter")}


def kpi_rects(n):
    w = (CW - (n - 1) * G) // n
    return [(X0 + i * (w + G), KY, w, KH) for i in range(n)]


def at(rect, z):
    return rect[0] + 10, rect[1] + 6, rect[2] - 20, rect[3] - 12, z


def frame(pid, title, sub, slicers):
    vis = [textbox(st, "brandName", "Finance report", 66, 12, 130, 34, 400, "10pt", True, "#FFFFFF"),
           textbox(st, "brandSub", "General ledger", 66, 40, 130, 34, 401, "8pt", False, "#9FB3C2"),
           textbox(st, "footnote", "Amounts as stored.", 14, 676, 172, 34, 402, "8pt", False, "#9FB3C2")]
    for i, (label, target, _) in enumerate(NAV):
        vis.append(nav_button(st, f"nav{i}{label.split()[0]}"[:50], target, 20, 110 + 46 * i, 160, 38, 450 + i, f"Open {label}", label,
                              active=target == pid))
    placed, x = [], X0 + CW
    for sp in reversed(slicers):
        x -= sp["w"]
        placed.append((sp, x))
        x -= 8
    text_w = min(560, placed[-1][1] - X0 - 12)
    vis += [textbox(st, "headerTitle", title, X0, 8, text_w, 42, 500, "15pt", True, st.navy),
            textbox(st, "headerSubtitle", sub, X0, 48, text_w, 28, 501, "9pt", False, st.muted)]
    for j, (sp, xx) in enumerate(reversed(placed)):
        vis.append(slicer(st, sp["name"], sp["entity"], sp["prop"], sp["header"], xx, 10, sp["w"], 600 + j,
                          single=sp.get("single", False), pick=sp.get("pick"), sync=sp.get("sync")))
    return vis


def kpis(specs):
    """specs: (value measure, title, reference measure, reference title, badge base, units[, decimals])."""
    vis, rects = [], kpi_rects(len(specs))
    for i, (sp, (x, y, w, h)) in enumerate(zip(specs, rects)):
        m, title, ref, ref_title, base, units = sp[:6]
        dec = sp[6] if len(sp) > 6 else 1
        vis.append(kpi_card(st, f"kpi{i}{m.split()[0]}"[:50], m, title, ref, ref_title, base, x + 10, y + 6, w - 20 - 40, h - 12, 1000 + i, units, dec))
    return vis, rects


SL_YEAR = dict(name="slicerYear", entity="Date", prop="Year", header="Year", w=130, single=True,
               pick=in_filter("Date", "Year", [f"{DEFAULT_YEAR}L"]), sync="Year")
SL_COUNTRY = dict(name="slicerCountry", entity="Country", prop="Country", header="Country", w=170, sync="Country")
def ref_line(visual, measure_name, label, axis="y1AxisReferenceLine"):
    """Analytics pane line whose value is a measure."""
    visual["visual"]["objects"][axis] = [{"properties": {
        "show": L.lit("true"), "value": {"expr": L.measure(measure_name)}, "lineColor": L.colour("#0E1630"), "style": L.s("dashed"),
        "transparency": L.lit("30D"), "displayName": L.s(label), "dataLabelShow": L.lit("true"), "dataLabelText": L.s("Name"),
        "dataLabelHorizontalPosition": L.s("Right")}, "selector": {"id": "1"}}]
    return visual


def treemap(visual):
    visual["visual"]["visualType"] = "treemap"
    state = visual["visual"]["query"]["queryState"]
    state["Group"], state["Values"] = state.pop("Category"), state.pop("Y")
    visual["visual"]["objects"] = {"legend": [{"properties": {"show": L.lit("false")}}],
                                   "categoryLabels": [{"properties": {"show": L.lit("true")}}], "labels": [{"properties": {"show": L.lit("true")}}]}
    return visual


def combo(visual, line_measure):
    """Columns (amount) with a line (rate) on a second axis."""
    visual["visual"]["visualType"] = "lineClusteredColumnComboChart"
    visual["visual"]["query"]["queryState"]["Y2"] = {"projections": [L.proj(L.measure(line_measure))]}
    visual["visual"]["objects"]["legend"] = [{"properties": {"show": L.lit("true"), "position": L.s("Top")}}]
    visual["visual"]["objects"].pop("dataPoint", None)  # the legend must show the theme colour of the columns
    return visual


SL_CLASS = dict(name="slicerClass", entity="Account", prop="Class", header="Account class", w=190, sync="Class")
SL_ACCOUNT = dict(name="slicerAccount", entity="Account", prop="Account", header="Account", w=200, sync="Account")
MU = "1000000D"
PAGES = []

# ---- Trial balance
k, kr = kpis([("Debits", "Debits", "Credits", "Credits", "Debits balance check", MU),
              ("Net Profit", "Net profit", "Profit Transferred", "Closing entry", "Net profit closing check", MU),
              ("Postings", "Postings", "Lines", "Lines", "Postings lines", None, 0),
              ("Accounts Used", "Accounts used", "Accounts in Chart", "In chart", "Accounts used share", None, 0)])
r = [(X0, Y1, 600, H1), (X0 + 600 + G, Y1, 432, H1), (X0, Y2, 516, H2), (X0 + 516 + G, Y2, 516, H2)]
vis = frame("pg01Trial", "Trial balance", "Debits and credits of the period, and balances to date",
            [SL_YEAR, SL_COUNTRY]) + k + [
    matrix(st, "mxTrialBalance", *at(r[0], 2000), "Do debits equal credits, account by account?",
           [column("Account", "Class"), column("Account", "Account Group"), column("Account", "Account")],
           [("Debits", "Debits"), ("Credits", "Credits"), ("Closing Debit Balance", "Debit bal."), ("Closing Credit Balance", "Credit bal.")],
           bold_totals=True),
    ref_line(chart(st, "colMonthly", "clusteredColumnChart", *at(r[1], 2001), "Do debits and credits match every month?", column("Date", "Month"),
                   ["Debits", "Credits"], sort_by=column("Date", "Month Number"), descending=False, legend=True,
                   colours=[brand["accent"], brand["dark"]]), "Median Monthly Debits", "Median month debits"),
    treemap(chart(st, "barAccounts", "barChart", *at(r[2], 2002), "Which accounts take the most debits?", column("Account", "Account"), ["Debits"],
                  filters=[top_n("fTop8Accounts", "Account", "Account", 8, "Debits")])),
    chart(st, "barTypes", "barChart", *at(r[3], 2003), "Which transaction types post the most?", column("Transaction Type", "Transaction Type"),
          ["Postings"], labels=L.data_labels(True), filters=[top_n("fTop8Types", "Transaction Type", "Transaction Type", 8, "Postings")])]
PAGES.append(("pg01Trial", "Trial balance", vis, kr + r, ["banknote", "piggy-bank", "table", "check-circle"]))

# ---- Income statement
k, kr = kpis([("Net Sales", "Net sales", "Net Sales PY", "Prior year", "Net Sales vs prior year", MU),
              ("Gross Profit", "Gross profit", "Gross Profit PY", "Prior year", "Gross Profit vs prior year", MU),
              ("Operating Profit", "Operating profit", "Operating Profit PY", "Prior year", "Operating Profit vs prior year", MU),
              ("Net Profit", "Net profit", "Net Profit PY", "Prior year", "Net Profit vs prior year", MU)])
r = [(X0, Y1, CW, 270), (X0, Y1 + 270 + G, 516, 212), (X0 + 516 + G, Y1 + 270 + G, 516, 212)]
vis = frame("pg02Income", "Income statement", "Every line by month, in the year you pick", [SL_YEAR, SL_COUNTRY]) + k + [
    matrix(st, "mxIncome", *at(r[0], 2000), "How did each line move month by month?", [column("Statement Line", "Line")],
           [("Line Amount", "Amount")], columns=[column("Date", "Month")]),
    ref_line(combo(chart(st, "colNetProfit", "clusteredColumnChart", *at(r[1], 2001), "Is net profit steady through the year?", column("Date", "Month"),
                         ["Net Profit"], sort_by=column("Date", "Month Number"), descending=False), "Net Margin %"),
             "Net Margin %", "Overall net margin", "y2AxisReferenceLine"),
    chart(st, "barCountry", "barChart", *at(r[2], 2002), "Which countries earn the most?", column("Country", "Country"), ["Net Profit"],
          labels=L.data_labels(True, "1000D", 0))]
PAGES.append(("pg02Income", "Income statement", vis, kr + r, ["trending-up", "chart-line", "table", "piggy-bank"]))

# ---- Account drill-down
k, kr = kpis([("Debits", "Debits", "Credits", "Credits", "Debits side", MU),
              ("Net Movement", "Net movement", "Closing Balance", "Balance to date", "Net movement side", MU),
              ("Postings", "Postings", "Lines", "Lines", "Postings lines", None, 0),
              ("Accounts Used", "Accounts used", "Accounts in Chart", "In chart", "Accounts used share", None, 0)])
r = [(X0, Y1, 600, 232), (X0 + 600 + G, Y1, 432, 232), (X0, Y2, CW, 250)]
vis = frame("pg03Drill", "Account drill-down", "Pick an account class or account to see its postings",
            [SL_YEAR, SL_CLASS, SL_ACCOUNT]) + k + [
    chart(st, "lnBalance", "lineChart", *at(r[0], 2000), "How did the balance move month by month?", column("Date", "Year Month"),
          ["Net Movement", "Closing Balance"], legend=True, colours=[brand["accent"], brand["neutral"]], dashed=["Closing Balance"],
          sort_by=column("Date", "Year Month Number")),
    treemap(chart(st, "barCountry", "barChart", *at(r[1], 2001), "Which countries post the most?", column("Country", "Country"), ["Debits"])),
    matrix(st, "tbPostings", *at(r[2], 2002), "Which postings sit behind the numbers?",
           [column("Date", "Date"), column("General Ledger", "Posting No"), column("General Ledger", "Entry No"),
            column("Transaction Type", "Transaction Type"), column("Country", "Country"), column("Account", "Account")],
           [("Debits", "Debit"), ("Credits", "Credit")], vtype="tableEx", sort_field=column("Date", "Date"), descending=True)]
PAGES.append(("pg03Drill", "Drill-down", vis, kr + r, ["banknote", "chart-line", "table", "check-circle"]))


# ================================================================== drawn backgrounds (Pillow, see pil_render.py)
def draw_page(pid, rects, kpi_icons, out):
    c = R.Canvas(st.page, HERE / "icons")
    c.gradient(0, 0, 200, 720, st.dark, "#0A1020")
    c.rect(20, 18, 40, 40, st.accent, 12)
    c.icon("banknote", 28, 26, 24, "#FFFFFF")
    c.rect(20, 80, 160, 1, "#2A3556")
    idx = [t for _, t, _ in NAV].index(pid)
    c.rect(14, 110 + 46 * idx, 172, 38, st.accent, 10)
    for i, (_, nid, ic) in enumerate(NAV):
        c.icon(ic, 34, 110 + 46 * i + 9, 20, "#FFFFFF" if nid == pid else "#9FB3C2")
    for x, y, w, h in rects:
        c.card(x, y, w, h)
    c.cards_done(st.navy, cards=rects)
    for (x, y, w, h), ic in zip(rects[:len(kpi_icons)], kpi_icons):
        c.rect(x + w - 52, y + 14, 38, 38, st.soft, 11)
        c.icon(ic, x + w - 52 + 9, y + 14 + 9, 20, st.accent)
        c.rect(x + 18, y, 30, 3, st.accent, 1)
    return c.save(out)


# ================================================================== cover: dark page, how to read, three numbered cards
HOW = ["Debits equal credits in every posting.", "Pick a year at the top right of each page.",
       "The drill-down ends at the postings behind a figure."]
CARD_X, CARD_W, CARD_H = 620, 588, 112
CARD_Y = [178, 306, 434]


def draw_home(out):
    c = R.Canvas(st.dark, HERE / "icons")
    c.gradient(0, 0, 1280, 720, st.dark, "#080D1C")
    c.circle(1180, 60, 230, st.accent, 0.10)
    c.circle(1262, 150, 120, st.accent, 0.12)
    c.circle(40, 710, 180, st.accent, 0.07)
    c.rect(72, 64, 48, 48, st.accent, 14)
    c.icon("banknote", 83, 75, 26, "#FFFFFF")
    c.text(134, 86, "Finance report", 14, "#FFFFFF", "bold")
    c.text(134, 106, "General ledger", 12, "#9FB3C2")
    c.text(72, 214, "General ledger", 54, "#FFFFFF", "bold")
    c.text(72, 276, "to trial balance", 54, "#FFFFFF", "bold")
    c.rect(72, 304, 72, 4, st.accent, 2)
    c.text(72, 346, "Every posting, the trial balance that proves it,", 15, "#C9D6E2")
    c.text(72, 370, "and the income statement it feeds.", 15, "#C9D6E2")
    c.rect(72, 418, 470, 176, "#141D3B", 16, "#26335C")
    c.text(96, 452, "HOW TO READ", 12, "#8DB0FF", "bold", spacing=2)
    for i, line in enumerate(HOW):
        c.icon("check-circle", 96, 470 + i * 38, 20, st.accent)
        c.text(128, 486 + i * 38, line, 13, "#DCE6EC")
    for i, (y, p) in enumerate(zip(CARD_Y, [p for _, p, _ in NAV[1:]]), 1):
        name, desc, ic = TILES[p]
        c.rect(CARD_X, y, CARD_W, CARD_H, "#141D3B", 18, "#26335C")
        c.rect(CARD_X + 24, y + 32, 48, 48, st.accent, 14)
        c.icon(ic, CARD_X + 36, y + 44, 24, "#FFFFFF")
        c.text(CARD_X + 96, y + 56, name, 20, "#FFFFFF", "bold")
        c.text(CARD_X + 96, y + 82, desc, 13, "#9FB3C2")
        c.text(CARD_X + CARD_W - 110, y + 56, f"0{i}", 16, "#4A5C8F", "bold")
        c.icon("arrow-right", CARD_X + CARD_W - 46, y + 44, 22, st.accent)
    return c.save(out)


# ================================================================== write everything
if (REP / "definition").is_dir():
    shutil.rmtree(REP / "definition")
write(HERE / f"{NAME}.pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                              "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
L.write_model(SEM, NAME, TABLES, REL, OUTPUT)
write(REP / ".platform", {"$schema": L.PLATFORM, "metadata": {"type": "Report", "displayName": NAME},
                          "config": {"version": "2.0", "logicalId": guid("report/" + NAME)}})
write(REP / "definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
DEF, RES = REP / "definition", REP / "StaticResources" / "RegisteredResources"
RES.mkdir(parents=True, exist_ok=True)
write(DEF / "version.json", {"$schema": f"{L.S}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
backgrounds = {}
if not NO_BACKGROUNDS:
    draw_home(RES / "bg_pg00Home.png")
    backgrounds["pg00Home"] = "bg_pg00Home.png"
    for pid, _, _, rects, icons in PAGES:
        draw_page(pid, rects, icons, RES / f"bg_{pid}.png")
        backgrounds[pid] = f"bg_{pid}.png"
else:
    for f in RES.glob("bg_*.png"):
        backgrounds[f.stem[3:]] = f.name
base_src = Path("C:/Users/DELL/GitHub/sales-performance-dashboard/powerbi/sales-performance.Report/StaticResources/SharedResources/BaseThemes") / f"{BASE_THEME}.json"
base_copy = REP / f"StaticResources/SharedResources/BaseThemes/{BASE_THEME}.json"
base_copy.parent.mkdir(parents=True, exist_ok=True)
if not base_copy.exists():  # first build on a machine: take the base theme from another Power BI report
    shutil.copy(base_src, base_copy)
shutil.copy(HERE / "theme.json", RES / CUSTOM_THEME)
items = [{"name": CUSTOM_THEME, "path": CUSTOM_THEME, "type": "CustomTheme"}] + [
    {"name": n, "path": n, "type": "Image"} for n in sorted(backgrounds.values())]
write(DEF / "report.json", {
    "$schema": f"{L.S}/report/1.3.0/schema.json",
    "themeCollection": {"baseTheme": {"name": BASE_THEME, "reportVersionAtImport": "5.68", "type": "SharedResources"},
                        "customTheme": {"name": CUSTOM_THEME, "reportVersionAtImport": "5.68", "type": "RegisteredResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
                          "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
                         {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True,
                 "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True}})
cover = [nav_button(st, f"card{i}{label.split()[0]}"[:50], target, CARD_X, CARD_Y[i], CARD_W, CARD_H, 100 + i, f"Open {TILES[target][0]}")
         for i, (label, target, _) in enumerate(NAV[1:])]
ALL = [("pg00Home", "Home", cover)] + [(pid, name, v) for pid, name, v, _, _ in PAGES]
write(DEF / "pages/pages.json", {"$schema": f"{L.S}/pagesMetadata/1.0.0/schema.json", "pageOrder": [p[0] for p in ALL], "activePageName": "pg00Home"})
count = 0
for pid, name, visuals in ALL:
    page = {"$schema": f"{L.S}/page/2.0.0/schema.json", "name": pid, "displayName": name, "displayOption": "FitToPage", "width": 1280, "height": 720}
    if pid in backgrounds:
        page["objects"] = L.page_background(backgrounds[pid], st.dark if pid == "pg00Home" else "#E9EDF1")
    write(DEF / f"pages/{pid}/page.json", page)
    for v in visuals:
        write(DEF / f"pages/{pid}/visuals/{v['name']}/visual.json", v)
        count += 1
write(HERE / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")

# ================================================================== build-pack documents, from the same specs
pq = ["# 1. Power Query", "", "Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/`; Power Query only connects, types",
      "and renames. All logic (debit and credit, posting numbers, income statement lines) is done in `analysis/prepare.py`. The parameter `OutputFolder`",
      "holds the full path of the `output\\` folder, with a closing backslash.", ""]
for t in TABLES:
    if t["kind"] == "m" and t["name"] != "_Measures":
        pq += [f"## {t['name']}", "", "```m", t["m"], "```", ""]
write(HERE / "01-power-query.md", "\n".join(pq))
ROWS = checks["tables"]
mb, hl, ch = checks["monthly_balance"], checks["header_line_probe"], checks["account_chain"]
N_SL_MEASURES = sum("'Statement Line'" in m["expr"] for m in MEASURES)
N_SL_VISUALS = sum('"Statement Line"' in json.dumps(v) for _, _, vis in ALL for v in vis)
DIAGRAM = HERE.parent / "docs" / "star-schema.drawio.svg"
write_diagram(TABLES, REL, ROWS, DIAGRAM)
write_layout(TABLES, SEM / "diagramLayout.json")
n_data = len(TABLES) - 1
md = ["# 2. Model", "",
      "Written by `build_pbip.py` from the table specs; edit the specs, not this file.", "",
      "**Process and grain (M1).** Two business processes, two fact tables:", "",
      "- `General Ledger`: one row per ledger line (one date, one country, one account, one transaction type), with the amount as stored plus the debit and credit derived from it.",
      "- `Monthly Balance`: one row per account, country and month-end, for every account and country that ever posts, in every month of the ledger. A periodic snapshot of the balance, built from the ledger lines.", "",
      f"![Semantic model: two fact tables in the middle, {n_data - 2} dimension tables around them, {len(REL)} relationships](../docs/star-schema.drawio.svg)", "",
      "The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement: facts in the middle, "
      "dimensions around them.", "",
      "## Tables and grain", "", "| Table | Kind | Grain | Rows | Why it is in the model (M10) |", "|---|---|---|---|---|"]
for t in TABLES:
    rows_ = f"{ROWS[t['name']]:,}" if t["name"] in ROWS else ""
    md.append(f"| `{t['name']}` | {t['role']} | {t['grain']} | {rows_} | {t['why']} |")
md += ["", f"{n_data} data tables and `_Measures` ({len(MEASURES)} measures, display folders: Trial balance, Balances, Income statement, Prior year, KPI badges). "
       f"Before the redesign the model had 7 tables, 4 relationships and one fact table.",
       "", "## Relationships (M9)", "",
       "All one to many, single direction, from the one side (dimension) to the many side (fact). No bridge, no bidirectional filter, no inactive relationship, "
       "no ambiguous path: the two facts are never related to each other, they share `Date`, `Account` and `Country`.", "",
       "| From (many) | To (one) | Cardinality | Direction | Active |", "|---|---|---|---|---|"]
md += [f"| `{a}`[{b}] | `{c_}`[{d}] | many to one | single, one to many | yes |" for a, b, c_, d in REL]
md += ["", "`Statement Line` has no relationship on purpose (see below).", "",
       "## Hierarchies (M4)", "",
       f"The chart of accounts has five levels: Class ({ch['classes']}) > Sub Class ({ch['sub_class']}) > Sub Class 2 ({ch['sub_class_2']}) > "
       f"Account Group ({ch['account_groups']}) > Account ({ch['accounts']}). All five are columns of `Account`, so every level is one relationship from a fact (star schema). "
       "`prepare.py` stops if a name at one level sits under two different parents.", "",
       f"- `Report` (Balance Sheet, Profit and Loss, Adjusting; {ch['reports']} values) is also a column of `Account`: `prepare.py` asserts that every class belongs to exactly one report.",
       f"- Region ({ch['regions']}) > Country ({ch['countries']}) are two columns of `Country`. The source calls the country a territory and gives it a region.", "",
       "## Monthly balance (M2)", "",
       f"`Monthly Balance` has {mb['rows']:,} rows: {mb['account_country_pairs']} account and country pairs that ever post, times {mb['months']} month-ends "
       f"({mb['first_month_end']} to {mb['last_month_end']}). It is dense on purpose: a month without a line still has a row, with the balance carried forward "
       f"({mb['zero_balance_rows']} rows have a balance of zero), so a measure that reads the last month in view never loses an account.", "",
       "The balance is semi-additive. The measure `Closing Balance` reads the last month-end in the current filter and adds across accounts and countries; "
       "it never adds across months. Year 2020 shows the balance at 31 December 2020, one month shows the balance at that month's end. "
       "`Closing Debit Balance` and `Closing Credit Balance` split it account by account, as the trial balance table needs.", "",
       "Checks (all in `analysis/prepare.py`, which stops when one fails):",
       f"- every one of the {mb['closing_balances_rebuilt_from_ledger_lines']:,} closing balances was rebuilt from the raw ledger lines in date order, using the stored amount and the class rule "
       f"(not from the `General Ledger` table): {mb['closing_balances_that_differ']} differ;",
       f"- closing balances net to zero in every country and month ({mb['country_months_not_netting_to_zero']} country-months do not);",
       "- `analysis/baseline.py` reads the year-end balance of every account from this table and compares it with the figure the ledger lines gave before the redesign: identical.", "",
       "`Transaction Type` is not in the grain, so the balance cannot be split by type: a transaction-type visual filters the ledger measures but not `Closing Balance`.", "",
       "## Header and line: what I checked (M3)", "",
       f"The source has `EntryNo` and, derived from it, a posting number. A header table needs a key that groups lines into documents; neither does:", "",
       f"- **Entry number.** {hl['entry_numbers_as_stored']:,} distinct values as stored (1.1, 1.2, 2.1 ...: journal.line), {hl['entry_numbers_whole_part']:,} distinct whole parts, "
       f"used again on other dates and in other countries. Grouped by date, country and whole part there are {hl['date_country_entry_groups']:,} groups; only "
       f"{hl['date_country_entry_groups_balanced']:,} balance, {hl['date_country_entry_groups_one_line']} hold a single line and {hl['date_country_entry_groups_mixed_types']} mix transaction types. "
       "It is not a document number.",
       f"- **Posting number.** One date, one country and one transaction type, numbered by `prepare.py`: {hl['postings']:,} postings, all {hl['postings_balanced']:,} balance, "
       f"{hl['lines_per_posting_min']} to {hl['lines_per_posting_max']} lines each. The grouping is useful as a check, but it is derived, not given by the source. "
       "A header built from it would hold exactly the three keys the line already has (date, country, type) and add a hop to every join; with single-direction filters a "
       "filter on an account would also not reach the posting count.",
       "- **Decision: no header table.** `Posting No` and `Entry No` stay on `General Ledger` as degenerate dimensions (the drill-down table shows them). A table the data cannot support was not built.", "",
       "## Disconnected axis (M10)", "",
       "`Statement Line` has twelve rows: Sales, Sales Returns, Net Sales, Cost of Sales, Gross Profit, Operating Expenses, Depreciation & Amortization, Operating Profit, "
       "Non-operating Items, Interest Expense, Taxation, Net Profit. Four of them (Net Sales, Gross Profit, Operating Profit, Net Profit) are subtotals of several accounts, so they "
       "cannot be reached through a relationship to `Account`. The income statement table uses `Statement Line`[Line] as rows and the measure `Line Amount` picks the amount with "
       f"SELECTEDVALUE; the leaf lines filter `Account`[Income Statement Line]. It is used by {N_SL_VISUALS} visual and {N_SL_MEASURES} measures, so it is kept as a documented disconnected axis.", "",
       "## Keys (M8)", "",
       "Every dimension key is a surrogate integer numbered in chart order, so the key also sorts its column (the level keys inside `Account` and `Country` are kept for that); the source account number is kept as `Account Code`. "
       "Transaction type keys are numbered alphabetically; country keys are the source territory keys, already 1 to 7. No ledger line or snapshot row has a missing key "
       "(`prepare.py` stops if one does), so no Unknown member (key -1) was added: it would only put an empty entry in every slicer. No attribute text is empty except "
       "`Account`[Income Statement Line] for balance sheet and adjusting accounts, which is hidden.", "",
       "## Debit and credit", "",
       "The source stores one signed amount: assets and liabilities going up are plus, income is plus, expenses are minus. `prepare.py` turns that into debit "
       "and credit with one rule: for assets a plus amount is a debit; for every other class a minus amount is a debit. The rule is tested, not assumed: "
       "debits equal credits in total, in every month, in every country and in every posting (one date, one country, one transaction type).", "",
       "## Closing entry", "",
       "Each month and country the ledger moves the profit to retained earnings through an adjusting account. The income statement uses only the "
       "profit-and-loss accounts, so that account is not in it; the measure `Profit Transferred` reads it (through `Account`[Report]) and the page checks it equals net profit.", "",
       "## Trade-off", "",
       "Every attribute is one hop from a fact: the upper account levels repeat on the account rows, and the region on the country rows. Nothing was timed, so no speed claim is made: `analysis/baseline.py` proves the numbers are unchanged, not that the model is faster or slower. "
       f"The balance columns of the trial balance now read the snapshot ({mb['rows']:,} rows) instead of a running total over the whole ledger.", "",
       "## Tables", ""]
for t in TABLES:
    md += [f"### {t['name']}", "", t["desc"], "", "| Column | Type | Hidden | Description |", "|---|---|---|---|"]
    md += [f"| {c_['name']} | {c_['dtype']} | {'yes' if c_.get('hidden') else ''} | {c_.get('desc', '')} |" for c_ in t["columns"]]
    md += [""]
write(HERE / "02-model.md", "\n".join(md))
n_cols = sum(len(t["columns"]) for t in TABLES)
write(HERE / "numbers.json", {
    "source": "Written by build_pbip.py from output/checks.json (analysis/prepare.py) and the model specs. Row counts are of the clean tables Power BI reads.",
    "row_counts": ROWS,
    "model": {"tables": len(TABLES), "data_tables": n_data, "relationships": len(REL), "measures": len(MEASURES), "columns": n_cols,
              "columns_described": sum(1 for t in TABLES for c in t["columns"] if c.get("desc")), "tables_described": sum(1 for t in TABLES if t.get("desc")),
              "measures_described": sum(1 for m in MEASURES if m.get("desc")), "fact_tables": 2, "before_redesign": {"tables": 7, "relationships": 4, "measures": 71, "columns": 37, "columns_described": 2}},
    "headline": {"gl_lines": checks["gl_lines"], "postings": checks["postings"], "debits_total": checks["debits_total"], "credits_total": checks["credits_total"],
                 "net_profit_2020": checks["by_year"]["2020"]["income_statement"]["Net Profit"], "monthly_balance": mb}})
pg = ["# 4. Pages", "", "Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.", ""]
for pid, name, visuals in ALL:
    pg += [f"## {name} (`{pid}`)", "", "| Visual | Type | Fields |", "|---|---|---|"]
    for v in visuals:
        vv = v["visual"]
        fields = []
        for role in vv.get("query", {}).get("queryState", {}).values():
            fields += [p["nativeQueryRef"] for p in role["projections"]]
        pg.append(f"| {v['name']} | {vv['visualType']} | {', '.join(fields)} |")
    pg.append("")
write(HERE / "04-pages.md", "\n".join(pg))
print(f"written {NAME}.pbip: {len(ALL)} pages, {count} visuals, {len(MEASURES)} measures, {len(TABLES)} tables, {len(REL)} relationships, "
      f"{len(backgrounds)} of {len(ALL)} backgrounds")
