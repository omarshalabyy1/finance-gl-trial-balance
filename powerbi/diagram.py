"""Star-schema diagram and Model-view layout, both drawn from the TABLES and REL lists of build_pbip.py.

write_diagram() writes docs/star-schema.drawio.svg: an SVG that GitHub shows as an image, with the draw.io source in its `content`
attribute so app.diagrams.net can edit it. Visible shapes and draw.io cells come from the same cell list.
write_layout() writes diagramLayout.json so Power BI Desktop opens Model view with the fact in the middle and the dimensions around it.
"""
import html
import json
from pathlib import Path

from PIL import ImageFont

from pbip_lib import guid

W, G, FACT_W, HEAD, ROW = 250, 70, 480, 36, 20
PAL = {"Fact": ("#DAE8FC", "#6C8EBF"), "Dimension": ("#D5E8D4", "#82B366"), "Disconnected axis": ("#F5F5F5", "#666666"),
       "Measures": ("#E1D5E7", "#9673A6")}
INK, MUTED, LINE = "#0B1220", "#475569", "#475569"
TYPES = {"int64": "int", "string": "text", "dateTime": "date", "double": "decimal", "boolean": "bool"}
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)

# top-left corner of every table. Facts in the middle, side by side; Date and Country on top; Account below the two facts; Transaction Type beside
# the ledger; the disconnected axis and the measures in the bottom right.
POS = {"General Ledger": (915, 398), "Monthly Balance": (1395, 458),
       "Date": (1000, 100), "Country": (1480, 100),
       "Transaction Type": (605, 478),
       "Account": (1240, 760),
       "Statement Line": (1560, 760), "_Measures": (1860, 760)}
FACTS = ("General Ledger", "Monthly Balance")


def _cols(t):
    return t["columns"]


def _height(t):
    return HEAD + ROW * len(_cols(t)) + 8


def _pos(t):
    return POS[t["name"]]


def _width(t):
    return FACT_W if t["name"] in FACTS else W


def _edge(a, b):
    """Line between box a (the many end) and box b (the one end): straight across when the boxes face each other, else from edge to edge."""
    (ax, ay), (bx, by_) = _pos(a), _pos(b)
    aw, ah, bw, bh = _width(a), _height(a), _width(b), _height(b)
    oy = min(ay + ah, by_ + bh) - max(ay, by_)
    ox = min(ax + aw, bx + bw) - max(ax, bx)
    if oy >= 20:
        y = max(ay, by_) + oy / 2
        return ((ax, y), (bx + bw, y)) if bx < ax else ((ax + aw, y), (bx, y))
    if ox >= 20:
        x = max(ax, bx) + ox / 2
        return ((x, ay), (x, by_ + bh)) if by_ < ay else ((x, ay + ah), (x, by_))
    acx, bcx = ax + aw / 2, bx + bw / 2
    ax_ = min(max(bcx, ax + 30), ax + aw - 30)
    bx_ = min(max(acx, bx + 30), bx + bw - 30)
    return ((ax_, ay), (bx_, by_ + bh)) if by_ < ay else ((ax_, ay + ah), (bx_, by_))


def write_diagram(tables, rels, rows, out):
    by = {t["name"]: t for t in tables}
    fk = {(f_t, f_c) for f_t, f_c, _, _ in rels}
    cells, svg = [], []
    for i, t in enumerate(tables):
        x, y = _pos(t)
        w, h = _width(t), _height(t)
        fill, stroke = PAL[t["role"].split(" (")[0]]
        dash = "dashed=1;" if t["role"] == "Disconnected axis" else ""
        n_rows = rows.get(t["name"])
        head = html.escape(t["name"]) + (f' <font style="font-size:11px;font-weight:normal">{n_rows:,} rows</font>' if n_rows else "")
        tid = f"t{i}"
        cells.append(f'<mxCell id="{tid}" value="{html.escape(head, quote=True)}" style="swimlane;fontStyle=1;startSize={HEAD};fillColor={fill};strokeColor={stroke};{dash}'
                     f'fontColor={INK};fontFamily=Segoe UI;fontSize=14;html=1;collapsible=0;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"'
                   + (' stroke-dasharray="6 4"' if dash else "") + "/>"
                   f'<path d="M{x} {y + HEAD}V{y + 6}a6 6 0 0 1 6 -6H{x + w - 6}a6 6 0 0 1 6 6V{y + HEAD}Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                   f'<text x="{x + 10}" y="{y + 23}" font-family="Segoe UI" font-size="14" font-weight="bold" fill="{INK}">{html.escape(t["name"])}</text>')
        if n_rows:
            tw = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14).getlength(t["name"])
            svg.append(f'<text x="{x + 10 + tw + 8}" y="{y + 23}" font-family="Segoe UI" font-size="11" fill="{MUTED}">{n_rows:,} rows</text>')
        for j, c in enumerate(_cols(t)):
            if t["name"] == "_Measures":
                label, kind, typ = f"{len(tables[-1].get('measures', []))} measures", "", ""
            else:
                kind = "PK" if c.get("key") else "FK" if (t["name"], c["name"]) in fk else ""
                label, typ = c["name"], TYPES[c["dtype"]]
            ry = y + HEAD + ROW * j + 4
            hid = c.get("hidden") and t["name"] != "_Measures"
            colour = MUTED if hid else INK
            assert 36 + FONT.getlength(label) + FONT.getlength(typ) + 16 < w, (t["name"], label)
            style = "italic" if hid else "normal"
            svg.append(f'<text x="{x + 8}" y="{ry + 14}" font-family="Segoe UI" font-size="11" font-weight="bold" fill="{stroke}">{kind}</text>'
                       f'<text x="{x + 36}" y="{ry + 14}" font-family="Segoe UI" font-size="13" font-style="{style}" fill="{colour}">{html.escape(label)}</text>'
                       f'<text x="{x + w - 8}" y="{ry + 14}" font-family="Segoe UI" font-size="12" text-anchor="end" fill="{MUTED}">{typ}</text>')
            cells.append(f'<mxCell id="{tid}r{j}.n" value="{html.escape((kind + "  " if kind else "") + label)}" style="text;align=left;verticalAlign=middle;'
                         f'fontFamily=Segoe UI;fontSize=13;fontColor={colour};fontStyle={2 if hid else 0};html=1;spacingLeft=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="0" y="{HEAD + ROW * j + 4}" width="{w - 60}" height="{ROW}" as="geometry"/></mxCell>')
            cells.append(f'<mxCell id="{tid}r{j}.t" value="{typ}" style="text;align=right;verticalAlign=middle;fontFamily=Segoe UI;fontSize=12;'
                         f'fontColor={MUTED};html=1;spacingRight=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="{w - 60}" y="{HEAD + ROW * j + 4}" width="60" height="{ROW}" as="geometry"/></mxCell>')
    ids = {t["name"]: f"t{i}" for i, t in enumerate(tables)}
    for k, (f_t, _, t_t, _) in enumerate(rels):
        (x1, y1), (x2, y2) = _edge(by[f_t], by[t_t])
        cells.append(f'<mxCell id="e{k}" style="edgeStyle=none;rounded=0;html=1;startArrow=ERmany;endArrow=ERmandOne;startFill=0;endFill=0;'
                     f'strokeColor={LINE};strokeWidth=1.5;" edge="1" parent="1" source="{ids[f_t]}" target="{ids[t_t]}">'
                     f'<mxGeometry relative="1" as="geometry"><Array as="points"/><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
                     f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')
        dx, dy = x2 - x1, y2 - y1
        n = (dx * dx + dy * dy) ** 0.5
        ux, uy, px, py = dx / n, dy / n, -dy / n, dx / n
        f = lambda d, p: f"{x1 + ux * d + px * p:.1f} {y1 + uy * d + py * p:.1f}"
        g = lambda d, p: f"{x2 - ux * d + px * p:.1f} {y2 - uy * d + py * p:.1f}"
        # crow's foot at the many end (start), two bars at the one end (end)
        svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE}" stroke-width="1.5"/>'
                   f'<path d="M{f(12, 0)}L{f(0, -7)}M{f(12, 0)}L{f(0, 7)}M{f(12, 0)}L{f(0, 0)}" stroke="{LINE}" stroke-width="1.5" fill="none"/>'
                   f'<path d="M{g(10, -7)}L{g(10, 7)}M{g(15, -7)}L{g(15, 7)}" stroke="{LINE}" stroke-width="1.5"/>')
    width, height = 2190, 760 + 190
    title = "General ledger to trial balance: semantic model"
    key = ("Blue = fact, green = dimension, grey dashed = disconnected axis, purple = measures. Crow's foot = many, bar = one. "
           "Italic grey = hidden column.")
    cells.append(f'<mxCell id="title" value="{html.escape(title)}" style="text;fontSize=26;fontStyle=1;fontFamily=Segoe UI;fontColor={INK};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="14" width="900" height="36" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="key" value="{html.escape(key)}" style="text;fontSize=13;fontFamily=Segoe UI;fontColor={MUTED};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="52" width="2000" height="24" as="geometry"/></mxCell>')
    mx = (f'<mxfile host="app.diagrams.net"><diagram name="Star schema" id="star"><mxGraphModel dx="0" dy="0" grid="0" gridSize="10" guides="1" '
          f'tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{width}" pageHeight="{height}" math="0" shadow="0">'
          f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')
    top = 0
    out_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height - top}" viewBox="0 {top} {width} {height - top}" '
               f'content="{html.escape(mx, quote=True)}"><rect x="0" y="{top}" width="{width}" height="{height - top}" fill="#FFFFFF"/>'
               f'<text x="40" y="40" font-family="Segoe UI" font-size="26" font-weight="bold" fill="{INK}">{html.escape(title)}</text>'
               f'<text x="40" y="68" font-family="Segoe UI" font-size="13" fill="{MUTED}">{html.escape(key)}</text>{"".join(svg)}</svg>')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(out_svg, encoding="utf-8")


def write_layout(tables, out):
    """Model view: same arrangement as the diagram (fact in the middle, dimensions around it), stretched to Desktop's box sizes."""
    nodes = []
    for i, t in enumerate(tables):
        x, y = _pos(t)
        nodes.append({"location": {"x": round(x * 0.92, 1), "y": round(y * 1.5, 1)}, "nodeIndex": t["name"], "nodeLineageTag": guid(t["name"]),
                      "size": {"height": 64 + 26 * len(_cols(t)), "width": 234}, "zIndex": i + 1})
    layout = {"version": "1.1.0", "diagrams": [{"ordinal": 0, "scrollPosition": {"x": 0, "y": 0}, "nodes": nodes, "name": "All tables", "zoomValue": 50,
                                                  "pinKeyFieldsToTop": False, "showExtraHeaderInfo": False, "hideKeyFieldsWhenCollapsed": False,
                                                  "tablesLocked": False}],
              "selectedDiagram": "All tables", "defaultDiagram": "All tables"}
    Path(out).write_text(json.dumps(layout, indent=2), encoding="utf-8")
