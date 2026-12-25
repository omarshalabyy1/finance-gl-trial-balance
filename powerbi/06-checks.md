# 6. Checks

The numbers each page must show. Every value below is computed by `analysis/write_checks.py` from `output/checks.json`,
which `analysis/prepare.py` writes from the source workbook. If a card shows anything else, the build is wrong.

Slicers as the report opens: Year 2020 on every page, everything else cleared. Amounts are shown as stored.

## Row counts (Data view)

| # | Table | Rows |
|---|---|---|
| C1 | `General Ledger` | 27,909 |
| C2 | `Monthly Balance` | 9,576 |
| C3 | `Date` | 1,096 |
| C4 | `Account` | 54 |
| C5 | `Country` | 7 |
| C6 | `Transaction Type` | 31 |
| C7 | `Statement Line` | 12 |

`Date` is a calculated table, one row per day from 2018-01-01 to 2020-12-31 (1,096 days).
`Monthly Balance`: 266 account and country pairs x 36 month-ends; 9,576 closing balances rebuilt from the ledger lines, 0 differ; closing balances net to zero in every country and month (0 do not).

## Facts about the ledger

- 27,909 ledger lines in 12,586 postings (one date, one country, one transaction type); every posting balances.
- Debits 91,853,668 and credits 91,853,668 over the whole period; they are equal.
- The stored amounts sum to 24,640,002, not zero: the stored amount is in natural sign, which is why debit and credit are derived.
- The entry number is not a key: 1,992 entry numbers (whole part), but 3,992 distinct values as stored, because a stored 1.10 reads as 1.1.
- The monthly closing entry was checked for 252 months x countries: profit equals the amount moved to retained earnings every time (3,216,948 in total, which is the net profit of all three years).


## Trial balance page (Year 2020, all countries)

| # | Visual | Must show |
|---|---|---|
| C8 | Debits card | 40.7M, reference Credits 40.7M, badge ✓ Balanced |
| C9 | Net profit card | 1.3M, reference Closing entry 1.3M, badge ✓ Matches closing entry |
| C10 | Postings card | 4,221, reference Lines 9,359, badge 2.2 lines each |
| C11 | Accounts used card | 38, reference In chart 54, badge 70% of chart |

## Trial balance table (Year 2020; amounts, then balances to 31 Dec 2020)

| # | Account | Debits | Credits | Debit balance | Credit balance |
|---|---|---|---|---|---|
| C12 | Cash at Bank | 10,526,881 | 11,612,997 | 3,809,876 | 0 |
| C13 | Cash in hand | 688,956 | 203,122 | 700,856 | 0 |
| C14 | Trade Receivables | 6,458,774 | 5,985,242 | 1,253,994 | 0 |
| C15 | Inventory | 3,297,888 | 2,494,009 | 1,326,242 | 0 |
| C16 | Securities | 672,000 | 0 | 1,314,667 | 0 |
| C17 | Office Furniture & Equipment | 3,363,360 | 1,714,944 | 3,677,220 | 0 |
| C18 | Patents and trademarks | 100,320 | 15,960 | 237,146 | 0 |
| C19 | Trade Payables | 3,166,722 | 3,297,888 | 0 | 369,984 |
| C20 | Accrued Expenses | 2,633,892 | 2,583,130 | 0 | 174,663 |
| C21 | Interest Payable | 24,979 | 25,404 | 0 | 2,345 |
| C22 | Tax payable | 223,561 | 304,535 | 0 | 279,087 |
| C23 | Dividends payable | 376,740 | 394,992 | 0 | 214,369 |
| C24 | Long Term Obligations | 0 | 363,697 | 0 | 931,197 |
| C25 | Share Capital | 0 | 1,643,200 | 0 | 8,105,867 |
| C26 | Retained Earnings | 295,790 | 1,585,735 | 0 | 3,216,948 |
| C27 | Dividends paid | 394,992 | 0 | 974,459 | 0 |
| C28 | Sales | 0 | 8,005,347 | 0 | 17,555,931 |
| C29 | Sales Return | 169,978 | 0 | 447,289 | 0 |
| C30 | Cost of Sales | 2,494,009 | 0 | 5,415,490 | 0 |
| C31 | Salaries | 527,436 | 0 | 1,161,852 | 0 |
| C32 | Commissions | 864,053 | 39,356 | 1,612,614 | 0 |
| C33 | Advertisements | 134,431 | 0 | 270,525 | 0 |
| C34 | Travel | 242,865 | 0 | 488,750 | 0 |
| C35 | Entertainment | 345,168 | 0 | 694,582 | 0 |
| C36 | Office Supplies | 163,552 | 0 | 329,128 | 0 |
| C37 | Professional Services | 226,663 | 0 | 456,155 | 0 |
| C38 | Telephone | 194,380 | 0 | 391,163 | 0 |
| C39 | Utilities | 130,614 | 0 | 262,863 | 0 |
| C40 | Other Expenses | 314,548 | 0 | 632,965 | 0 |
| C41 | Equipment | 698,880 | 0 | 1,603,476 | 0 |
| C42 | Amortization of Intangible Assets | 15,960 | 0 | 50,424 | 0 |
| C43 | Interest Income | 0 | 30,868 | 0 | 60,985 |
| C44 | Gain/Loss on Sales of Asset | 0 | 6,351 | 0 | 16,286 |
| C45 | Exchange Loss/Gain | 160 | 5,176 | 0 | 10,935 |
| C46 | Dividend Income | 0 | 30,030 | 0 | 67,698 |
| C47 | Interest Expense | 25,404 | 0 | 62,844 | 0 |
| C48 | Taxation | 304,535 | 25,453 | 614,767 | 0 |
| C49 | Adjusting | 1,585,735 | 295,790 | 3,216,948 | 0 |
| C50 | **Total** | **40,663,226** | **40,663,226** | **31,006,295** | **31,006,295** |

## Income statement page (Year 2020 against 2019, all countries)

| # | Line | 2020 | 2019 | Change |
|---|---|---|---|---|
| C51 | Sales | 8,005,347 | 5,856,210 | +36.7% |
| C52 | Sales Returns | -169,978 | -158,365 | -7.3% |
| C53 | Net Sales | 7,835,369 | 5,697,845 | +37.5% |
| C54 | Cost of Sales | -2,494,009 | -1,729,299 | -44.2% |
| C55 | Gross Profit | 5,341,360 | 3,968,546 | +34.6% |
| C56 | Operating Expenses | -3,104,354 | -1,960,802 | -58.3% |
| C57 | Depreciation & Amortization | -714,840 | -532,056 | -34.4% |
| C58 | Operating Profit | 1,522,166 | 1,475,688 | +3.1% |
| C59 | Non-operating Items | 72,265 | 47,162 | +53.2% |
| C60 | Interest Expense | -25,404 | -21,600 | -17.6% |
| C61 | Taxation | -279,082 | -198,103 | -40.9% |
| C62 | Net Profit | 1,289,945 | 1,303,147 | -1.0% |

## Income statement cards (Year 2020)

| # | Card | Must show |
|---|---|---|
| C63 | Net Sales | 7.8M, prior year 5.7M, ▲ 37.5% |
| C64 | Gross Profit | 5.3M, prior year 4.0M, ▲ 34.6% |
| C65 | Operating Profit | 1.5M, prior year 1.5M, ▲ 3.1% |
| C66 | Net Profit | 1.3M, prior year 1.3M, ▼ 1.0% |

## Net profit by country (Year 2020)

| # | Country | Net profit |
|---|---|---|
| C67 | USA | 437,934 |
| C68 | Canada | 87,593 |
| C69 | UK | -42,951 |
| C70 | Germany | 166,496 |
| C71 | France | 261,600 |
| C72 | Australia | -189,659 |
| C73 | New Zealand | 568,932 |

## Account drill-down page (Year 2020, no account filter)

| # | Visual | Must show |
|---|---|---|
| C74 | Debits card | 40.7M, reference Credits 40.7M, badge Net debit 0 |
| C75 | Net movement card | 0, reference Balance to date 0, badge Net debit |
| C76 | Postings card | 4,221, reference Lines 9,359 |

Pick one account in the Account slicer: the postings table then lists only that account's lines, and Debits and Credits in the table add up to the cards.

## Baseline before and after the redesign

`powerbi/baseline.json` holds the headline numbers captured from the tables before the model was redesigned (7 tables, 4 relationships). `analysis/baseline.py` recomputes 18 groups from the current tables and fails if one differs; today 18 of 18 are identical. The sample below is written from both sides. Year-end balances of every account are also read from `Monthly Balance` and compared.


## Baseline against now

| # | Number | Before | After | Result |
|---|---|---|---|---|
| C77 | Ledger lines | 27,909 | 27,909 | identical |
| C78 | Debits, whole period | 91,853,668 | 91,853,668 | identical |
| C79 | Credits, whole period | 91,853,668 | 91,853,668 | identical |
| C80 | Stored amounts, sum | 24,640,002 | 24,640,002 | identical |
| C81 | Postings | 12,586 | 12,586 | identical |
| C82 | SHA-256 of the ledger lines (first 16 characters) | 71b5d8ad3865c3bb | 71b5d8ad3865c3bb | identical |
| C83 | Net profit 2018 | 623,856 | 623,856 | identical |
| C84 | Net profit 2019 | 1,303,147 | 1,303,147 | identical |
| C85 | Net profit 2020 | 1,289,945 | 1,289,945 | identical |
| C86 | Net profit, all years | 3,216,948 | 3,216,948 | identical |
| C87 | Balance to date, class Adjusting | 3,216,948 | 3,216,948 | identical |
| C88 | Balance to date, class Assets | 12,320,001 | 12,320,001 | identical |
| C89 | Balance to date, class Interest & Tax | 677,611 | 677,611 | identical |
| C90 | Balance to date, class Liabilities and Owners Equity | -12,320,001 | -12,320,001 | identical |
| C91 | Balance to date, class Non-operating | -155,904 | -155,904 | identical |
| C92 | Balance to date, class Operating account | 7,954,497 | 7,954,497 | identical |
| C93 | Balance to date, class Trading account | -11,693,152 | -11,693,152 | identical |
| C94 | Debits, country Australia | 12,421,728 | 12,421,728 | identical |
| C95 | Debits, country Canada | 6,706,941 | 6,706,941 | identical |
| C96 | Debits, country France | 10,645,230 | 10,645,230 | identical |
| C97 | Debits, country Germany | 13,150,192 | 13,150,192 | identical |
| C98 | Debits, country New Zealand | 12,218,778 | 12,218,778 | identical |
| C99 | Debits, country UK | 9,366,693 | 9,366,693 | identical |
| C100 | Debits, country USA | 27,344,106 | 27,344,106 | identical |

## If a number is off

| Symptom | Likely cause |
|---|---|
| Every amount is zero or blank | `OutputFolder` points to the wrong folder: set it to the full path of `output\`, then Refresh |
| Debits and credits differ | the debit and credit columns were rebuilt from the amount with a different rule; rerun `analysis/prepare.py` |
| Closing balances are blank | `Date` is not marked as the date table, or the relationship from `Monthly Balance`[Month End] to `Date`[Date] is missing |
| Net profit and closing entry differ | an account that is not profit and loss is inside the income statement lines: check `Income Statement Line` |
