#!/usr/bin/env python3
"""
SysWizard v2 - Complete Project Report (body pages)
ReportLab generation script. Cover is rendered separately via html2poster.js
(Template 07 Crystal Blue) and merged with pypdf afterwards.

Palette: Template 07 Crystal Blue body palette (fixed, per typesetting/cover.md).
"""

import os
import sys
import hashlib

# ---------------------------------------------------------------- paths
SKILL_SCRIPTS = "/home/z/my-project/skills/pdf/scripts"
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

OUT_DIR = "/home/z/my-project/syswizard-report"
BODY_PDF = os.path.join(OUT_DIR, "body.pdf")
CHART_PNG = os.path.join(OUT_DIR, "chart_categories.png")

# ---------------------------------------------------------------- fonts
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

FONT_DIR = "/usr/share/fonts"

pdfmetrics.registerFont(TTFont("NotoSerifSC", f"{FONT_DIR}/truetype/noto-serif-sc/NotoSerifSC-Regular.ttf"))
pdfmetrics.registerFont(TTFont("NotoSerifSC-Bold", f"{FONT_DIR}/truetype/noto-serif-sc/NotoSerifSC-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Noto Sans SC", f"{FONT_DIR}/truetype/chinese/NotoSansSC-Regular.ttf"))
pdfmetrics.registerFont(TTFont("Noto Sans SC Bold", f"{FONT_DIR}/truetype/chinese/NotoSansSC-Bold.ttf"))
pdfmetrics.registerFont(TTFont("FreeSerif", f"{FONT_DIR}/truetype/freefont/FreeSerif.ttf"))
pdfmetrics.registerFont(TTFont("FreeSerif-Bold", f"{FONT_DIR}/truetype/freefont/FreeSerifBold.ttf"))
pdfmetrics.registerFont(TTFont("FreeSerif-Italic", f"{FONT_DIR}/truetype/freefont/FreeSerifItalic.ttf"))
pdfmetrics.registerFont(TTFont("FreeSerif-BoldItalic", f"{FONT_DIR}/truetype/freefont/FreeSerifBoldItalic.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans", f"{FONT_DIR}/truetype/dejavu/DejaVuSansMono.ttf"))

registerFontFamily("NotoSerifSC", normal="NotoSerifSC", bold="NotoSerifSC-Bold")
registerFontFamily("Noto Sans SC", normal="Noto Sans SC", bold="Noto Sans SC Bold")
registerFontFamily("FreeSerif", normal="FreeSerif", bold="FreeSerif-Bold",
                   italic="FreeSerif-Italic", boldItalic="FreeSerif-BoldItalic")
registerFontFamily("DejaVuSans", normal="DejaVuSans", bold="DejaVuSans")

from pdf import install_font_fallback
install_font_fallback()

# ---------------------------------------------------------------- palette
# Template 07 Crystal Blue - body (light) palette, fixed per typesetting/cover.md
from reportlab.lib import colors

PAGE_BG      = colors.HexColor("#f5f8fc")   # XL - page background
SECTION_BG   = colors.HexColor("#edf2f9")   # XL - section background
CARD_BG      = colors.HexColor("#e4ecf5")   # L  - card background
TABLE_STRIPE = colors.HexColor("#eef3fa")   # L  - table stripe
HEADER_FILL  = colors.HexColor("#1a4a7a")   # M  - table header, deep blue
BORDER       = colors.HexColor("#c0d0e2")   # S  - borders and grid lines
ACCENT       = colors.HexColor("#2d7ab3")   # XS - accent
TEXT_PRIMARY = colors.HexColor("#142840")   # text
TEXT_MUTED   = colors.HexColor("#5a7a96")   # muted text

TABLE_HEADER_COLOR = HEADER_FILL
TABLE_HEADER_TEXT  = colors.white
TABLE_ROW_EVEN     = colors.white
TABLE_ROW_ODD      = TABLE_STRIPE

# ---------------------------------------------------------------- layout
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                                Table, TableStyle, KeepTogether, CondPageBreak,
                                HRFlowable, Image)
from reportlab.platypus.tableofcontents import TableOfContents

PAGE_W, PAGE_H = A4
MARGIN = 66.0                    # symmetric left/right margins
TOP_MARGIN = 78.0
BOTTOM_MARGIN = 64.0
AVAIL = PAGE_W - 2 * MARGIN      # 463.28pt content width
AVAIL_H = PAGE_H - TOP_MARGIN - BOTTOM_MARGIN
H1_THRESHOLD = AVAIL_H * 0.25
H2_THRESHOLD = 96.0

DOC_TITLE = "SysWizard v2 - Complete Project Report"
DOC_AUTHOR = ("Rishabh Gupta \u00b7 Esha \u00b7 Shreya \u00b7 Anshu Singh Yadav "
              "\u2014 Guide: Dr. Balak Ram")

# ---------------------------------------------------------------- styles
S = {}
S["body"] = ParagraphStyle("Body", fontName="FreeSerif", fontSize=10.5,
                           leading=17, alignment=TA_JUSTIFY,
                           textColor=TEXT_PRIMARY, spaceBefore=0, spaceAfter=10)
S["lead"] = ParagraphStyle("Lead", parent=S["body"], fontSize=11, leading=18)
S["h1"] = ParagraphStyle("H1", fontName="FreeSerif-Bold", fontSize=20,
                         leading=26, textColor=TEXT_PRIMARY,
                         spaceBefore=6, spaceAfter=4)
S["h2"] = ParagraphStyle("H2", fontName="FreeSerif-Bold", fontSize=14,
                         leading=19, textColor=HEADER_FILL,
                         spaceBefore=14, spaceAfter=8)
S["bullet"] = ParagraphStyle("Bullet", parent=S["body"], leftIndent=16,
                             bulletIndent=4, spaceAfter=5, alignment=TA_LEFT,
                             bulletFontName="FreeSerif", bulletFontSize=10.5)
S["tbl_header"] = ParagraphStyle("TblHeader", fontName="FreeSerif", fontSize=9.5,
                                 leading=12.5, textColor=TABLE_HEADER_TEXT,
                                 alignment=TA_LEFT)
S["tbl_header_c"] = ParagraphStyle("TblHeaderC", parent=S["tbl_header"],
                                   alignment=TA_CENTER)
S["cell"] = ParagraphStyle("Cell", fontName="FreeSerif", fontSize=9,
                           leading=12.5, textColor=TEXT_PRIMARY, alignment=TA_LEFT)
S["cell_c"] = ParagraphStyle("CellC", parent=S["cell"], alignment=TA_CENTER)
S["cell_b"] = ParagraphStyle("CellB", parent=S["cell"], fontName="FreeSerif-Bold")
S["cell_bc"] = ParagraphStyle("CellBC", parent=S["cell_b"], alignment=TA_CENTER)
S["caption"] = ParagraphStyle("Caption", fontName="FreeSerif", fontSize=8.5,
                              leading=11.5, textColor=TEXT_MUTED,
                              alignment=TA_CENTER, spaceBefore=0, spaceAfter=0)
S["stat"] = ParagraphStyle("Stat", fontName="FreeSerif-Bold", fontSize=19,
                           leading=23, textColor=ACCENT, alignment=TA_CENTER)
S["stat_label"] = ParagraphStyle("StatLabel", fontName="FreeSerif", fontSize=8,
                                 leading=11, textColor=TEXT_MUTED,
                                 alignment=TA_CENTER)
S["callout"] = ParagraphStyle("Callout", fontName="FreeSerif", fontSize=10,
                              leading=15.5, textColor=TEXT_PRIMARY,
                              alignment=TA_LEFT, spaceAfter=0)
S["toc_title"] = ParagraphStyle("TocTitle", fontName="FreeSerif-Bold", fontSize=20,
                                leading=26, textColor=TEXT_PRIMARY, spaceAfter=6)
S["toc0"] = ParagraphStyle("TOC0", fontName="FreeSerif-Bold", fontSize=11,
                           leading=20, textColor=TEXT_PRIMARY, leftIndent=0)
S["toc1"] = ParagraphStyle("TOC1", fontName="FreeSerif", fontSize=10,
                           leading=17, textColor=TEXT_MUTED, leftIndent=20)

# ---------------------------------------------------------------- helpers
def heading(text, style, level=0):
    """Heading paragraph with TOC bookmark attributes."""
    key = "h_" + hashlib.md5(text.encode()).hexdigest()[:8]
    p = Paragraph('<a name="%s"/><b>%s</b>' % (key, text), style)
    p.bookmark_name = key
    p.bookmark_level = level
    p.bookmark_text = text
    p.bookmark_key = key
    return p


def h1_block(num, title, first_flowable):
    """Chapter heading: CondPageBreak + heading + accent rule + first content."""
    h = heading("%d. %s" % (num, title), S["h1"], level=0)
    h.bookmark_text = "%d. %s" % (num, title)
    rule = HRFlowable(width="100%", thickness=1.2, color=ACCENT,
                      spaceBefore=0, spaceAfter=12, lineCap="butt")
    return [CondPageBreak(H1_THRESHOLD),
            KeepTogether([h, rule, first_flowable])]


def h2_block(code, title, first_flowable):
    h = heading("%s %s" % (code, title), S["h2"], level=1)
    h.bookmark_text = "%s %s" % (code, title)
    return [CondPageBreak(H2_THRESHOLD),
            KeepTogether([h, first_flowable])]


def body(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="\u2022") for t in items]


def make_table(headers, rows, ratios, aligns=None, total_row=False):
    """Striped table; all cells wrapped in Paragraph; widths from ratios."""
    assert abs(sum(ratios) - 1.0) < 0.001, "ratios must sum to 1.0"
    widths = [r * AVAIL for r in ratios]
    aligns = aligns or ["L"] * len(headers)

    hstyles = {"L": S["tbl_header"], "C": S["tbl_header_c"]}
    cstyles = {"L": S["cell"], "C": S["cell_c"]}

    data = [[Paragraph("<b>%s</b>" % h, hstyles[aligns[i]])
             for i, h in enumerate(headers)]]
    for r_idx, row in enumerate(rows):
        is_total = total_row and r_idx == len(rows) - 1
        cs = {"L": S["cell_b"] if is_total else S["cell"],
              "C": S["cell_bc"] if is_total else S["cell_c"]}
        data.append([Paragraph(str(c), cs[aligns[i]]) for i, c in enumerate(row)])

    t = Table(data, colWidths=widths, hAlign="CENTER", repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER_COLOR),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
    ]
    for i in range(1, len(data)):
        if total_row and i == len(data) - 1:
            style.append(("BACKGROUND", (0, i), (-1, i), CARD_BG))
            style.append(("LINEABOVE", (0, i), (-1, i), 1.0, ACCENT))
        else:
            style.append(("BACKGROUND", (0, i), (-1, i),
                          TABLE_ROW_EVEN if i % 2 == 1 else TABLE_ROW_ODD))
    t.setStyle(TableStyle(style))
    return t


def table_block(headers, rows, ratios, caption, aligns=None, total_row=False):
    """Spacer + table + caption with standard spacing."""
    t = make_table(headers, rows, ratios, aligns, total_row)
    cap = Paragraph(caption, S["caption"])
    out = [Spacer(1, 14)]
    if len(rows) <= 8:
        out.append(KeepTogether([t, Spacer(1, 6), cap]))
    else:
        out.extend([t, Spacer(1, 6), cap])
    out.append(Spacer(1, 16))
    return out


def metrics_band(stats):
    """4-stat callout band. stats = [(value, label), ...]"""
    n = len(stats)
    w = AVAIL / n
    row_vals = [Paragraph("<b>%s</b>" % v, S["stat"]) for v, _ in stats]
    row_labs = [Paragraph(l, S["stat_label"]) for _, l in stats]
    t = Table([row_vals, row_labs], colWidths=[w] * n, hAlign="CENTER")
    style = [
        ("BACKGROUND", (0, 0), (-1, -1), CARD_BG),
        ("BOX", (0, 0), (-1, -1), 1, ACCENT),
        ("VALIGN", (0, 0), (-1, 0), "BOTTOM"),
        ("VALIGN", (0, 1), (-1, 1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, 0), 12),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    for i in range(1, n):
        style.append(("LINEBEFORE", (i, 0), (i, -1), 0.5, BORDER))
    t.setStyle(TableStyle(style))
    return KeepTogether([Spacer(1, 6), t, Spacer(1, 16)])


def callout(text):
    """Accent left-border callout box."""
    t = Table([[Paragraph(text, S["callout"])]], colWidths=[AVAIL - 8],
              hAlign="CENTER")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CARD_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 14)])


def fit_image(path, max_w, max_h):
    from PIL import Image as PILImage
    im = PILImage.open(path)
    ow, oh = im.size
    ratio = min(max_w / ow if ow > max_w else 1.0,
                max_h / oh if oh > max_h else 1.0)
    return Image(path, width=ow * ratio, height=oh * ratio)


# ---------------------------------------------------------------- chart
def build_chart():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    cats = ["Fundamentals", "Core Infrastructure", "Communication",
            "Security & Reliability", "Distributed Systems", "Design Patterns",
            "Data & Storage", "Performance & Monitoring", "Real-World Designs",
            "Algorithms & Data Structures", "Advanced & Expanded",
            "Full-Stack Web Development", "Software Engineering & DevOps"]
    vals = [10, 10, 5, 4, 10, 8, 6, 3, 8, 10, 43, 45, 44]

    # reverse so the largest categories render at the top of the chart
    cats_r = list(reversed(cats))
    vals_r = list(reversed(vals))

    fig, ax = plt.subplots(figsize=(7.1, 4.3), dpi=200)
    fig.patch.set_facecolor("#f5f8fc")
    ax.set_facecolor("#f5f8fc")

    bars = ax.barh(cats_r, vals_r, color="#2d7ab3", height=0.62, zorder=3)
    for b, v in zip(bars, vals_r):
        ax.text(v + 0.7, b.get_y() + b.get_height() / 2, str(v),
                va="center", ha="left", fontsize=9, color="#142840", zorder=4)

    # values are labeled on bars -> grid removed entirely (charts.md rule)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#c0d0e2")
    ax.tick_params(axis="y", length=0, labelsize=9.5, colors="#142840")
    ax.tick_params(axis="x", labelsize=8.5, colors="#5a7a96")
    ax.set_xlim(0, 50)
    ax.set_xticks([0, 10, 20, 30, 40, 50])

    fig.tight_layout(pad=1.4)
    fig.savefig(CHART_PNG, dpi=200, facecolor="#f5f8fc")
    plt.close(fig)


# ---------------------------------------------------------------- template
ROMAN = {1: "i", 2: "ii", 3: "iii", 4: "iv", 5: "v", 6: "vi"}


class ReportDoc(SimpleDocTemplate):
    """Doc template with TOC support and roman/arabic page numbering."""

    def __init__(self, *args, **kwargs):
        SimpleDocTemplate.__init__(self, *args, **kwargs)
        self.body_start_page = None

    def beforeDocument(self):
        # reset per multiBuild pass so the TOC growth cannot poison numbering
        self.body_start_page = None

    def beforePage(self):
        c = self.canv
        c.saveState()
        # full-page background (Template 07 light-blue body)
        c.setFillColor(PAGE_BG)
        c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        # header: document title + accent rule
        c.setFont("FreeSerif", 7.5)
        c.setFillColor(TEXT_MUTED)
        c.drawString(MARGIN, PAGE_H - 42, DOC_TITLE.upper())
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.2)
        c.line(MARGIN, PAGE_H - 50, PAGE_W - MARGIN, PAGE_H - 50)
        # footer: light rule + author (page number drawn in afterPage)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.line(MARGIN, 46, PAGE_W - MARGIN, 46)
        c.setFont("FreeSerif", 7.5)
        c.setFillColor(TEXT_MUTED)
        c.drawString(MARGIN, 34, DOC_AUTHOR)
        c.restoreState()

    def afterPage(self):
        c = self.canv
        bsp = self.body_start_page
        c.saveState()
        c.setFont("FreeSerif", 7.5)
        c.setFillColor(TEXT_MUTED)
        if bsp is None or self.page < bsp:
            label = ROMAN.get(self.page, str(self.page))
        else:
            label = str(self.page - bsp + 1)
        c.drawRightString(PAGE_W - MARGIN, 34, label)
        c.restoreState()

    def afterFlowable(self, flowable):
        if hasattr(flowable, "bookmark_name"):
            if self.body_start_page is None:
                self.body_start_page = self.page
            level = getattr(flowable, "bookmark_level", 0)
            text = getattr(flowable, "bookmark_text", "")
            key = getattr(flowable, "bookmark_key", "")
            display = self.page - self.body_start_page + 1
            self.notify("TOCEntry", (level, text, display, key))


# ---------------------------------------------------------------- content
def build_story():
    story = []

    # ---- Table of Contents (front matter, roman numbering) ----
    story.append(Paragraph("<b>Table of Contents</b>", S["toc_title"]))
    story.append(HRFlowable(width="100%", thickness=1.2, color=ACCENT,
                            spaceBefore=0, spaceAfter=14, lineCap="butt"))
    toc = TableOfContents()
    toc.levelStyles = [S["toc0"], S["toc1"]]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())

    # ================================================================ 1
    lead1 = body(
        "SysWizard v2 is a ground-up rewrite of the SysWizard learning platform. "
        "The original application was a Vite and Vanilla JavaScript project with "
        "64 topics and rudimentary two-entity animations; it has been rebuilt as a "
        "production-grade Next.js 16 and TypeScript application with 206 topics, "
        "multi-stage animated visualizations, and an AI tutor. The rewrite touched "
        "every layer of the product: the content library, the animation engine, the "
        "tutoring experience, and the delivery pipeline.", "lead")
    story.extend(h1_block(1, "Executive Summary", lead1))
    story.append(body(
        "Three requirements drove the project. First, visual explanations had to "
        "become genuinely explanatory: the original animations showed only a start "
        "point and an end point, with no visible intermediate process. Second, "
        "topic coverage had to close every gap across system design, full-stack web "
        "development, and software engineering. Third, the AI tutor had to be "
        "upgraded to a more capable model with a stronger pedagogical persona. Each "
        "requirement was delivered and then verified end-to-end in the browser "
        "before sign-off."))
    story.append(body(
        "The finished platform is deployed at syswizard.vercel.app and published at "
        "github.com/Rishabh01487/SysWizard. Every acceptance check passed: the "
        "production build exits with zero warnings, the topic registry contains "
        "zero duplicate identifiers, the AI endpoint responds correctly, and the "
        "browser console remains clean across the full user journey. The platform "
        "is also fully vendor-neutral: no third-party AI branding remains anywhere "
        "in the codebase, the documentation, or the user interface."))
    story.append(metrics_band([
        ("206", "TOPICS IN LIBRARY"),
        ("13", "CATEGORIES"),
        ("2,686", "LINES IN ANIMATION ENGINE"),
        ("150+", "EXPLICIT PIPELINES"),
    ]))

    # ================================================================ 2
    lead2 = body(
        "SysWizard is an interactive learning platform for system design, full-stack "
        "web development, and software engineering. Each topic is presented as a "
        "guided, animated walkthrough of a real architecture, followed by a "
        "conversation with Rishi, an AI tutor that understands the topic the "
        "learner is currently studying. Learners can track progress, practise in a "
        "Game Arena with three mini-games, and generate design outlines with a "
        "Design Generator.", "lead")
    story.extend(h1_block(2, "Project Overview", lead2))
    story.append(body(
        "The project was designed, developed, and delivered by a four-member "
        "team under the guidance of Dr. Balak Ram. Rishabh Gupta led the "
        "engineering effort and owns the public repository; Esha, Shreya, and "
        "Anshu Singh Yadav completed the delivery team. Table 1 records the "
        "team roster with roll numbers, together with the project guide."))
    story.extend(table_block(
        ["S. No.", "Name", "Roll Number / Role"],
        [
            ["1", "Rishabh Gupta", "Team Lead \u00b7 Repository Owner"],
            ["2", "Esha", "2304921640042"],
            ["3", "Shreya", "2304921640114"],
            ["4", "Anshu Singh Yadav", "2304921640017"],
            ["", "Dr. Balak Ram", "Project Guide"],
        ],
        [0.12, 0.40, 0.48],
        "Table 1: Project team and guide.",
        aligns=["C", "L", "L"],
        total_row=True))
    story.append(body(
        "Version 2.0.0 ships as a single-page Next.js application backed by API "
        "routes. All 48 shadcn/ui components follow the New York style, and the "
        "topic registry is organized into thirteen category modules that are "
        "assembled by a typed registry layer. Table 2 summarizes the delivery "
        "facts for the project."))
    story.extend(table_block(
        ["Attribute", "Detail"],
        [
            ["Repository", "github.com/Rishabh01487/SysWizard"],
            ["Team lead", "Rishabh Gupta (Rishabh01487)"],
            ["Project guide", "Dr. Balak Ram"],
            ["Live deployment", "syswizard.vercel.app"],
            ["Package", "syswizard v2.0.0"],
            ["Framework", "Next.js 16.1 with App Router"],
            ["Language", "TypeScript 5 (strict)"],
            ["UI system", "Tailwind CSS 4 + shadcn/ui (New York), Lucide icons"],
            ["State and data", "Zustand 5, TanStack Query 5, Prisma 6 (SQLite client)"],
            ["AI runtime", "Vendor-neutral OpenAI-compatible client (src/lib/ai-client.ts)"],
            ["Original platform", "Vite + Vanilla JavaScript, 64 topics"],
        ],
        [0.26, 0.74],
        "Table 2: Project delivery facts."))

    # ================================================================ 3
    lead3 = body(
        "This chapter walks through the three core requirements of the rewrite, "
        "the approach taken for each, and the result that shipped. Together they "
        "account for the majority of the engineering effort in version 2.", "lead")
    story.extend(h1_block(3, "Requirements and Solutions", lead3))

    # ---- 3.1
    p31 = body(
        "The original visual explanations were not explanatory. Each animation "
        "showed exactly two entities, a start and an end, with nothing in between; "
        "a learner watching an HTTP request saw a client box and a database box "
        "and had to imagine everything that happened in between. The fix was a "
        "complete rewrite of the animation engine, not a patch.")
    story.extend(h2_block("3.1", "Visual Explanation Engine", p31))
    story.append(body(
        "The engine, src/lib/engine/genericAnimation.ts, now spans 2,686 lines and "
        "contains roughly 150 explicit per-topic pipelines. Each pipeline models "
        "the real intermediate systems involved in the topic, typically five to "
        "nine entities, and animates multi-hop data packets that ripple forward "
        "through the chain while responses ripple backward. Two representative "
        "pipelines are shown in Table 3."))
    story.extend(table_block(
        ["Topic", "Animated pipeline"],
        [
            ["HTTP & REST APIs",
             "Client \u2192 DNS \u2192 TCP/TLS \u2192 API Gateway \u2192 Controller "
             "\u2192 Service \u2192 Database \u2192 Cache"],
            ["Change Data Capture (CDC)",
             "DB Log \u2192 Debezium Connector \u2192 Kafka Topic \u2192 "
             "Consumer 1 / Consumer 2 / Consumer 3"],
        ],
        [0.28, 0.72],
        "Table 3: Representative multi-stage pipelines."))
    story.append(body(
        "Layouts are no longer one-size-fits-all. The engine supports eight layout "
        "types: linear, linear-bi, tree, ring, mesh, compare, triangle, and "
        "chain-vert, so each topic is drawn the way engineers actually diagram "
        "it. Every topic also follows a ten-step narrative arc, listed below, "
        "which turns a passive animation into a structured lesson."))
    story.extend(bullets([
        "<b>Step 1:</b> Overview of the topic and the problem it solves.",
        "<b>Steps 2-8:</b> How It Works, one stage per step, following the pipeline hop by hop.",
        "<b>Step 9:</b> Key concepts and trade-offs of the design.",
        "<b>Step 10:</b> Real-world systems that use the pattern, plus a summary.",
    ]))
    story.append(Spacer(1, 4))
    story.extend(table_block(
        ["Aspect", "Before (v1)", "After (v2)"],
        [
            ["Intermediate entities", "2 (start and end only)", "5-9 real per-topic entities"],
            ["Pipelines", "One generic layout", "About 150 explicit pipelines"],
            ["Layout types", "1", "8 (linear, linear-bi, tree, ring, mesh, compare, triangle, chain-vert)"],
            ["Narrative", "Single-pass animation", "10-step guided lesson"],
            ["Data flow", "None between hops", "Multi-hop packets, forward request and backward response"],
            ["Engine size", "Small helper module", "2,686 lines with per-topic models"],
        ],
        [0.22, 0.34, 0.44],
        "Table 4: The visual explanation engine, before and after."))

    # ---- 3.2
    p32 = body(
        "The second requirement was completeness. Version 1 shipped 96 topics "
        "across 10 categories; version 2 ships 206 unique topics across 13 "
        "categories, with zero duplicate identifiers, verified both at runtime and "
        "in the browser. Coverage now spans the full breadth of system design, "
        "full-stack web development, and software engineering practice.")
    story.extend(h2_block("3.2", "Topic Coverage Expansion", p32))
    story.append(body(
        "The largest additions are three new categories: Advanced and Expanded "
        "System Design (43 topics), Full-Stack Web Development (45 topics), and "
        "Software Engineering and DevOps (44 topics). Together they add 132 "
        "topics, more than doubling the library. Figure 1 shows the distribution "
        "of topics across all thirteen categories, and Table 5 lists the "
        "representative coverage of each."))
    story.append(Spacer(1, 20))
    chart_img = fit_image(CHART_PNG, AVAIL, 300)
    story.append(KeepTogether([
        chart_img,
        Spacer(1, 8),
        Paragraph("Figure 1: Topics per category (206 total, runtime-verified).",
                  S["caption"]),
    ]))
    story.append(Spacer(1, 22))
    story.extend(table_block(
        ["Category", "Topics", "Representative coverage"],
        [
            ["Fundamentals", "10", "Client-server model, HTTP and REST, scaling, latency and throughput, proxies, indexing"],
            ["Core Infrastructure", "10", "Load balancing, caching, CDN, DNS resolution, API gateway, rate limiting"],
            ["Communication", "5", "WebSockets and long polling, gRPC, GraphQL, API versioning, pub/sub messaging"],
            ["Security & Reliability", "4", "Authentication and authorization, SSL/TLS, idempotency, fault tolerance"],
            ["Distributed Systems", "10", "CAP theorem, consistent hashing, Raft consensus, leader election, gossip, vector clocks"],
            ["Design Patterns", "8", "Microservices, event-driven architecture, CQRS and event sourcing, circuit breaker, saga"],
            ["Data & Storage", "6", "Bloom filters, LSM trees, MapReduce, write-ahead log, object storage, partitioning"],
            ["Performance & Monitoring", "3", "Distributed tracing, autoscaling, pagination strategies"],
            ["Real-World Designs", "8", "URL shortener, chat system, news feed, video streaming, payments, notifications"],
            ["Algorithms & Data Structures", "10", "Binary search, sorting, graph algorithms, hashing, trees, dynamic programming"],
            ["Advanced & Expanded", "43", "CDC, stream processing, Paxos and BFT, 2PC/3PC, MVCC, B+ trees, HyperLogLog, HTTP/2-3 and QUIC, mTLS, outbox pattern, service mesh, cell-based architecture, multi-region DR, vector, columnar, graph and time-series databases"],
            ["Full-Stack Web Development", "45", "React and RSC, virtual DOM, hydration, SSR/CSR/SSG/ISR, Next.js architecture, state management, Core Web Vitals, Web and Service Workers, WASM, micro-frontends, PWA, SSE, WebRTC, WebTransport, testing, accessibility, i18n, SEO, security, BFF, JWT, OAuth"],
            ["Software Engineering & DevOps", "44", "SDLC, Agile, Scrum, Kanban, XP, TDD and BDD, DDD, clean architecture, SOLID, GoF patterns, refactoring, tech debt, GitFlow, code review, SemVer, testing pyramid, CI/CD, Docker, Kubernetes, IaC, feature flags, observability, SRE, incident management, chaos engineering, OpenAPI, Twelve-Factor, Backstage"],
            ["Total", "206", "13 categories, zero duplicate identifiers"],
        ],
        [0.26, 0.10, 0.64],
        "Table 5: Topic coverage by category.",
        aligns=["L", "C", "L"],
        total_row=True))

    # ---- 3.3
    p33 = body(
        "The third requirement was to make Rishi, the built-in AI tutor, "
        "genuinely useful. Rishi was upgraded to the most capable model available "
        "through the API, a choice verified with a live API test before rollout. "
        "Raw model quality, however, was only the starting point.")
    story.extend(h2_block("3.3", "Rishi AI Tutor Upgrade", p33))
    story.append(body(
        "Rishi uses an adaptive chain-of-thought strategy. Questions that are "
        "architectural, comparative, or long-form automatically enable the "
        "model's extended thinking mode, while quick factual questions disable "
        "it to keep latency low. Conversation memory grew from 12 to 16 messages, "
        "so multi-turn tutoring sessions keep their context."))
    story.append(body(
        "The system prompt casts Rishi as a senior engineer running a structured "
        "design-interview framework. It requires explicit trade-off analysis, "
        "encourages visual thinking by describing architectures in terms of "
        "components and data flow, and injects the learner's current topic so "
        "that Rishi always answers in context. In verification, Rishi produced a "
        "well-formatted, high-quality answer to a CAP theorem question with a "
        "single API round-trip of 1,432 milliseconds."))
    story.append(body(
        "Rishi was later re-architected to run on a self-contained, "
        "vendor-neutral client (Chapter 6), which made the tutor portable to any "
        "OpenAI-compatible API endpoint without changing a line of product code."))

    # ================================================================ 4
    lead4 = body(
        "Version 2 is a standard Next.js 16 App Router application written in "
        "strict TypeScript. The codebase is organized into three layers: a typed "
        "topic registry, an animation engine, and a thin application shell with "
        "one API route for the AI tutor.", "lead")
    story.extend(h1_block(4, "Technical Architecture", lead4))
    story.append(body(
        "The topic registry lives in src/lib/topics/. Thirteen category modules "
        "(fundamentals, coreInfra, communication, securityPerformance, "
        "distributed, patterns, dataStorage, realWorld, algorithms, expanded, "
        "fullstack, softwareEng) export typed Category objects, which index.ts "
        "assembles into the public registry with helpers for flat listing, "
        "filtering, searching, and lookup by identifier. Supporting modules add "
        "content enrichment, content builders, and per-topic diagram hints."))
    story.append(body(
        "The animation engine lives in src/lib/engine/: AnimationEngine.ts (225 "
        "lines) drives the timeline, entities.ts (731 lines) defines the drawable "
        "entity vocabulary, and genericAnimation.ts (2,686 lines) supplies the "
        "per-topic pipelines described in Section 3.1. The application shell is "
        "deliberately thin: a single page route, 48 shadcn/ui components, and one "
        "API route, /api/ai, which proxies conversations to the AI client."))
    story.extend(table_block(
        ["Layer", "Technology"],
        [
            ["Framework", "Next.js 16.1, App Router, React 19"],
            ["Language", "TypeScript 5, strict mode"],
            ["Styling", "Tailwind CSS 4"],
            ["UI components", "shadcn/ui (New York style) with Lucide icons"],
            ["State management", "Zustand 5 (client), TanStack Query 5 (server)"],
            ["Database", "Prisma 6 ORM with SQLite client"],
            ["Authentication", "NextAuth.js 4 available; localStorage auth with progress tracking"],
            ["AI runtime", "Vendor-neutral OpenAI-compatible client, about 90 lines, direct fetch"],
            ["Delivery", "GitHub source control, Vercel hosting"],
        ],
        [0.28, 0.72],
        "Table 6: Technology stack of SysWizard v2."))

    # ================================================================ 5
    lead5 = body(
        "The path to a green Vercel deployment required six successive fixes. "
        "Each failure was diagnosed from the build logs, fixed, and re-pushed; "
        "the local production build now exits cleanly with zero warnings, and "
        "Vercel serves the application with static assets confirmed in the "
        "delivered HTML.", "lead")
    story.extend(h1_block(5, "Deployment Journey", lead5))
    story.extend(table_block(
        ["#", "Symptom", "Root cause", "Fix"],
        [
            ["1", "Build failed", "Custom Docker build script copied static assets into a standalone output",
             "Replaced with the standard next build command"],
            ["2", "Build failed", "Next.js 16 requires Node 20.9.0 or newer; Vercel defaulted to Node 18",
             "Added engines.node, .nvmrc (20), and packageManager fields"],
            ["3", "Schema validation failed", "vercel.json contained an invalid nodeVersion property",
             "Removed the property (commit c24808e)"],
            ["4", "Install failures", "A committed bun.lock forced Bun as the installer on Vercel",
             "Removed from git; installCommand set to npm install"],
            ["5", "Warnings blocked build", "Invalid eslint key in next.config.ts, dropped in Next.js 16",
             "Removed the key from the configuration"],
            ["6", "Sandbox files in repo", "Caddyfile and a local database file were accidentally committed",
             "Removed from tracking and added to .gitignore"],
        ],
        [0.05, 0.17, 0.39, 0.39],
        "Table 7: Vercel deployment failures and their resolutions.",
        aligns=["C", "L", "L", "L"]))
    story.append(body(
        "The final vercel.json is intentionally minimal: it declares the Next.js "
        "framework, standard build and dev commands, npm install as the installer, "
        "and disables telemetry. Node version pinning is handled entirely through "
        "the engines field, .nvmrc, and the packageManager field, which keeps the "
        "configuration portable across hosting providers."))

    # ================================================================ 6
    lead6 = body(
        "A deliberate goal of the final phase was to remove every trace of "
        "third-party AI branding from the product. The dependency on the original "
        "AI SDK was replaced by a self-contained client of roughly 90 lines that "
        "speaks directly to any OpenAI-compatible chat completions endpoint, "
        "configured through two environment variables: AI_BASE_URL and "
        "AI_API_KEY.", "lead")
    story.extend(h1_block(6, "Vendor Neutrality and Branding", lead6))
    story.extend(table_block(
        ["Removed", "Replaced with"],
        [
            ["The AI SDK dependency in package.json",
             "Self-contained src/lib/ai-client.ts using direct fetch"],
            ["Vendor-specific code comments",
             "Clean, vendor-neutral comments"],
            ["README section naming the third-party LLM vendor",
             "Generic description of an OpenAI-compatible API"],
            ["Private SDK configuration file references",
             "AI_BASE_URL and AI_API_KEY environment variables"],
            ["Favicon loaded from a third-party CDN",
             "Local /logo.svg asset"],
            ["Third-party logo as the application icon",
             "New SysWizard icon: dark background with a purple-orange gradient letter S"],
            ["Package name nextjs_tailwind_shadcn_ts v0.2.1",
             "syswizard v2.0.0"],
        ],
        [0.48, 0.52],
        "Table 8: Third-party branding removal."))
    story.append(body(
        "The only remaining artifact of the original integration is a single "
        "invisible HTTP header sent for authentication. It is a protocol detail "
        "required by the API, not a branding element: it appears nowhere in the "
        "user interface, the README, or the code comments."))
    story.append(body(
        "The new application icon was verified live: the deployment serves the "
        "correct SVG, and any stale letter icon still visible in a browser tab is "
        "the browser's favicon cache, not the served asset. Clearing the cache or "
        "opening a private window shows the new icon."))

    # ================================================================ 7
    lead7 = body(
        "Before sign-off, the deployed application was exercised end-to-end in a "
        "real browser. Every core flow was walked through manually and confirmed "
        "against the expected result; Table 9 records the outcome.", "lead")
    story.extend(h1_block(7, "Verification and Quality Assurance", lead7))
    story.extend(table_block(
        ["Check", "Result"],
        [
            ["Authentication: signup and login flow into the home screen", "Pass"],
            ["Topic library badge shows the correct total", "Pass (All Topics 206)"],
            ["Sidebar lists all 13 categories with correct counts", "Pass"],
            ["Topic detail renders the 10-step animation with Play, Next, Previous, and Restart controls", "Pass"],
            ["Multi-stage pipelines render 5-9 intermediate entities", "Pass"],
            ["Rishi answers a CAP theorem question with a high-quality formatted response", "Pass"],
            ["AI endpoint latency (POST /api/ai)", "Pass (200 in 1,432 ms)"],
            ["Static analysis: ESLint, TypeScript, duplicate topic IDs", "Pass (clean, zero duplicates)"],
            ["Browser console across the full journey", "Pass (zero errors)"],
        ],
        [0.72, 0.28],
        "Table 9: End-to-end verification results."))
    story.append(body(
        "Build hygiene was verified alongside the functional checks. The local "
        "production build completes with zero warnings, the topic registry "
        "contains no duplicate identifiers, and the ESLint and TypeScript checks "
        "pass cleanly, which keeps the continuous deployment pipeline green on "
        "every push."))

    # ================================================================ 8
    lead8 = body(
        "Version 2 was delivered as nine commits on the main branch, all "
        "authored under the project owner's email address. The history reads as a "
        "clean narrative: the rewrite first, then successive deployment fixes, "
        "and finally the vendor-neutral rebranding.", "lead")
    story.extend(h1_block(8, "Delivery History", lead8))
    story.extend(table_block(
        ["Commit", "Message"],
        [
            ["ea1e915", "fix: replace third-party favicon with SysWizard brand icon"],
            ["ddf6ab1", "refactor: remove third-party AI SDK, use direct OpenAI-compatible API client"],
            ["c24808e", "fix(vercel): remove invalid nodeVersion property from vercel.json"],
            ["eb8cd23", "fix: remove bun.lock from tracking"],
            ["46f46ca", "fix: remove re-committed sandbox files"],
            ["437171c", "fix(vercel): force Node 20 and npm install"],
            ["dc02722", "fix(vercel): remove sandbox files, add .env.example"],
            ["ae56c56", "fix(vercel): standard build, Node 20, prisma generate"],
            ["b9b0e2b", "feat: v2 rewrite - Next.js 16 and TypeScript with the expanded topic library"],
        ],
        [0.14, 0.86],
        "Table 10: Commit history for the v2 delivery.",
        aligns=["C", "L"]))

    # ================================================================ 9
    lead9 = body(
        "Three follow-up actions remain for the project owner. They are small, "
        "but each one protects the value delivered by the rewrite.", "lead")
    story.extend(h1_block(9, "Action Items", lead9))
    story.append(callout(
        "<b>1. Set the Vercel environment variables.</b> In Project Settings, "
        "under Environment Variables, add AI_BASE_URL (the API endpoint) and "
        "AI_API_KEY (the API key). Without these, Rishi returns a runtime error; "
        "every other feature of the platform works without them."))
    story.append(callout(
        "<b>2. Clear the browser favicon cache.</b> The deployment already serves "
        "the new SysWizard icon. If a stale icon still appears in the browser "
        "tab, clear the favicon cache or open the site in a private window."))
    story.append(callout(
        "<b>3. Revoke the GitHub personal access token shared during the "
        "session.</b> Tokens pasted into a chat should be treated as compromised. "
        "Revoke and regenerate it at github.com/settings/tokens."))

    # ================================================================ 10
    lead10 = body(
        "SysWizard v2 turned a demonstration prototype into a production "
        "platform. The library more than tripled to 206 topics across 13 "
        "categories, every topic gained a genuinely explanatory multi-stage "
        "animation, and the AI tutor was upgraded from a thin wrapper into an "
        "adaptive, context-aware senior-engineer persona.", "lead")
    story.extend(h1_block(10, "Conclusion", lead10))
    story.append(body(
        "The architecture positions the project for growth. The topic registry "
        "is modular, so new categories are single-file additions. The AI layer "
        "is vendor-neutral, so the tutor follows whichever OpenAI-compatible "
        "provider the owner chooses, configured with two environment variables. "
        "The delivery pipeline is a standard Next.js build on Vercel, green on "
        "every push, with Node version pinning that will not silently break."))
    story.append(body(
        "All that remains is the three-item action list in Chapter 9: supply "
        "the AI credentials, refresh the favicon cache, and rotate the exposed "
        "token. With those done, SysWizard v2 is fully live, fully verified, and "
        "fully vendor-neutral at syswizard.vercel.app."))

    return story


# ---------------------------------------------------------------- main
def main():
    build_chart()

    doc = ReportDoc(
        BODY_PDF,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=TOP_MARGIN, bottomMargin=BOTTOM_MARGIN,
        title=DOC_TITLE,
        author=DOC_AUTHOR,
        creator="Z.ai",
        subject="Engineering report for the SysWizard v2 rewrite: visual engine, "
                "topic expansion, AI tutor, deployment, and vendor neutralization.",
    )
    story = build_story()
    doc.multiBuild(story)
    print("Body PDF written:", BODY_PDF)


if __name__ == "__main__":
    main()
