# General ledger to trial balance

A Power BI pack that starts from raw ledger lines and ends where an accountant starts: a trial balance that proves debits equal credits, a monthly income statement, and a drill-down from any account to the postings behind it.

![Trial balance: debits equal credits by account class and by month, and the accounts and transaction types behind them](docs/screenshots/1-Trial-balance.png)

## The problem

A ledger export is a long list of lines with one signed amount, an account number, a date and a country. Before anyone can trust a report built on it, three questions need answers. Do debits equal credits? Does the profit in the income statement match what the books moved to retained earnings? And can every figure be traced to its postings? In a spreadsheet each answer is a separate check that is easy to break.

## The solution

1. **Prepare** (`analysis/prepare.py`): reads the workbook (ledger, chart of accounts, countries, calendar), derives debit and credit from the stored amount and the account class, numbers each posting, builds the month-end balance of every account in every country, splits the chart of accounts into its levels, and stops if any rule it relies on fails. It writes clean tables to `output/`.
2. **Model** (`powerbi/gl-trial-balance.SemanticModel`): A star schema: 7 tables around two fact tables, 7 relationships, 72 explicit measures. The ledger lines and a monthly balance snapshot share the date, account and country dimensions; the five levels of the chart of accounts are columns of `Account`. Grain, relationships and the reasons for each table: [powerbi/02-model.md](powerbi/02-model.md).
3. **Report** (`powerbi/gl-trial-balance.Report`): a cover and three pages: trial balance, income statement, account drill-down.
4. **Check** (`powerbi/06-checks.md`): the number every card and table must show, computed from the source by script, and the headline numbers captured before the redesign next to the same numbers now (`analysis/baseline.py`, `powerbi/baseline.json`).

## The data

The ledger workbook "General Ledger (Financial data set)" on Kaggle by Irfan Sharif:
<https://www.kaggle.com/datasets/irfansharif/generalledger>

The data is © its original authors ("Data files © Original Authors" on the Kaggle page; no other licence is stated). **This repository contains no copy of the data and no row-level output**: `data/input/` and `output/` are not committed, and the screenshots show totals only. The drill-down page lists ledger lines, so it has no screenshot here. To rebuild, download the workbook yourself from the page above and save it as `data/input/general-ledger.xlsx`.

What the workbook holds, measured by `analysis/prepare.py`:

| Item | Value |
|---|---|
| Ledger lines | 27,909 |
| Period | 2018-01-01 to 2020-12-31 (1,096 days) |
| Accounts | 54 in the chart, 38 used |
| Countries | 7 |
| Postings (one date, one country, one transaction type) | 12,586 |
| Transaction types | 31 |

## What the checks prove

| Check | Result |
|---|---|
| Debits and credits, whole period | 91,853,668 each |
| Postings that do not balance | 0 of 12,586 |
| Months and countries that do not balance | 0 |
| Monthly closing entry against profit, 252 months x countries | equal every time (3,216,948 in total) |

How debit and credit are derived: the source stores one signed amount (assets and liabilities up are plus, income is plus, expenses are minus), and the stored amounts sum to 24,640,002, so they are not debit and credit as they stand. For assets a plus amount is a debit; for every other class a minus amount is a debit. The rule is tested on every posting, month and country, not assumed.

Income statement, 2020 against 2019, all countries (from `powerbi/06-checks.md`):

| Line | 2020 | 2019 |
|---|---|---|
| Net sales | 7,835,369 | 5,697,845 |
| Gross profit | 5,341,360 | 3,968,546 |
| Operating profit | 1,522,166 | 1,475,688 |
| Net profit | 1,289,945 | 1,303,147 |

## The model

![Semantic model: two fact tables in the middle, dimensions around them](docs/star-schema.drawio.svg)

| Table | Kind | Rows |
|---|---|---|
| General Ledger | Fact: one ledger line | 27,909 |
| Monthly Balance | Fact (periodic snapshot): one account, country and month-end | 9,576 |
| Date | Dimension | 1,096 |
| Account | Dimension: the chart of accounts (account group, two sub classes, class and report as columns) | 54 |
| Country | Dimension, with its region | 7 |
| Transaction Type | Dimension (ledger lines only) | 31 |
| Statement Line | Disconnected axis for the income statement rows | 12 |
| _Measures | Measures only | |

The numbers are written by `build_pbip.py` to `powerbi/numbers.json`.

## Pages

| Page | Question |
|---|---|
| Home | Where do I start? |
| Trial balance | Do debits equal credits, account by account? |
| Income statement | How did each line move month by month? |
| Drill-down | Which postings sit behind the numbers? |

![Income statement](docs/screenshots/2-Income-statement.png)

## Limits you should know

- There is no department in the data: the entity is the country (7 countries). The drill-down goes from class to account group to account to posting.
- The entry number in the source is not a key (1,992 whole numbers, 3,992 values as stored, because a stored 1.10 reads as 1.1). Postings are therefore defined as one date, one country and one transaction type, and each line gets its own key.
- The ledger has no opening balances. Balances to date are the sum of postings from 1 January 2018.
- Profit-and-loss accounts stay open: the monthly closing entry copies profit to retained earnings without clearing them, so the trial balance shows both.
- There is no header table: the entry number is not a document key and the posting number is derived (see [powerbi/02-model.md](powerbi/02-model.md)). `Posting No` stays on the ledger line.
- `Monthly Balance` has no transaction type, so the balance cannot be split by type.
- The report was refreshed in Power BI Desktop on 2026-12-25 with no table or measure error, and the Trial balance page shows the totals of [powerbi/06-checks.md](powerbi/06-checks.md). The other pages were not compared figure by figure.
- `powerbi/build_pbip.py` writes the whole report again. The SVG visuals and chart changes added to the `.pbip` afterwards are not in the script, so running it (or `run.py`) removes them.

## Run it

```
pip install -r requirements.txt
python run.py
```

`run.py` runs `analysis/prepare.py` (in isolated mode, because the workbook is downloaded data), `analysis/baseline.py` (fails if a headline number differs from `powerbi/baseline.json`), `analysis/write_checks.py` and `powerbi/build_pbip.py`. Open `powerbi/gl-trial-balance.pbip` in Power BI Desktop and refresh. The parameter `OutputFolder` is set to this repo's `output\` folder when the project is built.

## Layout

```
analysis/     prepare.py (clean tables and checks.json), baseline.py, write_checks.py
config/       project.json
data/         README.md (where the workbook comes from); input/ is not committed
docs/         screenshots/, star-schema.drawio.svg (model diagram)
output/       clean tables (not committed)
powerbi/      build_pbip.py, measures.py, the build-pack documents, the .pbip project
```
