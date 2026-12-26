"""Small helpers to build the Thesis 1 final report as a .docx (python-docx) in the layout of the department template."""
import re
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

NAVY, BLUE, PALE, GREY = "1F3864", "2E5597", "DCE6F1", "595959"
FONT = "Arial"

# ---------------------------------------------------------------------------------------------------------- bibliography
BIB = {}
ORDER = []          # keys in order of first citation


def load_bib(path):
    txt = open(path, encoding="utf-8").read()
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}\n", txt, re.S):
        typ, key, body = m.group(1), m.group(2).strip(), m.group(3)
        f = {}
        for fm in re.finditer(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body):
            f[fm.group(1)] = fm.group(2)
        f["_type"] = typ
        BIB[key] = f


def _clean(s):
    s = s.replace("\\&", "&").replace("\\_", "_").replace("{\\\"u}", "ü").replace("{\\'e}", "é").replace("\\'e", "é")
    s = s.replace("{\\\"a}", "ä").replace("\\\"u", "ü").replace("{\\'i}", "í").replace("--", "–")
    return s.replace("{", "").replace("}", "").replace("~", " ")


def _authors(a):
    a = _clean(a)
    parts = [x.strip() for x in a.split(" and ")]
    if parts and parts[-1] == "others":
        return ", ".join(parts[:-1]) + " et al." if len(parts) > 1 else "et al."
    if len(parts) > 2:
        return ", ".join(parts[:-1]) + ", and " + parts[-1]
    return " and ".join(parts)


def fmt_ref(key):
    f = BIB[key]
    au = _authors(f.get("author", ""))
    if au.startswith("Yan"):
        au = "Yan et al."
    title = _clean(f.get("title", ""))
    t = f["_type"]
    out = f"{au}, \u201c{title},\u201d "
    if t == "inproceedings":
        out += f"in {_clean(f['booktitle'])}, {f['year']}"
    elif t == "article":
        out += f"{_clean(f['journal'])}"
        if "volume" in f: out += f", vol. {f['volume']}"
        if "number" in f: out += f", no. {f['number']}"
        out += f", {f['year']}"
    elif t == "book":
        out = f"{au}, {title}. {_clean(f.get('address', ''))}: {_clean(f['publisher'])}, {f['year']}"
        return out + "."
    else:
        out += f"{_clean(f.get('howpublished', ''))}, {f['year']}"
    if "pages" in f:
        out += f", pp. {_clean(f['pages'])}"
    if "note" in f:
        out += ", " + _clean(f["note"])
    if "url" in f and "note" not in f:
        out += f". [Online]. Available: {f['url']}"
    return out.rstrip(".") + "."


def has_link(key):
    f = BIB[key]
    return "url" in f or "doi" in f.get("note", "") or "arXiv" in f.get("note", "") or "Anthology" in f.get("note", "") or "arXiv" in f.get("howpublished", "")


def cite_numbers(keys):
    nums = []
    for k in keys:
        if k not in BIB:
            raise KeyError(k)
        if k not in ORDER:
            ORDER.append(k)
        nums.append(ORDER.index(k) + 1)
    nums = sorted(set(nums))
    return "[" + "], [".join(str(n) for n in nums) + "]"


CITE_RE = re.compile(r"@@([\w,]+)@@")


def resolve(text):
    return CITE_RE.sub(lambda m: cite_numbers(m.group(1).split(",")), text)


# ---------------------------------------------------------------------------------------------------------- docx helpers
def _shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _borders(cell, color="A9BCD6", sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), sz); e.set(qn("w:space"), "0"); e.set(qn("w:color"), color)
        b.append(e)
    tcPr.append(b)


def _cell_margins(cell, top=40, bottom=40, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); m.append(e)
    tcPr.append(m)


def _runs(par, text, size, color=None, bold=False, italic=False):
    """Add text with **bold** and _italic_ markers to a paragraph."""
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for p in parts:
        if not p:
            continue
        b = bold
        if p.startswith("**") and p.endswith("**"):
            p, b = p[2:-2], True
        r = par.add_run(p)
        r.font.name = FONT; r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        r.font.size = Pt(size); r.bold = b; r.italic = italic
        if color:
            r.font.color.rgb = RGBColor.from_string(color)



def _fix_table(t, widths_in):
    """Fixed layout with explicit grid so Word and LibreOffice both use the intended widths."""
    tbl = t._tbl; tblPr = tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(int(sum(widths_in) * 1440))); w.set(qn("w:type"), "dxa"); tblPr.append(w)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    grid = tbl.tblGrid
    for gc, wi in zip(grid.findall(qn("w:gridCol")), widths_in):
        gc.set(qn("w:w"), str(int(wi * 1440)))
    for row in t.rows:
        for c, wi in zip(row.cells, widths_in):
            c.width = Inches(wi)

class Report:
    def __init__(self):
        self.doc = Document()
        s = self.doc.sections[0]
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.left_margin = s.right_margin = Inches(0.8)
        s.top_margin, s.bottom_margin = Inches(0.8), Inches(0.8)
        st = self.doc.styles["Normal"]
        st.font.name = FONT; st.font.size = Pt(9.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        st.paragraph_format.space_after = Pt(4)
        self._footer()
        self.width = 6.9  # usable inches

    def _footer(self):
        p = self.doc.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _runs(p, "Thesis 1 Final Report  |  Page ", 8, GREY)
        r = p.add_run()
        for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if t:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
            else:
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
        r.font.size = Pt(8); r.font.color.rgb = RGBColor.from_string(GREY); r.font.name = FONT

    # ---- text
    def h1(self, text, page_break=False):
        if page_break:
            self.doc.add_page_break()
        p = self.doc.add_paragraph(); p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        _runs(p, text, 15, NAVY, bold=True)
        return p

    def h2(self, text):
        p = self.doc.add_paragraph(); p.paragraph_format.space_before = Pt(9); p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        _runs(p, text, 11.5, BLUE, bold=True)
        return p

    def para(self, text, italic=False, size=9.5, color=None, after=4, align=None):
        p = self.doc.add_paragraph(); p.paragraph_format.space_after = Pt(after)
        if align == "justify":
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _runs(p, resolve(text), size, color, italic=italic)
        return p

    def bullets(self, items, size=9.5):
        for it in items:
            p = self.doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.22)
            p.paragraph_format.first_line_indent = Inches(-0.16); p.paragraph_format.space_after = Pt(2)
            _runs(p, "\u2022 " + resolve(it), size)

    def caption(self, text):
        p = self.doc.add_paragraph(); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(6)
        _runs(p, resolve(text), 8.5, GREY, italic=True)

    def picture(self, path, width_in):
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Inches(width_in))

    # ---- boxes and tables
    def box(self, title, lines, color=PALE):
        t = self.doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]; _shade(c, color); _borders(c, "9DB3D1", "6"); _cell_margins(c, 80, 80, 120, 120)
        c.paragraphs[0].paragraph_format.space_after = Pt(2)
        _runs(c.paragraphs[0], title, 9.5, NAVY, bold=True)
        for ln in lines:
            p = c.add_paragraph(); p.paragraph_format.left_indent = Inches(0.2); p.paragraph_format.first_line_indent = Inches(-0.14)
            p.paragraph_format.space_after = Pt(1)
            _runs(p, "\u2022 " + resolve(ln), 8.5)
        _fix_table(t, [self.width])
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def table(self, headers, rows, widths=None, size=8, first_col_bold=False, header_color=NAVY):
        n = len(headers)
        t = self.doc.add_table(rows=1, cols=n); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        if widths is None:
            widths = [self.width / n] * n
        tot = sum(widths); widths = [w * self.width / tot for w in widths]
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]; _shade(c, header_color); _borders(c, header_color); _cell_margins(c)
            c.width = Inches(widths[i]); c.paragraphs[0].paragraph_format.space_after = Pt(0)
            _runs(c.paragraphs[0], h, size, "FFFFFF", bold=True)
        # repeat header row on each page
        trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for r in rows:
            cells = t.add_row().cells
            for i, v in enumerate(r):
                c = cells[i]; _borders(c); _cell_margins(c); c.width = Inches(widths[i])
                chunks = str(v).split("\n")
                for k, chunk in enumerate(chunks):
                    p = c.paragraphs[0] if k == 0 else c.add_paragraph()
                    p.paragraph_format.space_after = Pt(1)
                    _runs(p, resolve(chunk), size, bold=(first_col_bold and i == 0))
            # do not split rows across pages
            trPr = t.rows[-1]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); trPr.append(cs)
        _fix_table(t, widths)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def kv_table(self, rows, widths=(2.0, 4.9)):
        t = self.doc.add_table(rows=0, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        for k, v in rows:
            cells = t.add_row().cells
            _shade(cells[0], PALE); _borders(cells[0]); _borders(cells[1]); _cell_margins(cells[0]); _cell_margins(cells[1])
            cells[0].width = Inches(widths[0]); cells[1].width = Inches(widths[1])
            _runs(cells[0].paragraphs[0], k, 9, NAVY, bold=True); _runs(cells[1].paragraphs[0], resolve(v), 9)
        _fix_table(t, list(widths))
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def replace_placeholders(self, mapping):
        def fix(par):
            for r in par.runs:
                for k, v in mapping.items():
                    if k in r.text:
                        r.text = r.text.replace(k, v)
        for p in self.doc.paragraphs:
            fix(p)
        for t in self.doc.tables:
            for row in t.rows:
                for c in row.cells:
                    for p in c.paragraphs:
                        fix(p)

    def save(self, path):
        self.doc.save(path)
