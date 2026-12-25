# 0. Brief

**Audience.** A finance manager or an accountant reviewing a ledger before the month is closed.

**Business questions**
1. Do debits equal credits, in total and account by account?
2. Does net profit equal the profit the books moved to retained earnings?
3. How did each income statement line move month by month, against last year?
4. Which postings sit behind an account's balance?

**Data.** A public general ledger workbook: lines with one signed amount, account, country, date and transaction type, plus a chart of accounts. Profiled by `analysis/prepare.py`; counts are in `06-checks.md`. The data is © its original authors: no copy and no row-level output is committed.

**KPIs** (formula, comparison)

| KPI | Formula | Comparison |
|---|---|---|
| Debits | sum of the debit column | credits, with a balanced badge |
| Net profit | profit-and-loss accounts, stored sign | profit moved to retained earnings |
| Postings, accounts used | distinct postings, distinct accounts | lines per posting, share of the chart |
| Net sales, gross profit, operating profit, net profit | income statement lines | prior year |
| Net movement | debits minus credits | balance to date |

No targets: there is none in the data.

**Limits stated on the report and in the README.** No department in the data (the entity is the country); no opening balances; the entry number is not a key.
