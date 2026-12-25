# Data

The source file is not committed and must not be. The data is © its original authors.

1. Open <https://www.kaggle.com/datasets/irfansharif/generalledger> and download the dataset.
2. Save the workbook as `data/input/general-ledger.xlsx`.

The workbook has six sheets: `GL` (27,909 lines), `Chart of Accounts` (54), `Territory` (7), `Calendar` (1,096 days), and two statement mapping sheets (`CashFlow_St`, `SoCE_St`) that the report does not use.

`python -I analysis/prepare.py` reads the workbook and writes the clean tables to `output/` (not committed either).
