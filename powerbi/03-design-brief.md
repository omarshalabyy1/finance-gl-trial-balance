# 3. Design brief

Follows `powerbi-dashboard/references/look.md` and the reference designs in `powerbi-dashboard/references/designs/` (Sales Performance navy sidebar with white cards; Sparklink clean SaaS). Lessons from `lessons.md` applied: page-navigation buttons instead of the native navigator, drawn card backgrounds with transparent visuals on top, interpolated lines, text boxes taller than their text, question titles, tables at 9 pt.

**Layout (1280 x 720).** Dark sidebar 200 px (brand mark, four page buttons 160 x 38 px, active page a filled accent pill, a one-line note at the bottom), content from x 216. Header title at y 8 and Dropdown slicers at y 10. KPI row: four cards at y 88, 112 px high. Body: two rows of white rounded cards with a soft shadow, 16 px gutters. The income statement page gives its table a full-width card because twelve month columns need the width.

**Charts by question.** Tables for the trial balance, the statement and the postings (bold total row on the trial balance); clustered columns for debits and credits by month; horizontal bars for rankings (top 8, value labels at the bar end); smooth lines for the balance. No pies, no dual axes, no stock photos.

**KPI cards.** The new Card visual: value, a reference line and a badge. The first card's badge says Balanced or the size of the difference; the second says whether profit matches the closing entry. Green or red from a measure, with a tick or an arrow so colour is never the only signal. Neutral grey badges where nothing is good or bad. Icon tile top right, drawn in the background.

**Cover.** A dark page. Left: brand mark, the title, one line of purpose and a "How to read" card with three notes. Right: three numbered navigation cards, each with an icon, the page name, what it answers and an arrow; a transparent button sits over each card.

**Colour.** One accent (#2563EB from the fallback palette, 5.17 contrast on white), a dark navy sidebar, greys, green and red only for good and bad. Theme in `theme.json`.

**Avoid (look.md section 8).** More than five KPI cards, several highlighted elements, gridline-heavy charts, bars that do not start at zero, default Power BI look.
