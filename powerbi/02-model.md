# 2. Model

Written by `build_pbip.py` from the table specs; edit the specs, not this file.

**Process and grain (M1).** Two business processes, two fact tables:

- `General Ledger`: one row per ledger line (one date, one country, one account, one transaction type), with the amount as stored plus the debit and credit derived from it.
- `Monthly Balance`: one row per account, country and month-end, for every account and country that ever posts, in every month of the ledger. A periodic snapshot of the balance, built from the ledger lines.

![Semantic model: two fact tables in the middle, 5 dimension tables around them, 7 relationships](../docs/star-schema.drawio.svg)

The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement: facts in the middle, dimensions around them.

## Tables and grain

| Table | Kind | Grain | Rows | Why it is in the model (M10) |
|---|---|---|---|---|
| `General Ledger` | Fact | One row per ledger line: one date, one country, one account and one transaction type, with the amount as stored plus the debit and credit derived from it. | 27,909 | Fact of the ledger-entry process; every page reads it. |
| `Monthly Balance` | Fact (periodic snapshot) | One row per account, country and month-end, for every account and country that ever posts, in every month of the ledger; the balance is carried forward. | 9,576 | Second fact (M2): the trial balance columns and the balance line on the drill-down page read it. |
| `Date` | Dimension | One row per calendar day from the first to the last day of the ledger. | 1,096 | Shared by both facts; Year slicer on every page, Month and Year Month on the charts. |
| `Account` | Dimension | One row per account of the chart of accounts (54), whether or not it has lines. | 54 | Both facts join to it; the drill-down and class slicers, the trial balance rows, the top-8 treemap and the measure Profit Transferred use it. |
| `Country` | Dimension | One row per country (7), the entity that books the lines. | 7 | Both facts join to it; Country slicer and the country bar charts. |
| `Transaction Type` | Dimension | One row per transaction type (31). | 31 | Top-8 transaction types chart on the trial balance page. |
| `Statement Line` | Disconnected axis | One row per line of the income statement (12). | 12 | Rows of the income statement table; read by the measures Line Amount, Line Amount PY and Line vs PY %. |
| `_Measures` | Measures | No rows: holds the measures only. |  |  |

7 data tables and `_Measures` (72 measures, display folders: Trial balance, Balances, Income statement, Prior year, KPI badges). Before the redesign the model had 7 tables, 4 relationships and one fact table.

## Relationships (M9)

All one to many, single direction, from the one side (dimension) to the many side (fact). No bridge, no bidirectional filter, no inactive relationship, no ambiguous path: the two facts are never related to each other, they share `Date`, `Account` and `Country`.

| From (many) | To (one) | Cardinality | Direction | Active |
|---|---|---|---|---|
| `General Ledger`[Date] | `Date`[Date] | many to one | single, one to many | yes |
| `General Ledger`[Account Key] | `Account`[Account Key] | many to one | single, one to many | yes |
| `General Ledger`[Country Key] | `Country`[Country Key] | many to one | single, one to many | yes |
| `General Ledger`[Type Key] | `Transaction Type`[Type Key] | many to one | single, one to many | yes |
| `Monthly Balance`[Month End] | `Date`[Date] | many to one | single, one to many | yes |
| `Monthly Balance`[Account Key] | `Account`[Account Key] | many to one | single, one to many | yes |
| `Monthly Balance`[Country Key] | `Country`[Country Key] | many to one | single, one to many | yes |

`Statement Line` has no relationship on purpose (see below).

## Hierarchies (M4)

The chart of accounts has five levels: Class (7) > Sub Class (14) > Sub Class 2 (21) > Account Group (44) > Account (54). All five are columns of `Account`, so every level is one relationship from a fact (star schema). `prepare.py` stops if a name at one level sits under two different parents.

- `Report` (Balance Sheet, Profit and Loss, Adjusting; 3 values) is also a column of `Account`: `prepare.py` asserts that every class belongs to exactly one report.
- Region (3) > Country (7) are two columns of `Country`. The source calls the country a territory and gives it a region.

## Monthly balance (M2)

`Monthly Balance` has 9,576 rows: 266 account and country pairs that ever post, times 36 month-ends (2018-01-31 to 2020-12-31). It is dense on purpose: a month without a line still has a row, with the balance carried forward (371 rows have a balance of zero), so a measure that reads the last month in view never loses an account.

The balance is semi-additive. The measure `Closing Balance` reads the last month-end in the current filter and adds across accounts and countries; it never adds across months. Year 2020 shows the balance at 31 December 2020, one month shows the balance at that month's end. `Closing Debit Balance` and `Closing Credit Balance` split it account by account, as the trial balance table needs.

Checks (all in `analysis/prepare.py`, which stops when one fails):
- every one of the 9,576 closing balances was rebuilt from the raw ledger lines in date order, using the stored amount and the class rule (not from the `General Ledger` table): 0 differ;
- closing balances net to zero in every country and month (0 country-months do not);
- `analysis/baseline.py` reads the year-end balance of every account from this table and compares it with the figure the ledger lines gave before the redesign: identical.

`Transaction Type` is not in the grain, so the balance cannot be split by type: a transaction-type visual filters the ledger measures but not `Closing Balance`.

## Header and line: what I checked (M3)

The source has `EntryNo` and, derived from it, a posting number. A header table needs a key that groups lines into documents; neither does:

- **Entry number.** 3,992 distinct values as stored (1.1, 1.2, 2.1 ...: journal.line), 1,992 distinct whole parts, used again on other dates and in other countries. Grouped by date, country and whole part there are 14,200 groups; only 13,261 balance, 516 hold a single line and 405 mix transaction types. It is not a document number.
- **Posting number.** One date, one country and one transaction type, numbered by `prepare.py`: 12,586 postings, all 12,586 balance, 2 to 6 lines each. The grouping is useful as a check, but it is derived, not given by the source. A header built from it would hold exactly the three keys the line already has (date, country, type) and add a hop to every join; with single-direction filters a filter on an account would also not reach the posting count.
- **Decision: no header table.** `Posting No` and `Entry No` stay on `General Ledger` as degenerate dimensions (the drill-down table shows them). A table the data cannot support was not built.

## Disconnected axis (M10)

`Statement Line` has twelve rows: Sales, Sales Returns, Net Sales, Cost of Sales, Gross Profit, Operating Expenses, Depreciation & Amortization, Operating Profit, Non-operating Items, Interest Expense, Taxation, Net Profit. Four of them (Net Sales, Gross Profit, Operating Profit, Net Profit) are subtotals of several accounts, so they cannot be reached through a relationship to `Account`. The income statement table uses `Statement Line`[Line] as rows and the measure `Line Amount` picks the amount with SELECTEDVALUE; the leaf lines filter `Account`[Income Statement Line]. It is used by 1 visual and 1 measures, so it is kept as a documented disconnected axis.

## Keys (M8)

Every dimension key is a surrogate integer numbered in chart order, so the key also sorts its column (the level keys inside `Account` and `Country` are kept for that); the source account number is kept as `Account Code`. Transaction type keys are numbered alphabetically; country keys are the source territory keys, already 1 to 7. No ledger line or snapshot row has a missing key (`prepare.py` stops if one does), so no Unknown member (key -1) was added: it would only put an empty entry in every slicer. No attribute text is empty except `Account`[Income Statement Line] for balance sheet and adjusting accounts, which is hidden.

## Debit and credit

The source stores one signed amount: assets and liabilities going up are plus, income is plus, expenses are minus. `prepare.py` turns that into debit and credit with one rule: for assets a plus amount is a debit; for every other class a minus amount is a debit. The rule is tested, not assumed: debits equal credits in total, in every month, in every country and in every posting (one date, one country, one transaction type).

## Closing entry

Each month and country the ledger moves the profit to retained earnings through an adjusting account. The income statement uses only the profit-and-loss accounts, so that account is not in it; the measure `Profit Transferred` reads it (through `Account`[Report]) and the page checks it equals net profit.

## Trade-off

Every attribute is one hop from a fact: the upper account levels repeat on the account rows, and the region on the country rows. Nothing was timed, so no speed claim is made: `analysis/baseline.py` proves the numbers are unchanged, not that the model is faster or slower. The balance columns of the trial balance now read the snapshot (9,576 rows) instead of a running total over the whole ledger.

## Tables

### General Ledger

The ledger lines: one signed amount per line, with the debit and credit derived from it. Hidden columns except the two numbers that identify a posting; use the measures.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Line Key | int64 | yes | Surrogate key of the ledger line, numbered in source order. |
| Date | dateTime | yes | Posting date of the line. Hidden join column to the Date table. |
| Country Key | int64 | yes | Key of the Country this row belongs to. Hidden: use the Country columns instead. |
| Account Key | int64 | yes | Key of the Account this row belongs to. Hidden: use the Account columns instead. |
| Type Key | int64 | yes | Key of the Transaction Type this row belongs to. Hidden: use the Transaction Type columns instead. |
| Entry No | int64 |  | The entry number stored in the source, whole part only. It is not unique: the same number is used again on other dates and in other countries. |
| Posting No | int64 |  | One date, one country and one transaction type, numbered by the preparation script. Every posting balances. A degenerate dimension: it is kept on the line. |
| Amount | int64 | yes | Amount as stored in the source: assets and liabilities going up are plus, income is plus, expenses are minus. |
| Debit | int64 | yes | Debit side of the line, derived from the stored amount and the account class. Use the measure Debits. |
| Credit | int64 | yes | Credit side of the line, derived from the stored amount and the account class. Use the measure Credits. |

### Monthly Balance

Month-end balance of every account in every country. A periodic snapshot built from the ledger lines; the balance is semi-additive (add it across accounts, never across months).

| Column | Type | Hidden | Description |
|---|---|---|---|
| Month End | dateTime | yes | Last day of the month the balance is for. Hidden join column to the Date table. |
| Account Key | int64 | yes | Key of the Account this row belongs to. Hidden: use the Account columns instead. |
| Country Key | int64 | yes | Key of the Country this row belongs to. Hidden: use the Country columns instead. |
| Closing Balance | int64 | yes | Balance at the end of the month, debit-positive, since the first posting (the ledger has no opening balances). Not additive over months: use the measure Closing Balance. |

### Date

Calendar: one row per day. Marked as the date table. The ledger lines join on the posting date, the monthly balance on the last day of the month.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Date | dateTime |  | Calendar day. |
| Year | int64 |  | Calendar year. |
| Quarter | string |  | Quarter of the year, for example Qtr 2. |
| Month Number | int64 | yes | Month of the year, 1 to 12. Sorts the Month column. |
| Month | string |  | Month name, three letters. |
| Year Month Number | int64 | yes | Year times 100 plus month. Sorts the Year Month column. |
| Year Month | string |  | Year and month as yyyy-MM. |

### Account

The chart of accounts in one table: each account with its account group, sub classes, class and report.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Account Key | int64 | yes | Surrogate key of the account, numbered in chart-of-accounts order. Sorts the Account column. |
| Account Code | int64 |  | Account number in the source chart of accounts, for example 210. |
| Account | string |  | Account name, for example Cash at Bank, in chart order. |
| Account Group Key | int64 | yes | Position of the account group in the source order. Sorts the Account Group column. |
| Account Group | string |  | Group of accounts, for example Receivables or Staff Costs. Where the chart has no group for an account, the group repeats the account name. |
| Sub Class 2 Key | int64 | yes | Position of the sub class 2 in the source order. Sorts the Sub Class 2 column. |
| Sub Class 2 | string |  | Second-level sub class, for example Current Assets or Marketing. |
| Sub Class Key | int64 | yes | Position of the sub class in the source order. Sorts the Sub Class column. |
| Sub Class | string |  | Sub class, for example Assets, Liabilities, Sales or Operating Expenses. |
| Class Key | int64 | yes | Position of the class in the source order. Sorts the Class column. |
| Class | string |  | Account class, for example Assets, Trading account or Operating account. |
| Report | string |  | Statement the account belongs to: Balance Sheet, Profit and Loss or Adjusting (the monthly closing entry). |
| Report Order | int64 | yes | Position of the report: balance sheet, profit and loss, adjusting. Sorts the Report column. |
| Income Statement Line | string | yes | Income statement line the account belongs to (Sales, Cost of Sales and so on). Empty for balance sheet and adjusting accounts. The income statement measures filter on it. |

### Country

The countries (the source calls them territories), each with its region.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Country Key | int64 | yes | Surrogate key of the country (the source territory key, already 1 to 7). |
| Country | string |  | Country of the entity that books the line. The ledger has no departments: the entity is the country. |
| Region Key | int64 | yes | Position of the region in the source order. Sorts the Region column. |
| Region | string |  | North America, Europe or Oceania. |

### Transaction Type

The kind of posting. Only the ledger lines carry it: the monthly balance is not split by type.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Type Key | int64 | yes | Surrogate key of the transaction type, numbered alphabetically. |
| Transaction Type | string |  | What the posting was for, for example Cash Sales or Credit Expenses. |

### Statement Line

Disconnected on purpose: it only supplies the twelve rows of the income statement table. Four of them are subtotals of several accounts, so a relationship cannot filter them; the measure Line Amount picks the amount for each row.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Line Order | int64 | yes | Position of the line in the income statement. Sorts the Line column. |
| Line | string |  | Row of the income statement, from Sales to Net Profit. The measure Line Amount reads the row and returns its amount. |
| Line Kind | string | yes | Line, subtotal or total. |

### _Measures

All measures of the model, in display folders. No data.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Column1 | string | yes | Placeholder column that lets the table exist. Hidden. |
