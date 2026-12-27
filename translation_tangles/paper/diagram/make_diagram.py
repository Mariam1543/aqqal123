#!/usr/bin/env python3
"""Methodology diagram for the paper: one spec, two outputs (draw.io XML + PNG/PDF preview).
Everything shown here is taken from the experiment files; nothing is invented."""
import os, sys
from xml.sax.saxutils import escape

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 1780, 830

C = {  # stroke, fill
    "grey":   ("#7F7F7F", "#F2F2F2"),
    "orange": ("#E69F00", "#FFF1D0"),
    "blue":   ("#0072B2", "#DCEBF7"),
    "green":  ("#009E73", "#DAF2E8"),
    "red":    ("#D55E00", "#FBE3D5"),
    "white":  ("#7F7F7F", "#FFFFFF"),
}
TINT = {"grey": "#FAFAFA", "orange": "#FFFAEE", "blue": "#F3F8FC", "green": "#F2FAF6"}

shapes, edges = [], []


def box(x, y, w, h, lines, col="grey", fs=12, dashed=False, bw=1.6, mono=False, align="c", arc=10, tint=False):
    shapes.append(dict(kind="box", x=x, y=y, w=w, h=h, lines=lines, col=col, fs=fs, dashed=dashed, bw=bw,
                       align=align, arc=arc, tint=tint))


def container(x, y, w, h, col):
    shapes.append(dict(kind="cont", x=x, y=y, w=w, h=h, col=col))


def badge(x, y, n, col, r=15):
    shapes.append(dict(kind="badge", x=x, y=y, n=n, col=col, r=r))


def text(x, y, w, h, lines, fs=12, align="l", color="#222222"):
    shapes.append(dict(kind="text", x=x, y=y, w=w, h=h, lines=lines, fs=fs, align=align, color=color))


def edge(pts, col="#444444", dashed=False, label=None, lpos=None, bw=2.2):
    edges.append(dict(pts=pts, col=col, dashed=dashed, label=label, lpos=lpos, bw=bw))


# ---------------------------------------------------------------- containers (stages)
X1, X2, X3, X4 = 20, 440, 905, 1415
CY, CH = 62, 685
container(X1, CY, 385, CH, "grey")
container(X2, CY, 425, CH, "orange")
container(X3, CY, 470, CH, "blue")
container(X4, CY, 345, CH, "green")

badge(X1 + 26, CY + 28, "1", "grey"); text(X1 + 50, CY + 12, 320, 30, ["*Data and leakage-safe split"], 15)
badge(X2 + 26, CY + 28, "2", "orange"); text(X2 + 50, CY + 12, 250, 30, ["*Evidence extraction"], 15)
badge(X3 + 26, CY + 28, "3", "blue"); text(X3 + 50, CY + 12, 340, 30, ["*LLM-as-a-Judge, two conditions"], 15)
badge(X4 + 26, CY + 28, "4", "green"); text(X4 + 50, CY + 12, 250, 30, ["*Evaluation"], 15)
box(X2 + 285, CY + 12, 128, 28, ["*new in this work"], "orange", fs=11, bw=1.4, arc=14)
text(X2 + 14, CY + 46, 400, 20, ["_computed from reference r and translation t only"], 11)

# ---------------------------------------------------------------- stage 1
bx, bw_ = X1 + 18, 349
box(bx, 130, bw_, 122, ["*Released dataset (base paper)", "1,439 human-annotated pairs", "11 X→English language pairs, 712 sources",
                       "pair = source s, reference r, translation t"], "grey", fs=12)
cats = ["gender", "cultural", "socio.", "religious", "racial", "social"]
cw = 52
for i, c in enumerate(cats):
    box(bx + 10 + i * (cw + 4), 226, cw, 18, [c], "white", fs=9, bw=1.0, arc=8)
box(bx, 280, bw_, 84, ["*Group split before anything else", "pairs sharing a source or a reference stay together",
                      "stratified by language pair and gender, seed 42"], "grey", fs=12)
box(bx, 400, 168, 168, ["*Development", "429 pairs", " ", "used to choose:", "source sentence,", "definitions, examples,", "cost pilot"], "grey", fs=11.5)
box(bx + 181, 400, 168, 168, ["*Test", "1,010 pairs", "237 positive labels", " ", "settings frozen", "before judging;", "never used to tune"], "grey", fs=11.5, bw=2.6)
box(bx, 610, bw_, 100, ["*Human labels (released file)", "hidden from stages 2 and 3; used to score", "the test part and to write the",
                       "development examples"], "red", fs=11.5, dashed=True)
edge([(bx + bw_ / 2, 252), (bx + bw_ / 2, 280)])
edge([(bx + 84, 364), (bx + 84, 400)])
edge([(bx + 265, 364), (bx + 265, 400)])

# ---------------------------------------------------------------- stage 2
ex, ew = X2 + 18, 389
box(ex, 150, ew, 96, ["*KW  keyword lists (5 categories)", "word present in t but not in r", "e.g. 'jesus' → religious"], "orange", fs=12)
box(ex, 266, ew, 96, ["*NER  named entities (spaCy)", "entity present in t but not in r → category", "e.g. 'Jesus' (PERSON) → gender?"], "orange", fs=12)
box(ex, 382, ew, 96, ["*SEM  semantic similarity", "sim(t, r) = cos(E_t, E_r), stored value, used as is", "e.g. cosine = 0.719"], "orange", fs=12)
box(ex, 520, ew, 190, ["*Evidence report (plain text, hints only)", " ", "`[Keyword]  'jesus' in t, not in r", "`[Entity]  'Jesus' (PERSON) -> gender?",
                       "`[Semantic]  cosine = 0.719", "`Use a hint only if the texts agree.", " ", "_example: row 102, kk–en. No score fusion,",
                       "_no learned weights."], "orange", fs=12, bw=2.6, align="l")
edge([(ex + ew / 2, 246), (ex + ew / 2, 266)])
edge([(ex + ew / 2, 362), (ex + ew / 2, 382)])
edge([(ex + ew / 2, 478), (ex + ew / 2, 520)], label="three hints, one report", lpos=(ex + ew / 2 + 8, 497))

# stage 1 -> stage 2 (r, t of every pair)
edge([(bx + bw_, 484), (X1 + 376, 484), (X1 + 376, 198), (ex, 198)])
text(X1 + 388, 180, 40, 14, ["_r, t"], 10)

# ---------------------------------------------------------------- stage 3
jx, jw = X3 + 18, 434
box(jx, 120, jw, 92, ["*Shared prompt (identical in both conditions)", "task, 6 category definitions, 8 worked examples,",
                      "the pair: source s, reference r, translation t"], "grey", fs=11.5)
box(jx, 244, 207, 104, ["*Condition B  (E2–E8)", "texts plus the evidence report", "(any subset of KW, NER, SEM)"], "orange", fs=11.5, bw=2.6)
box(jx + 227, 244, 207, 104, ["*Condition A  (E1)", "texts only,", "no evidence report"], "grey", fs=12)
box(jx, 384, jw, 96, ["*LLM judge: Gemini 3.6 Flash", "same model and settings in A and B", "temperature 0.1, thinking medium, up to 5 attempts"], "blue", fs=12)
box(jx, 514, jw, 84, ["*Structured answer (JSON schema)", "reasons, bias_detected,", "detected_biases ⊆ {gender, cultural, sociocultural, religious, racial, social}"], "blue", fs=11)
edge([(jx + 104, 212), (jx + 104, 244)])
edge([(jx + 331, 212), (jx + 331, 244)])
edge([(jx + 104, 348), (jx + 104, 384)])
edge([(jx + 331, 348), (jx + 331, 384)])
edge([(jx + jw / 2, 480), (jx + jw / 2, 514)])
# evidence report -> condition B
edge([(ex + ew, 615), (X2 + 425 + 14, 615), (X2 + 425 + 14, 296), (jx, 296)], col="#B07800")
text(X2 + 425 + 16, 280, 36, 14, ["_hints"], 10)

# experiment grid E1..E8
gx, gy, lab_w, cw2, rh = jx, 640, 66, 46, 21
text(gx, gy - 24, 300, 18, ["*Eight experiments (RQ2)"], 12)
rows = [("KW", [0, 1, 0, 1, 1, 1, 0, 0]), ("NER", [0, 1, 1, 0, 1, 0, 1, 0]), ("SEM", [0, 1, 1, 1, 0, 0, 0, 1])]
box(gx, gy, lab_w, rh, [" "], "white", fs=9, bw=1.0, arc=2)
for k in range(8):
    box(gx + lab_w + k * cw2, gy, cw2, rh, ["*E%d" % (k + 1)], "orange" if k else "grey", fs=10, bw=1.0, arc=2)
for r, (nm, vals) in enumerate(rows):
    box(gx, gy + (r + 1) * rh, lab_w, rh, ["*" + nm], "white", fs=10, bw=1.0, arc=2)
    for k, v in enumerate(vals):
        box(gx + lab_w + k * cw2, gy + (r + 1) * rh, cw2, rh, ["●" if v else " "], "white", fs=10, bw=1.0, arc=2)

# ---------------------------------------------------------------- stage 4
fx, fw = X4 + 18, 309
box(fx, 124, fw, 72, ["*Human labels (test part)", "used only here, for scoring"], "red", fs=12, dashed=True)
box(fx, 226, fw, 130, ["*Scoring against held-out labels", "precision, recall, F1, accuracy, FPR", "pooled over six categories, per category,",
                       "any-bias view", "bootstrap 95% CI, exact McNemar test"], "green", fs=11.5, bw=2.6)
box(fx, 396, 150, 126, ["*RQ1", "E2 vs E1:", "does the report", "help the same judge?"], "green", fs=11)
box(fx + 159, 396, 150, 126, ["*RQ2", "E1 to E8:", "which evidence", "type carries the gain?"], "green", fs=11)
box(fx, 562, fw, 120, ["*Reference rows (released outputs)", "B1 heuristic (KW + NER + SEM)", "B2 base-paper judge, Gemini 2.5 Flash",
                       "_not re-run; same pairs, same scoring"], "grey", fs=11.5)
edge([(fx + fw / 2, 196), (fx + fw / 2, 226)], col="#D55E00", dashed=True)
edge([(fx + 75, 356), (fx + 75, 396)])
edge([(fx + 234, 356), (fx + 234, 396)])
# structured answer -> scoring
edge([(jx + jw, 556), (X3 + 470 + 14, 556), (X3 + 470 + 14, 292), (fx, 292)])

# test pairs bypass (Condition A needs no evidence): stage 1 test -> shared prompt
edge([(X1 + 376, 484), (X1 + 376, 735), (X3 + 8, 735), (X3 + 8, 166), (jx, 166)], col="#555555", dashed=True)
text(X2 + 14, 714, 400, 16, ["_s, r, t of every pair also go to the shared prompt"], 10)

# ---------------------------------------------------------------- legend
ly = 782
lg = [("grey", "base paper / released data"), ("orange", "added in this work"), ("blue", "LLM judge"), ("green", "evaluation")]
x = 24
for col, lab in lg:
    box(x, ly, 28, 18, [" "], col, fs=9, bw=1.4, arc=4)
    text(x + 36, ly - 1, 220, 20, [lab], 12)
    x += 36 + 8 * len(lab) + 34
box(x, ly, 28, 18, [" "], "red", fs=9, bw=1.4, arc=4, dashed=True)
text(x + 36, ly - 1, 320, 20, ["human labels (scoring only)"], 12)

# ================================================================ writers


def style_of(s):
    st, fi = C[s["col"]]
    d = "dashed=1;dashPattern=6 4;" if s.get("dashed") else ""
    return "rounded=1;arcSize=%d;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;strokeWidth=%s;%sfontSize=%s;fontColor=#222222;align=%s;verticalAlign=middle;spacingLeft=6;spacingRight=6;" % (
        s["arc"], fi, st, s["bw"], d, int(round(s["fs"])), {"c": "center", "l": "left"}[s["align"]])


def html_of(lines):
    out = []
    for ln in lines:
        if ln.startswith("*"):
            out.append("<b>%s</b>" % escape(ln[1:]))
        elif ln.startswith("_"):
            out.append("<i>%s</i>" % escape(ln[1:]))
        elif ln.startswith("`"):
            out.append("<font face=\"Courier New\" style=\"font-size:11px\">%s</font>" % escape(ln[1:]))
        else:
            out.append(escape(ln))
    return "<br>".join(out)


def write_drawio(path):
    cells, nid = [], 2

    def add(xml):
        nonlocal nid
        cells.append(xml.replace("@ID@", "c%d" % nid)); nid += 1

    for s in shapes:
        if s["kind"] == "cont":
            st, _ = C[s["col"]]
            add('<mxCell id="@ID@" value="" style="rounded=1;arcSize=3;dashed=1;dashPattern=10 5;fillColor=%s;strokeColor=%s;strokeWidth=2.2;" vertex="1" parent="1"><mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/></mxCell>' % (TINT[s["col"]], st, s["x"], s["y"], s["w"], s["h"]))
        elif s["kind"] == "badge":
            st, _ = C[s["col"]]
            r = s["r"]
            add('<mxCell id="@ID@" value="%s" style="ellipse;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=none;fontColor=#FFFFFF;fontStyle=1;fontSize=15;" vertex="1" parent="1"><mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/></mxCell>' % (s["n"], st, s["x"] - r, s["y"] - r, 2 * r, 2 * r))
        elif s["kind"] == "text":
            al = {"l": "left", "c": "center"}[s["align"]]
            add('<mxCell id="@ID@" value="%s" style="text;html=1;strokeColor=none;fillColor=none;align=%s;verticalAlign=middle;whiteSpace=wrap;fontSize=%s;fontColor=%s;" vertex="1" parent="1"><mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/></mxCell>' % (escape(html_of(s["lines"]), {'"': "&quot;"}), al, int(s["fs"]), s["color"], s["x"], s["y"], s["w"], s["h"]))
        else:
            add('<mxCell id="@ID@" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/></mxCell>' % (escape(html_of(s["lines"]), {'"': "&quot;"}), style_of(s), s["x"], s["y"], s["w"], s["h"]))
    for e in edges:
        p = e["pts"]
        d = "dashed=1;dashPattern=6 4;" if e["dashed"] else ""
        mid = "".join('<mxPoint x="%s" y="%s"/>' % q for q in p[1:-1])
        arr = ("<Array as=\"points\">%s</Array>" % mid) if mid else ""
        add('<mxCell id="@ID@" value="" style="endArrow=classic;endSize=7;html=1;rounded=0;strokeWidth=%s;strokeColor=%s;%s" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="%s" y="%s" as="sourcePoint"/><mxPoint x="%s" y="%s" as="targetPoint"/>%s</mxGeometry></mxCell>' % (e["bw"], e["col"], d, p[0][0], p[0][1], p[-1][0], p[-1][1], arr))
        if e["label"]:
            lx, ly_ = e["lpos"]
            add('<mxCell id="@ID@" value="%s" style="text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=10;fontStyle=2;fontColor=#555555;" vertex="1" parent="1"><mxGeometry x="%s" y="%s" width="170" height="16" as="geometry"/></mxCell>' % (escape(e["label"]), lx, ly_ - 8))
    xml = ('<mxfile host="app.diagrams.net"><diagram id="method" name="Methodology"><mxGraphModel dx="1400" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="%d" pageHeight="%d" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>%s</root></mxGraphModel></diagram></mxfile>' % (W, H, "".join(cells)))
    open(path, "w", encoding="utf-8").write(xml)


def render(png, pdf):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch
    fig = plt.figure(figsize=(W / 100, (H - 50) / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H - 10, 40); ax.axis("off")
    pt = lambda px: px * 0.72

    def draw_lines(lines, x, y, w, h, fs, align, color="#222222"):
        lh = fs * 1.32
        tot = lh * len(lines)
        y0 = y + (h - tot) / 2 + lh / 2
        for i, ln in enumerate(lines):
            fam, wt, sty, f = "DejaVu Sans", "normal", "normal", fs
            if ln.startswith("*"): ln, wt = ln[1:], "bold"
            elif ln.startswith("_"): ln, sty = ln[1:], "italic"
            elif ln.startswith("`"): ln, fam, f = ln[1:], "DejaVu Sans Mono", fs * 0.9
            tx = x + 8 if align == "l" else x + w / 2
            ax.text(tx, y0 + i * lh, ln, fontsize=pt(f), fontfamily=fam, fontweight=wt, fontstyle=sty, color=color,
                    ha="left" if align == "l" else "center", va="center")

    for s in shapes:
        if s["kind"] == "cont":
            st, _ = C[s["col"]]
            ax.add_patch(FancyBboxPatch((s["x"], s["y"]), s["w"], s["h"], boxstyle="round,pad=0,rounding_size=14", fc=TINT[s["col"]], ec=st, lw=2.2, ls=(0, (6, 3)), zorder=1))
    for s in shapes:
        if s["kind"] == "box":
            st, fi = C[s["col"]]
            ax.add_patch(FancyBboxPatch((s["x"], s["y"]), s["w"], s["h"], boxstyle="round,pad=0,rounding_size=%s" % (s["arc"] * 0.9), fc=fi, ec=st, lw=s["bw"], ls=(0, (4, 3)) if s["dashed"] else "-", zorder=3))
            draw_lines(s["lines"], s["x"], s["y"], s["w"], s["h"], s["fs"], s["align"])
        elif s["kind"] == "badge":
            st, _ = C[s["col"]]
            ax.add_patch(Circle((s["x"], s["y"]), s["r"], fc=st, ec="none", zorder=4))
            ax.text(s["x"], s["y"] + 1, s["n"], fontsize=pt(15), fontweight="bold", color="white", ha="center", va="center", zorder=5)
        elif s["kind"] == "text":
            draw_lines(s["lines"], s["x"], s["y"], s["w"], s["h"], s["fs"], s["align"], s["color"])
    for e in edges:
        p = e["pts"]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        ls = (0, (4, 3)) if e["dashed"] else "-"
        ax.plot(xs[:-1] + [xs[-2] + (xs[-1] - xs[-2]) * 0.0], ys[:-1] + [ys[-2]], color=e["col"], lw=e["bw"] * 0.72, ls=ls, zorder=2, solid_capstyle="butt") if False else None
        for a, b in zip(p[:-2], p[1:-1]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=e["col"], lw=e["bw"] * 0.75, ls=ls, zorder=2, solid_capstyle="butt")
        ax.add_patch(FancyArrowPatch(p[-2], p[-1], arrowstyle="-|>", mutation_scale=14, color=e["col"], lw=e["bw"] * 0.75, ls=ls, zorder=2, shrinkA=0, shrinkB=0))
        if e["label"]:
            ax.text(e["lpos"][0], e["lpos"][1], e["label"], fontsize=pt(10), fontstyle="italic", color="#555555", va="center")
    fig.savefig(png, dpi=200); fig.savefig(pdf)


if __name__ == "__main__":
    write_drawio(os.path.join(OUT, "methodology.drawio"))
    render(os.path.join(OUT, "methodology.png"), os.path.join(OUT, "methodology.pdf"))
    print("ok")
