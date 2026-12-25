"""Every measure of the model, as data. build_pbip.py writes them to TMDL and to powerbi/03-measures.dax."""
GOOD, BAD, MUTED = "#2E9E6B", "#C2410C", "#5B6B7A"
GOOD_BG, BAD_BG, NEUTRAL_BG = "#E6F4EC", "#FBEAE2", "#EEF1F4"
M = []


def add(folder, name, expr, fmt, desc):
    M.append({"folder": folder, "name": name, "expr": expr, "fmt": fmt, "desc": desc})


def badge(base, label_expr, good_expr, desc, neutral=False):
    """Three measures behind a KPI badge: its text, its colour and its background."""
    F = "KPI badges"
    add(F, f"{base} Label", label_expr, None, f"Badge text: {desc}")
    if neutral:
        add(F, f"{base} Colour", f'"{MUTED}"', None, "Badge text colour (neutral).")
        add(F, f"{base} Background", f'"{NEUTRAL_BG}"', None, "Badge background (neutral).")
    else:
        add(F, f"{base} Colour", f'IF ( {good_expr}, "{GOOD}", "{BAD}" )', None, "Green when the check holds, red when not.")
        add(F, f"{base} Background", f'IF ( {good_expr}, "{GOOD_BG}", "{BAD_BG}" )', None, "Light background to match the colour.")


# ------------------------------------------------------------------ trial balance
F = "Trial balance"
add(F, "Debits", "SUM ( 'General Ledger'[Debit] )", "#,0", "Total debits. Debit and credit are derived from the stored signed amount and the account class.")
add(F, "Credits", "SUM ( 'General Ledger'[Credit] )", "#,0", "Total credits.")
add(F, "Trial Balance Difference", "[Debits] - [Credits]", "#,0;-#,0;0", "Debits minus credits. Zero when the ledger balances.")
add(F, "Net Movement", "[Debits] - [Credits]", "#,0;-#,0;0", "Debits minus credits for the accounts and period in view: positive is a net debit.")
add(F, "Debit Balance", "SUMX ( VALUES ( Account[Account Key] ), MAX ( [Net Movement], 0 ) )", "#,0", "Net debit movement, account by account, in the period in view.")
add(F, "Credit Balance", "SUMX ( VALUES ( Account[Account Key] ), MAX ( -[Net Movement], 0 ) )", "#,0", "Net credit movement, account by account, in the period in view.")
add(F, "Postings", "DISTINCTCOUNT ( 'General Ledger'[Posting No] )", "#,0", "Postings: one date, one country and one transaction type.")
add(F, "Lines", "COUNTROWS ( 'General Ledger' )", "#,0", "Ledger lines.")
add(F, "Accounts Used", "DISTINCTCOUNT ( 'General Ledger'[Account Key] )", "#,0", "Accounts with at least one line.")
add(F, "Accounts in Chart", "COUNTROWS ( ALL ( Account ) )", "#,0", "Accounts in the chart of accounts.")
add(F, "Amount as Stored", "SUM ( 'General Ledger'[Amount] )", "#,0;-#,0;0", "The stored amount: assets and liabilities up are plus, income plus, expenses minus.")
add(F, "Profit Transferred", "CALCULATE ( -[Amount as Stored], Account[Report] = \"Adjusting\" )", "#,0;-#,0;0",
    "Profit moved to retained earnings by the monthly closing entry (the entry on the adjusting account).")

# ------------------------------------------------------------------ balances (monthly balance fact, semi-additive)
F = "Balances"
add(F, "Closing Balance", """VAR LastMonth = MAX ( 'Monthly Balance'[Month End] )
RETURN
    CALCULATE ( SUM ( 'Monthly Balance'[Closing Balance] ), 'Monthly Balance'[Month End] = LastMonth )""", "#,0;-#,0;0",
    "Balance at the end of the last month in view, since the first posting: positive is a debit balance. Adds across accounts and countries, never across months.")
add(F, "Closing Debit Balance", "SUMX ( VALUES ( Account[Account Key] ), MAX ( [Closing Balance], 0 ) )", "#,0", "Debit balances at the end of the period in view, account by account.")
add(F, "Closing Credit Balance", "SUMX ( VALUES ( Account[Account Key] ), MAX ( -[Closing Balance], 0 ) )", "#,0", "Credit balances at the end of the period in view, account by account.")

# ------------------------------------------------------------------ income statement
F = "Income statement"
for line in ["Sales", "Sales Returns", "Cost of Sales", "Operating Expenses", "Depreciation & Amortization", "Non-operating Items", "Interest Expense", "Taxation"]:
    add(F, line, f'CALCULATE ( [Amount as Stored], Account[Income Statement Line] = "{line}" )', "#,0;-#,0;0",
        f"{line}, stored sign: income is plus, costs are minus, so every subtotal adds up.")
add(F, "Net Sales", "[Sales] + [Sales Returns]", "#,0;-#,0;0", "Sales plus sales returns (returns are negative).")
add(F, "Gross Profit", "[Net Sales] + [Cost of Sales]", "#,0;-#,0;0", "Net sales plus cost of sales.")
add(F, "Operating Profit", "[Gross Profit] + [Operating Expenses] + [Depreciation & Amortization]", "#,0;-#,0;0",
    "Gross profit less operating expenses and depreciation and amortization.")
add(F, "Net Profit", "[Operating Profit] + [Non-operating Items] + [Interest Expense] + [Taxation]", "#,0;-#,0;0",
    "Operating profit plus non-operating items, interest and taxation.")
add(F, "Gross Margin %", "DIVIDE ( [Gross Profit], [Net Sales] )", "0.0%", "Gross profit as a share of net sales.")
add(F, "Operating Margin %", "DIVIDE ( [Operating Profit], [Net Sales] )", "0.0%", "Operating profit as a share of net sales.")
add(F, "Net Margin %", "DIVIDE ( [Net Profit], [Net Sales] )", "0.0%", "Net profit as a share of net sales.")
add(F, "Line Amount", """SWITCH (
    SELECTEDVALUE ( 'Statement Line'[Line] ),
    "Sales", [Sales],
    "Sales Returns", [Sales Returns],
    "Net Sales", [Net Sales],
    "Cost of Sales", [Cost of Sales],
    "Gross Profit", [Gross Profit],
    "Operating Expenses", [Operating Expenses],
    "Depreciation & Amortization", [Depreciation & Amortization],
    "Operating Profit", [Operating Profit],
    "Non-operating Items", [Non-operating Items],
    "Interest Expense", [Interest Expense],
    "Taxation", [Taxation],
    "Net Profit", [Net Profit]
)""", "#,0;-#,0;0", "The amount for the income statement line on the current row.")

# ------------------------------------------------------------------ prior year
F = "Prior year"
PY = "SAMEPERIODLASTYEAR ( 'Date'[Date] )"
for n in ["Net Sales", "Gross Profit", "Operating Profit", "Net Profit"]:
    add(F, f"{n} PY", f"CALCULATE ( [{n}], {PY} )", "#,0;-#,0;0", f"{n} for the same period one year earlier.")
add(F, "Line Amount PY", f"CALCULATE ( [Line Amount], {PY} )", "#,0;-#,0;0", "Income statement line, same period one year earlier.")
add(F, "Line vs PY %", "DIVIDE ( [Line Amount] - [Line Amount PY], ABS ( [Line Amount PY] ) )", "+0.0%;-0.0%;0.0%",
    "Change against last year as a share of last year. Positive is better because costs are negative.")

# ------------------------------------------------------------------ badges
for n in ["Net Sales", "Gross Profit", "Operating Profit", "Net Profit"]:
    base = f"{n} vs prior year"
    add("KPI badges", base, f"DIVIDE ( [{n}] - [{n} PY], ABS ( [{n} PY] ) )", "+0.0%;-0.0%;0.0%", f"Change of {n} against the same period one year earlier.")
    badge(base, f'VAR Change = [{base}]\nRETURN\n    IF ( ISBLANK ( Change ), "No data", IF ( Change >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( Change ), "0.0%" ) )',
          f"[{base}] >= 0", f"arrow and change of {n} against last year.")
    M[-3]["fmt"] = None
badge("Debits balance check",
      'IF ( ROUND ( [Trial Balance Difference], 2 ) = 0, "✓ Balanced", "Out by " & FORMAT ( ABS ( [Trial Balance Difference] ), "#,0" ) )',
      "ROUND ( [Trial Balance Difference], 2 ) = 0", "balanced, or the size of the difference.")
badge("Net profit closing check",
      'IF ( ROUND ( [Net Profit] - [Profit Transferred], 2 ) = 0, "✓ Matches closing entry", "Differs by " & FORMAT ( ABS ( [Net Profit] - [Profit Transferred] ), "#,0" ) )',
      "ROUND ( [Net Profit] - [Profit Transferred], 2 ) = 0", "profit equals the profit moved to retained earnings.")
badge("Postings lines", 'FORMAT ( DIVIDE ( [Lines], [Postings] ), "0.0" ) & " lines each"', "TRUE ()", "lines per posting.", neutral=True)
badge("Accounts used share", 'FORMAT ( DIVIDE ( [Accounts Used], [Accounts in Chart] ), "0%" ) & " of chart"', "TRUE ()", "share of the chart in use.", neutral=True)
badge("Net movement side", 'IF ( [Net Movement] >= 0, "Net debit", "Net credit" )', "TRUE ()", "which side the movement is on.", neutral=True)
badge("Debits side", 'IF ( [Net Movement] >= 0, "Net debit ", "Net credit " ) & FORMAT ( ABS ( [Net Movement] ), "#,0" )', "TRUE ()", "net side and size.", neutral=True)

# ------------------------------------------------------------------ Analytics (values of the Analytics pane lines)
add("Analytics", "Median Monthly Debits", "MEDIANX ( VALUES ( 'Date'[Month] ), [Debits] )", "#,0",
    "Median of the monthly debits in the current filter: the dashed line on the debits and credits chart.")
