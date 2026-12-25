# 1. Power Query

Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/`; Power Query only connects, types
and renames. All logic (debit and credit, posting numbers, income statement lines) is done in `analysis/prepare.py`. The parameter `OutputFolder`
holds the full path of the `output\` folder, with a closing backslash.

## General Ledger

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "fact_gl.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"line_key", Int64.Type}, {"date", type date}, {"country_key", Int64.Type}, {"account_key", Int64.Type}, {"type_key", Int64.Type}, {"entry_no", Int64.Type}, {"posting_no", Int64.Type}, {"amount", Int64.Type}, {"debit", Int64.Type}, {"credit", Int64.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"line_key", "Line Key"}, {"date", "Date"}, {"country_key", "Country Key"}, {"account_key", "Account Key"}, {"type_key", "Type Key"}, {"entry_no", "Entry No"}, {"posting_no", "Posting No"}, {"amount", "Amount"}, {"debit", "Debit"}, {"credit", "Credit"}})
in
    Renamed
```

## Monthly Balance

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "fact_monthly_balance.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month_end", type date}, {"account_key", Int64.Type}, {"country_key", Int64.Type}, {"closing_balance", Int64.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"month_end", "Month End"}, {"account_key", "Account Key"}, {"country_key", "Country Key"}, {"closing_balance", "Closing Balance"}})
in
    Renamed
```

## Account

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_account.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"account_key", Int64.Type}, {"account_code", Int64.Type}, {"account", type text}, {"account_group_key", Int64.Type}, {"account_group", type text}, {"sub_class_2_key", Int64.Type}, {"sub_class_2", type text}, {"sub_class_key", Int64.Type}, {"sub_class", type text}, {"class_key", Int64.Type}, {"class", type text}, {"report", type text}, {"report_order", Int64.Type}, {"income_statement_line", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"account_key", "Account Key"}, {"account_code", "Account Code"}, {"account", "Account"}, {"account_group_key", "Account Group Key"}, {"account_group", "Account Group"}, {"sub_class_2_key", "Sub Class 2 Key"}, {"sub_class_2", "Sub Class 2"}, {"sub_class_key", "Sub Class Key"}, {"sub_class", "Sub Class"}, {"class_key", "Class Key"}, {"class", "Class"}, {"report", "Report"}, {"report_order", "Report Order"}, {"income_statement_line", "Income Statement Line"}})
in
    Renamed
```

## Country

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_country.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"country_key", Int64.Type}, {"country", type text}, {"region_key", Int64.Type}, {"region", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"country_key", "Country Key"}, {"country", "Country"}, {"region_key", "Region Key"}, {"region", "Region"}})
in
    Renamed
```

## Transaction Type

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_transaction_type.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"type_key", Int64.Type}, {"transaction_type", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"type_key", "Type Key"}, {"transaction_type", "Transaction Type"}})
in
    Renamed
```

## Statement Line

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_statement_line.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"line_order", Int64.Type}, {"line", type text}, {"line_kind", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"line_order", "Line Order"}, {"line", "Line"}, {"line_kind", "Line Kind"}})
in
    Renamed
```
