"""Build the PDF of the working draft from its Markdown source.

Usage:  python3 docs/build_pdf.py            (from the repository root, or from docs/)
Needs:  pip install reportlab

Supports the Markdown subset used by the draft: headings, paragraphs, bullet and numbered lists,
pipe tables, fenced code blocks (a mermaid block is rendered as a list of its arrows), bold, italic,
inline code and links.
"""
import os
import re
import sys

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (LongTable, Paragraph, Preformatted, SimpleDocTemplate, Spacer, TableStyle)
except ImportError:
    sys.exit("reportlab is missing: run  pip install reportlab")

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "SYMBOLIC_MATH_LAB_WORKING_DRAFT.md")
DST = os.path.join(HERE, "SYMBOLIC_MATH_LAB_WORKING_DRAFT.pdf")

# ---- fonts: a Unicode family if one is installed, otherwise the built-in ones
FAMILIES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\ariali.ttf", r"C:\Windows\Fonts\consola.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf", "/Library/Fonts/Arial Italic.ttf", "/System/Library/Fonts/Menlo.ttc"),
]
BODY, BOLD, ITAL, MONO = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Courier"
for fam in FAMILIES:
    if all(os.path.exists(p) for p in fam):
        try:
            for name, path in zip(("DocBody", "DocBold", "DocItal", "DocMono"), fam):
                pdfmetrics.registerFont(TTFont(name, path))
            pdfmetrics.registerFontFamily("DocBody", normal="DocBody", bold="DocBold", italic="DocItal", boldItalic="DocBold")
            BODY, BOLD, ITAL, MONO = "DocBody", "DocBold", "DocItal", "DocMono"
            break
        except Exception:
            pass

INK, MUTED, LINE, ACCENT, SHADE = colors.HexColor("#16242b"), colors.HexColor("#5b6b73"), colors.HexColor("#c9d1d6"), colors.HexColor("#0b6e8a"), colors.HexColor("#eef2f4")
S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=19, leading=24, textColor=INK, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=13.5, leading=17, textColor=ACCENT, spaceBefore=14, spaceAfter=6, keepWithNext=1),
    "h3": ParagraphStyle("h3", fontName=BOLD, fontSize=11, leading=14, textColor=INK, spaceBefore=9, spaceAfter=4, keepWithNext=1),
    "p": ParagraphStyle("p", fontName=BODY, fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=6, alignment=TA_LEFT),
    "li": ParagraphStyle("li", fontName=BODY, fontSize=9.5, leading=13.5, textColor=INK, leftIndent=14, bulletIndent=3, spaceAfter=2.5),
    "cell": ParagraphStyle("cell", fontName=BODY, fontSize=8.3, leading=10.8, textColor=INK),
    "head": ParagraphStyle("head", fontName=BOLD, fontSize=8.3, leading=10.8, textColor=INK),
    "code": ParagraphStyle("code", fontName=MONO, fontSize=7.8, leading=10.2, textColor=INK, backColor=SHADE, borderPadding=5, spaceBefore=3, spaceAfter=9, leftIndent=4),
}


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(t):
    """Markdown inline markup -> ReportLab paragraph markup."""
    parts = re.split(r"(`[^`]*`)", t)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            out.append('<font face="%s" size="%.1f">%s</font>' % (MONO, 8.4, esc(part[1:-1])))
            continue
        s = esc(part)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<link href="\2" color="#0b6e8a">\1</link>', s)
        s = re.sub(r"(?<![\w\"=/])(https?://[^\s<)]+[^\s<).,;])", r'<link href="\1" color="#0b6e8a">\1</link>', s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<i>\1</i>", s)
        out.append(s)
    return "".join(out)


def table(rows, width):
    head, body = rows[0], rows[1:]
    ncol = len(head)
    weight = [max([len(r[c]) if c < len(r) else 0 for r in rows] + [4]) for c in range(ncol)]
    weight = [min(max(w, 9), 60) ** 0.75 for w in weight]
    widths = [width * w / sum(weight) for w in weight]
    data = [[Paragraph(inline(c), S["head"]) for c in head]] + [[Paragraph(inline(r[c] if c < len(r) else ""), S["cell"]) for c in range(ncol)] for r in body]
    t = LongTable(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), SHADE), ("LINEBELOW", (0, 0), (-1, 0), 0.8, MUTED), ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def mermaid(lines):
    labels, arrows = {}, []
    for ln in lines:
        m = re.match(r"\s*(\w+)(?:\[([^\]]*)\])?\s*-->\s*(\w+)(?:\[([^\]]*)\])?", ln)
        if not m:
            continue
        a, la, b, lb = m.groups()
        if la:
            labels[a] = la
        if lb:
            labels[b] = lb
        arrows.append((a, b))
    return ["%s  ->  %s" % (labels.get(a, a), labels.get(b, b)) for a, b in arrows]


def build():
    lines = open(SRC, encoding="utf-8").read().split("\n")
    doc = SimpleDocTemplate(DST, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title="Symbolic Math Lab: Scientific and Engineering Working Draft", author="Rigene Project")
    width, story, i, para, version = doc.width, [], 0, [], ""

    def flush():
        if para:
            story.append(Paragraph(inline(" ".join(para)), S["p"]))
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush()
            lang, block = ln[3:].strip(), []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            if lang == "mermaid":
                story.append(Paragraph("Data and control flow (rendered as a diagram in the Markdown version):", S["p"]))
                block = mermaid(block)
            story.append(Preformatted("\n".join(block), S["code"]))
        elif ln.startswith("# "):
            flush()
            story.append(Paragraph(inline(ln[2:]), S["title"]))
        elif ln.startswith("## "):
            flush()
            story.append(Paragraph(inline(ln[3:]), S["h2"]))
        elif ln.startswith("### "):
            flush()
            story.append(Paragraph(inline(ln[4:]), S["h3"]))
        elif ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", lines[i].strip()[1:-1])]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            story.append(table(rows, width))
            story.append(Spacer(1, 8))
            continue
        elif re.match(r"^\s*[-*] ", ln):
            flush()
            story.append(Paragraph(inline(re.sub(r"^\s*[-*] ", "", ln)), S["li"], bulletText="\u2022"))
        elif re.match(r"^\d+\. ", ln):
            flush()
            n, txt = ln.split(". ", 1)
            story.append(Paragraph(inline(txt), S["li"], bulletText=n + "."))
        elif not ln.strip():
            flush()
        else:
            if ln.startswith("**Version"):
                version = re.sub(r"\*", "", ln)
            para.append(ln.strip())
        i += 1
    flush()

    def page(canvas, d):
        canvas.saveState()
        canvas.setFont(BODY, 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(20 * mm, 11 * mm, "Symbolic Math Lab working draft · " + version.split("·")[0].strip())
        canvas.drawRightString(A4[0] - 20 * mm, 11 * mm, "Page %d" % d.page)
        canvas.restoreState()

    doc.build(story, onFirstPage=page, onLaterPages=page)
    print("written", DST)


if __name__ == "__main__":
    build()
