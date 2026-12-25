# 4. Pages

Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.

## Home (`pg00Home`)

| Visual | Type | Fields |
|---|---|---|
| card0Trial | actionButton |  |
| card1Income | actionButton |  |
| card2Drill-down | actionButton |  |

## Trial balance (`pg01Trial`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote | textbox |  |
| nav0Home | actionButton |  |
| nav1Trial | actionButton |  |
| nav2Income | actionButton |  |
| nav3Drill-down | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerYear | slicer | Year |
| slicerCountry | slicer | Country |
| kpi0Debits | cardVisual | Debits, Debits balance check Label |
| kpi1Net | cardVisual | Net Profit, Net profit closing check Label |
| kpi2Postings | cardVisual | Postings, Postings lines Label |
| kpi3Accounts | cardVisual | Accounts Used, Accounts used share Label |
| mxTrialBalance | pivotTable | Class, Account Group, Account, Debits, Credits, Closing Debit Balance, Closing Credit Balance |
| colMonthly | clusteredColumnChart | Month, Debits, Credits |
| barAccounts | treemap | Account, Debits |
| barTypes | barChart | Transaction Type, Postings |

## Income statement (`pg02Income`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote | textbox |  |
| nav0Home | actionButton |  |
| nav1Trial | actionButton |  |
| nav2Income | actionButton |  |
| nav3Drill-down | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerYear | slicer | Year |
| slicerCountry | slicer | Country |
| kpi0Net | cardVisual | Net Sales, Net Sales vs prior year Label |
| kpi1Gross | cardVisual | Gross Profit, Gross Profit vs prior year Label |
| kpi2Operating | cardVisual | Operating Profit, Operating Profit vs prior year Label |
| kpi3Net | cardVisual | Net Profit, Net Profit vs prior year Label |
| mxIncome | pivotTable | Line, Line Amount, Month |
| colNetProfit | lineClusteredColumnComboChart | Month, Net Profit, Net Margin % |
| barCountry | barChart | Country, Net Profit |

## Drill-down (`pg03Drill`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote | textbox |  |
| nav0Home | actionButton |  |
| nav1Trial | actionButton |  |
| nav2Income | actionButton |  |
| nav3Drill-down | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerYear | slicer | Year |
| slicerClass | slicer | Class |
| slicerAccount | slicer | Account |
| kpi0Debits | cardVisual | Debits, Debits side Label |
| kpi1Net | cardVisual | Net Movement, Net movement side Label |
| kpi2Postings | cardVisual | Postings, Postings lines Label |
| kpi3Accounts | cardVisual | Accounts Used, Accounts used share Label |
| lnBalance | lineChart | Year Month, Net Movement, Closing Balance |
| barCountry | treemap | Country, Debits |
| tbPostings | tableEx | Date, Posting No, Entry No, Transaction Type, Country, Account, Debits, Credits |
