"""Single-column Word edition of the journal article.

Run from the project root with python-docx, ReportLab and Poppler. Supply
the confirmed sole author explicitly. The article and references follow
paper.py in its own build order. No author identity is stored here.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

from . import paper

WORK = Path("tmp/pdfs/journal/word-assets")
DEST = Path("output/journal/manuscript.docx")
URL = "https://github.com/CheickDiakite-yikes/recursive-hardware/tree/8f33a2f46d69a493a8feb2481026dbb764124295/journal"
FONT = "Times New Roman"
BLUE = "164B70"
CENTER, RIGHT = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT


class Capture(paper.Paper):
    """Record layout calls while reproducing the full typeset reference."""

    def __init__(self, filename):
        super().__init__(filename)
        self.items, self.labels, self.nested = [], [], False
        self.keywords = []

    @contextmanager
    def inside(self):
        old, self.nested = self.nested, True
        try:
            yield
        finally:
            self.nested = old

    def start(self, name, section):
        self.labels.clear()
        with self.inside():
            super().start(name, section)
        if self.n > 1:
            self.items.append(("text", "#" + name))

    def column(self, x, y, *items, **kwargs):
        if not self.nested:
            self.items.extend(("text", t) for t in items if isinstance(t, str))
        with self.inside():
            return super().column(x, y, *items, **kwargs)

    def text(self, x, y, s, *args, **kwargs):
        if not self.nested:
            if self.labels and self.labels[-1][2] == "Keywords":
                self.keywords = [k.strip() for k in str(s).split(",")]
            self.labels.append((x, y, str(s)))
        return super().text(x, y, s, *args, **kwargs)

    def tab(self, x, y, heads, rows, ends, *args, **kwargs):
        rows = list(rows)
        title = self.labels[0][2]
        title = re.sub(r"^Table\s+\d+\.?\s+", "", title)
        if len(self.labels) > 1:
            subtitle = re.split(r"\s*/\s*", self.labels[1][2])
            title += ". " + ", ".join([subtitle[0], *(s.lower() for s in subtitle[1:])])
        self.items.append(("table", title, heads, rows))
        self.labels.clear()
        with self.inside():
            return super().tab(x, y, heads, rows, ends, *args, **kwargs)

    def fig(self, y, label, message, *args, **kwargs):
        if label.startswith("Table"):
            self.items.append(("text", "~" + message))
        else:
            _, baseline, title = self.labels[0]
            self.items.append(("figure", int(label.split()[-1]), self.n,
                               baseline+5, y-14, title, message))
        self.labels.clear()
        with self.inside():
            return super().fig(y, label, message, *args, **kwargs)


def collect(draft):
    WORK.mkdir(parents=True, exist_ok=True)
    copy = WORK / "source.pdf"
    ref = Capture(copy)
    argv = [*sys.argv, "--layout"] if draft else sys.argv
    with patch.object(paper, "Paper", lambda path: ref), patch.object(sys, "argv", argv):
        paper.build(copy)
    if not draft and copy.read_bytes() != paper.DEST.read_bytes():
        raise ValueError("Rebuild the PDF from the current article before exporting Word")
    if len(ref.keywords) != 5:
        raise ValueError("Expected five keywords in the main article")
    return ref.items, copy if draft else paper.DEST, ref.keywords


def node(tag, **attrs):
    elem = OxmlElement(tag)
    for key, value in attrs.items():
        elem.set(qn(tag.split(":")[0]+":"+key), str(value))
    return elem


def field(p, instruction, default):
    p.add_run()._r.append(node("w:fldChar", fldCharType="begin"))
    code = node("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = " " + instruction + " "
    p.add_run()._r.append(code)
    p.add_run()._r.append(node("w:fldChar", fldCharType="separate"))
    p.add_run(str(default))
    p.add_run()._r.append(node("w:fldChar", fldCharType="end"))


def style(doc, name, size, before=0, after=6, bold=False, color="111111", keep=False):
    s = (doc.styles[name] if name in doc.styles else
         doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH))
    if name != "Normal":
        s.base_style = doc.styles["Normal"]
    s.font.name, s.font.size = FONT, Pt(size)
    s.font.bold, s.font.italic = bold, False
    s.font.color.rgb = RGBColor.from_string(color)
    for f in s.element.xpath("./w:rPr/w:rFonts"):
        for k in list(f.attrib):
            if "theme" in k.lower():
                del f.attrib[k]
    for item in s.element.xpath("./w:pPr/w:pBdr|./w:rPr/w:spacing"):
        item.getparent().remove(item)
    fmt = s.paragraph_format
    fmt.space_before, fmt.space_after = Pt(before), Pt(after)
    fmt.line_spacing = 1.09 if size == 12 else 1.03
    fmt.keep_with_next, fmt.keep_together, fmt.widow_control = keep, keep, True
    return s


def setup(author, keywords):
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.left_margin = section.right_margin = Inches(1)
    section.top_margin = section.bottom_margin = Inches(1)
    section.footer_distance = Inches(.47)
    prop = doc.core_properties
    prop.title, prop.author = paper.TITLE, author
    prop.created = prop.modified = datetime.now(timezone.utc)
    prop.subject = "Journal of Systems Architecture, Short Communication"
    prop.keywords = ", ".join(keywords)
    prop.comments = prop.last_modified_by = ""
    style(doc, "Normal", 12)
    style(doc, "Title", 18, after=5, bold=True, keep=True)
    style(doc, "Author", 12, after=9, keep=True)
    style(doc, "Heading 1", 15, before=11, after=5, bold=True, keep=True)
    style(doc, "Heading 2", 12, before=6, after=4, bold=True, color=BLUE, keep=True)
    style(doc, "Keywords", 11, after=8)
    style(doc, "Figure", 11, before=5, after=3, keep=True)
    style(doc, "Caption", 11, after=8)
    style(doc, "Table note", 11, before=4, after=9)
    style(doc, "Cell", 11, after=0)
    style(doc, "Display", 12, after=5)
    style(doc, "Bibliography", 11, after=6)
    style(doc, "Footer", 10, after=0)
    footer = section.footer.paragraphs[0]
    footer.alignment = CENTER
    field(footer, "PAGE", 1)
    doc.add_paragraph(paper.TITLE, "Title")
    doc.add_paragraph(author, "Author")
    return doc


def link(p, label, url):
    h = node("w:hyperlink")
    h.set(qn("r:id"), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
    r = p.add_run(label)
    r.font.color.rgb = RGBColor.from_string(BLUE)
    h.append(r._r)
    p._p.append(h)


def doi(index):
    key = paper.REFS[index-1][1]
    return key if key.startswith("https://") else "https://doi.org/" + key


def math_run(parent, value):
    r = node("m:r")
    props = node("m:rPr")
    props.append(node("m:sty", val="i" if value.isalpha() and value != "max" else "p"))
    r.append(props)
    t = node("m:t")
    t.set(qn("xml:space"), "preserve")
    t.text = value
    r.append(t)
    parent.append(r)


def equation(p, text):
    root = node("m:oMath")
    if text in ("r = x/(x + y)", "xy/(x + y)"):
        if text.startswith("r"):
            math_run(root, "r")
            math_run(root, "=")
        f = node("m:f")
        num, den = node("m:num"), node("m:den")
        math_run(num, "x" if text.startswith("r") else "xy")
        for term in ("x", "+", "y"):
            math_run(den, term)
        f.extend([num, den])
        root.append(f)
        p._p.append(root)
        return
    for part in re.split(r"(max|[bq][₁₂₃]|[ABTNauvmxybrq])", text):
        if not part:
            continue
        if part[-1:] in "₁₂₃" and len(part) == 2:
            sub = node("m:sSub")
            base, index = node("m:e"), node("m:sub")
            math_run(base, part[0])
            math_run(index, str("₁₂₃".index(part[1])+1))
            sub.extend([base, index])
            root.append(sub)
        else:
            math_run(root, part)
    p._p.append(root)


def prose(p, s):
    s = s.replace("Our model is", "Our\u00a0model\u00a0is")
    s = s.replace("The exact ranges on the left", "The exact ranges earlier in this section")
    tokens = re.split(
        r"(\[[0-9, –-]+\]|64 \+ 4 × 32 = 192|[bq][₁₂₃]|\(1 − r\)x|\b(?:r = x|xy)/\(x \+ y\)|"
        r"\bry\b|\bB \+ Nv\b|\bB/u\b|230,000 − 213,500a|300,000 − 282,500a|"
        r"aB/740 \+ 1|50\(N − m\)|m = aB/850|Nv \+ B\(1 − av/u\)|v\(1 − v/u\))", s)
    for i, t in enumerate(tokens):
        if i % 2 == 0:
            p.add_run(t)
        elif t.startswith("["):
            for term in re.split(r"(\d+)", t):
                if term.isdigit():
                    link(p, term, doi(int(term)))
                else:
                    p.add_run(term)
        else:
            equation(p, t)


def caption(p, label, number, title):
    p.add_run(label+" ").bold = True
    field(p, "SEQ "+label+" \\* ARABIC", number)
    title = title.replace("projected seconds", "projected\u00a0seconds")
    p.add_run(". "+title+("" if title.endswith((".", "?", "!")) else ".")).bold = True
    p.paragraph_format.keep_together = True


def figure(doc, pdf, num, page, top, bottom, title, note):
    target = WORK / f"figure-{num}"
    poppler = Path(sys.executable).parents[2]/"bin/override/pdftoppm"
    exe = str(poppler) if poppler.is_file() else shutil.which("pdftoppm")
    # Crop the full graphic only, excluding the source heading and caption.
    cmd = [exe, "-png", "-singlefile", "-f", page, "-l", page, "-r", 360,
           "-x", 52*5, "-y", round(top*5), "-W", 508*5, "-H", round((bottom-top)*5),
           pdf, target]
    env = dict(os.environ, XDG_CACHE_HOME=str(WORK.resolve()))
    config = Path("/opt/homebrew/etc/fonts/fonts.conf")
    if config.exists():
        env.setdefault("FONTCONFIG_FILE", str(config))
    subprocess.run(list(map(str, cmd)), check=True, env=env, timeout=30)
    p = doc.add_paragraph(style="Figure")
    p.alignment = CENTER
    image = p.add_run().add_picture(str(target)+".png", width=Inches(6.36))
    image._inline.docPr.set("descr", title+". "+note)
    cap = doc.add_paragraph(style="Caption")
    caption(cap, "Figure", num, title)
    prose(cap, " " + note)


def table(doc, title, headings, rows):
    cap = doc.add_paragraph(style="Caption")
    caption(cap, "Table", len(doc.tables)+1, title)
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.space_after = Pt(4)
    tbl = doc.add_table(rows=1+len(rows), cols=len(headings))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    widths = {4: [2.3, 1.4, 1.4, 1.4], 5: [1.34, 1.28, .89, 1.35, 1.64]}[len(headings)]
    for column, length in zip(tbl.columns, widths, strict=True):
        column.width = Inches(length)
    borders = node("w:tblBorders")
    for k in ("top", "bottom", "insideH"):
        borders.append(node("w:"+k, val="single", sz="5", color="C8D3DA"))
    tbl._tbl.tblPr.append(borders)
    for i, values in enumerate([headings, *rows]):
        props = tbl.rows[i]._tr.get_or_add_trPr()
        props.append(node("w:cantSplit"))
        if not i:
            props.append(node("w:tblHeader"))
        for j, (cell, value) in enumerate(zip(tbl.rows[i].cells, values, strict=True)):
            cell.width = Inches(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.style = "Cell"
            if j and not (len(headings) == 5 and j == 4):
                p.alignment = RIGHT
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(str(value))
            if not i:
                cell._tc.get_or_add_tcPr().append(node("w:shd", fill="E8EFF4"))
                run.bold = True
                run.font.color.rgb = RGBColor.from_string(BLUE)


def declarations(doc, author, ai):
    doc.add_heading("Data availability", 1)
    p = doc.add_paragraph()
    p.add_run("The analysis code and supporting records are available in the ")
    link(p, "project repository", URL)
    datasets = [n for n, (_, key) in enumerate(paper.REFS, 1) if "10.24432/" in key]
    if len(datasets) != 3 or datasets[-1] - datasets[0] != 2:
        raise ValueError("Expected three consecutive UCI dataset entries in the references")
    prose(p, f". The public handwriting datasets are cited in [{datasets[0]}–{datasets[-1]}].")
    doc.add_heading("Author contributions", 1)
    doc.add_paragraph(author+" conceived the study and directed the research.")
    doc.add_heading("Funding", 1)
    doc.add_paragraph("This research received no funding.")
    doc.add_heading("Declaration of competing interests", 1)
    doc.add_paragraph("The author declares no competing interests.")
    doc.add_heading("Declaration of generative AI use", 1)
    if "Codex" not in ai or "Gemini" not in ai:
        ai = ("Codex assisted with test design, programming, analysis and drafting. "
              "Gemini reviewed the manuscript and challenged the comparisons. "
              "No human reader study was conducted.")
    prose(doc.add_paragraph(), ai)
    doc.add_heading("References", 1)
    for i, (citation, _) in enumerate(paper.REFS, 1):
        p = doc.add_paragraph(style="Bibliography")
        fmt = p.paragraph_format
        fmt.left_indent, fmt.first_line_indent = Pt(25), Pt(-25)
        fmt.tab_stops.add_tab_stop(Pt(25))
        fmt.keep_together = True
        fmt.keep_with_next = i == 1
        p.add_run(f"[{i}]\t")
        p.add_run(citation+" ")
        link(p, doi(i), doi(i))


def build(author, draft):
    records, pdf, keywords = collect(draft)
    doc = setup(author, keywords)
    abstract = ai_section = False
    ai = []
    for i, (kind, *values) in enumerate(records):
        if kind == "figure":
            figure(doc, pdf, *values)
            continue
        if kind == "table":
            table(doc, *values)
            continue
        text, = values
        if text.startswith("#"):
            title = " ".join(text[1:].split())
            if abstract:
                p = doc.add_paragraph(style="Keywords")
                p.add_run("Keywords. ").bold = True
                p.add_run(", ".join(keywords))
            abstract = title == "Abstract"
            ai_section = bool(re.search(r"automated assistance|generative AI|AI assistance", title, re.I))
            if not ai_section:
                doc.add_heading(title, 1 if abstract or re.match(r"^\d+\s", title) else 2)
        elif ai_section:
            ai.append(text)
        elif text.startswith("~"):
            prose(doc.add_paragraph(style="Table note"), text[1:])
        elif text.startswith("="):
            if text.startswith("=≤"):
                continue
            s = text[1:]
            nxt = records[i+1][1] if i+1 < len(records) and records[i+1][0] == "text" else ""
            if nxt.startswith("=≤"):
                s += " "+nxt[1:]
            p = doc.add_paragraph(style="Display")
            p.alignment = CENTER
            if s.startswith("python"):
                run = p.add_run(s)
                run.font.name, run.font.size = "Courier New", Pt(11)
            else:
                equation(p, s)
            p.paragraph_format.keep_with_next = nxt.startswith("=")
        else:
            p = doc.add_paragraph()
            prose(p, text)
            if i+1 < len(records) and records[i+1][0] == "text" and records[i+1][1].startswith("="):
                p.paragraph_format.keep_with_next = True
    declarations(doc, author, " ".join(ai))
    figures = [r[1] for r in records if r[0] == "figure"]
    if figures != list(range(1, len(doc.inline_shapes)+1)) or len(figures) < 5 or len(doc.tables) != 3:
        raise ValueError("Missing or duplicated figure or unexpected table count")
    if not draft:
        sections = [int(m[1]) for p in doc.paragraphs
                    if p.style.name == "Heading 1" and (m := re.match(r"^(\d+)\s", p.text))]
        if sections != list(range(1, sections[-1]+1)):
            raise ValueError(("Missing or duplicated section", sections))
        headings = [p.text for p in doc.paragraphs if p.style.name.startswith("Heading")]
        if len(set(headings)) != len(headings):
            raise ValueError("Repeated heading")
    DEST.parent.mkdir(exist_ok=True, parents=True)
    doc.save(DEST)
    with ZipFile(DEST) as z:
        xml = etree.fromstring(z.read("word/document.xml"))
        urls = {r.get("Target") for r in etree.fromstring(z.read("word/_rels/document.xml.rels"))}
        if not {URL, *(doi(j+1) for j in range(len(paper.REFS)))} <= urls:
            raise ValueError("External link missing")
        print(len(doc.paragraphs), "paragraphs,", len(xml.findall(".//"+qn("m:oMath"))),
              "native equations,", len(paper.REFS), "DOIs,", len(figures), "figures and 3 native tables")
    print(DEST, sha256(DEST.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--author", required=True, help="Confirmed sole author for private copy")
    parser.add_argument("--draft", action="store_true", help="Use the freshly rendered source for crops")
    opts = parser.parse_args()
    build(opts.author, opts.draft)
