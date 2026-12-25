# Power BI build pack

Open `gl-trial-balance.pbip` in Power BI Desktop. The project is written by `build_pbip.py`; edit the specs, then rebuild, rather than editing the generated JSON by hand.

| File | What it holds |
|---|---|
| `00-brief.md`, `00-page-plan.md` | audience, questions, KPIs, page plan |
| `01-power-query.md` | the Power Query for each table (generated) |
| `02-model.md` | grain per table, relationship table, hierarchies, monthly balance, header and line check, columns with descriptions (generated) |
| `numbers.json` | row count per table, model counts, headline numbers (generated) |
| `baseline.json` | headline numbers captured before the redesign; `analysis/baseline.py` compares the current tables with it |
| `03-measures.dax` | all 72 measures with descriptions (generated from `measures.py`) |
| `03-design-brief.md`, `theme.json`, `brand/brand.json` | look and palette |
| `04-pages.md` | the visuals on each page and their fields (generated) |
| `06-checks.md` | the numbers every card and table must show (generated from the data) |
| `build_pbip.py`, `pbip_lib.py`, `measures.py`, `diagram.py`, `pil_render.py` | the builder, the model diagram and Model-view layout (`diagram.py`), the background drawing (Pillow) |
| `icons/` | Lucide icons used in the backgrounds (ISC licence) |
| `gl-trial-balance.pbip`, `.Report`, `.SemanticModel` | the project; the background PNG files are in `gl-trial-balance.Report/StaticResources/RegisteredResources/` |

## First open

1. Open `gl-trial-balance.pbip`. If asked, allow the CSV files in `output/` to be read.
2. Check the parameter `OutputFolder` (Transform data) holds the full path of `output\`, with a closing backslash. Refresh.
3. Compare each page with `06-checks.md`.

## To change something

| To change | Edit |
|---|---|
| a measure | `measures.py`, then `python powerbi/build_pbip.py` |
| a colour | `brand/brand.json`, then rebuild (theme and backgrounds follow) |
| the default year | `config/project.json` (`report.default_year`) |
| a visual's position | the page block in `build_pbip.py` |
| the debit and credit rule, the chart levels, the monthly balance, or the income statement lines | `analysis/prepare.py` and `config/project.json` |
| a table, column or relationship | the table specs in `build_pbip.py`, then `python run.py` |

## Design choices

Dark sidebar and white rounded cards drawn into each page background; visuals sit on the cards without their own box. One accent colour (#2563EB), greys, green and red only for good and bad. Every chart title is a question. Debit and credit are derived once in `prepare.py`, so the model only sums them.
