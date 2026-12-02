"""Build writings and reports/final_presentation/Final_Presentation.pptx (10-minute ME/AM/CE 295 final talk).

Run from the repo root with the project venv (needs python-pptx, Pillow, lxml):
    .venv/Scripts/python "writings and reports/final_presentation/build_final_deck.py" [--sample]

--sample builds only the title slide and the agent-loop slide (style check).
Style: Minimal Green (writings and reports/Presentation Style Guide Minimal Green.pdf) plus the author's 2026-12-01
extension: blue (#3A6EA5) as a secondary color to tell categories apart, orange (#E07B39) for the one highlight
(agent performance). Plots come from scripts/presentation_compare.py (deck_run5.png, deck_run7.png).
"""
import copy
import json
import shutil
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path("writings and reports")
HERE = ROOT / "final_presentation"
FIG = HERE / "figs"
OUT = HERE / "Final_Presentation.pptx"
SURF = Path("reports and writings") / "V2 ife main 10_16 rep.pptx"
FONT = "Proxima Nova"
TEXT, GREEN, DKGREEN, PALE, GRAY, MINT = "202729", "4BA173", "284E3F", "EDF6F1", "666666", "63D297"
BLUE, PALEBLUE, ORANGE, BLACK, WHITE = "3A6EA5", "EAF0F7", "E07B39", "202729", "FFFFFF"
SAMPLE = "--sample" in sys.argv
LAYOUT_LOG = []

for name in ["run5b_agent_best_trajectories.png", "ghost_r_theta.png"]:
    shutil.copyfile(ROOT / "lab4_figs" / name, FIG / name)


def rgb(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(10), Inches(5.625)
BLANK = prs.slide_layouts[6]
N = [0]


# ---------------------------------------------------------------- basic helpers (from the LR4 deck builder)
def new_slide():
    s = prs.slides.add_slide(BLANK)
    N[0] += 1
    s._n = N[0]
    return s


def log(s, kind, x, y, w, h, pt=None):
    LAYOUT_LOG.append((s._n, kind, round(x, 3), round(y, 3), round(w, 3), round(h, 3), pt))


def text(s, x, y, w, h, paras, size=16, color=TEXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=4, kind="text"):
    """paras: list of paragraphs; a paragraph is a str or a list of (text, {size,bold,color}) runs."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    min_pt = 99
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = rgb(o.get("color", color))
            min_pt = min(min_pt, o.get("size", size))
    log(s, kind, x, y, w, h, min_pt)
    return tb


def bullets(s, x, y, w, h, items, size=16, spacing=8):
    tb = text(s, x, y, w, h, items, size=size, spacing=spacing)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.22)))
        pPr.set("indent", str(-Inches(0.22)))
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
    return tb


def title(s, t):
    assert len(t) <= 45, t
    text(s, 0.44, 0.59, 9.12, 0.55, [t], size=28, kind="title", anchor=MSO_ANCHOR.BOTTOM, spacing=0)
    text(s, 8.96, 5.16, 0.6, 0.25, [str(s._n)], size=10, color=GRAY, align=PP_ALIGN.RIGHT, kind="footer")


def source(s, t):
    text(s, 0.44, 5.14, 8.3, 0.25, [t], size=10, color=GRAY, kind="footer")


def rule(s):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, Inches(3.28), prs.slide_width, Inches(3.28))
    ln.line.color.rgb = rgb(MINT)
    ln.line.width = Pt(1.5)


def shape(s, kind, x, y, w, h, fill=None, line=None, width=1.0, dash=False):
    sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(width)
        if dash:
            sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def box(s, x, y, w, h, outline=GREEN, width=1.25, fill=None, dash=False, radius=0.08):
    sh = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=outline, width=width, dash=dash)
    sh.adjustments[0] = radius / min(w, h)
    sh.text_frame.text = ""
    log(s, "box", x, y, w, h)
    return sh


def card(s, x, y, w, h, head, lines, fill=None, outline=GREEN, head_size=16, body_size=14, head_color=TEXT,
         body_color=TEXT):
    box(s, x, y, w, h, outline=outline, fill=fill)
    paras = [[(head, {"size": head_size, "bold": True, "color": head_color})]]
    paras += [[(l, {"size": body_size, "color": body_color})] for l in lines]
    text(s, x + 0.15, y + 0.12, w - 0.3, h - 0.2, paras, spacing=3, kind="card")


def image(s, name, x, y, w=None, h=None, caption=None, alt=""):
    path = FIG / name
    iw, ih = Image.open(path).size
    if w and not h:
        h = w * ih / iw
    elif h and not w:
        w = h * iw / ih
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    pic._element.nvPicPr.cNvPr.set("descr", alt or name)
    log(s, "image", x, y, w, h)
    if caption:
        text(s, x, y + h + 0.04, w, 0.22, [caption], size=10, color=GRAY, kind="caption")
    return w, h


def arrow(s, x1, y1, x2, y2, color=DKGREEN, both=False, width=1.25):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    for tag in (["a:headEnd"] if both else []) + ["a:tailEnd"]:
        e = etree.SubElement(ln, qn(tag))
        e.set("type", "triangle")
        e.set("w", "med")
        e.set("len", "med")
    return c


def notes(s, lines):
    for l in lines:
        assert "—" not in l, l
    s.notes_slide.notes_text_frame.text = "\n".join("- " + l for l in lines)


def section(t, note):
    s = new_slide()
    text(s, 0.56, 2.45, 8.9, 0.75, [t], size=32, anchor=MSO_ANCHOR.BOTTOM, kind="title")
    rule(s)
    notes(s, note)
    return s


def copy_shapes(src_slide, dst_slide, keep):
    """Deep-copy native shapes (no pictures) from a SURF slide; keep(shape) -> bool."""
    for sh in src_slide.shapes:
        if sh.is_placeholder or sh.shape_type == 13 or not keep(sh):
            continue
        el = copy.deepcopy(sh._element)
        # theme colors would resolve against this deck's default Office theme: pin them to the SURF theme's RGB
        for sc in el.iter(qn("a:schemeClr")):
            val = SURF_THEME[sc.get("val")]
            sc.tag = qn("a:srgbClr")
            sc.attrib.clear()
            sc.set("val", val)
        for rpr in list(el.iter(qn("a:rPr"))) + list(el.iter(qn("a:endParaRPr"))):
            for old in rpr.findall(qn("a:latin")):
                rpr.remove(old)
            latin = etree.Element(qn("a:latin"))
            latin.set("typeface", FONT)
            after = [c for c in rpr if c.tag in {qn(t) for t in ("a:ea", "a:cs", "a:sym", "a:hlinkClick",
                                                                  "a:hlinkMouseOver", "a:rtl", "a:extLst")}]
            if after:                                   # keep the schema order of rPr children
                after[0].addprevious(latin)
            else:
                rpr.append(latin)
        dst_slide.shapes._spTree.append(el)


SURF_THEME = {"dk1": "202729", "lt1": "FFFFFF", "dk2": "4BA173", "lt2": "F3F3F3", "accent1": "4BA173",
              "accent2": "284E3F", "accent3": "63D297", "accent4": "666666", "accent5": "B7B7B7",
              "accent6": "FFD966", "tx1": "202729", "bg1": "FFFFFF", "tx2": "F3F3F3", "bg2": "4BA173",
              "hlink": "4BA173", "folHlink": "284E3F"}


# ---------------------------------------------------------------- agent loop diagram (LR3 diagram, redrawn)
BW, BH = 2.35, 0.66
CX = {"A": 0.44, "B": 3.825, "C": 7.21}
RY = {1: 1.30, 2: 2.24, 2.5: 2.71, 3: 3.18, 4: 4.12}
NODES = {  # key: (col, row, heading, subtitle, style)
    "human": ("A", 1, "Human (me)", "Sets spec, approves edits", "human"),
    "planner": ("B", 1, "Planner agent (LLM)", "Proposes layout + bounds", "llm"),
    "critic": ("C", 1, "Critic agent (LLM)", "Judges runs from the plots", "llm"),
    "editor": ("A", 3, "Editor agent (LLM)", "Writes geometry variants", "llm"),
    "validator": ("B", 2, "Constraint validator", "Checks parts and gaps", "tool"),
    "runlog": ("C", 2.5, "Run log", "Results, plots, history", "state"),
    "optimizer": ("B", 3, "Optimizer (Bayesian)", "Tunes voltages, positions", "tool"),
    "simulator": ("B", 4, "Simulator (COMSOL)", "Fields + ion tracing", "tool"),
    "checker": ("C", 4, "Checker", "Scores η, r(θ), δθ, ghosts", "tool"),
}
EDGES = [  # (from, side, to, side, both, label, label box x, y, w, align)
    ("human", "r", "planner", "l", True, "spec /\nescalate", 2.85, 1.70, 0.9, "c"),
    ("planner", "r", "critic", "l", True, "claims /\nverdict", 6.24, 1.70, 0.9, "c"),
    ("planner", "b", "validator", "t", False, "proposal", 5.08, 1.97, 1.2, "l"),
    ("validator", "b", "optimizer", "t", False, "bounds", 5.08, 2.91, 1.2, "l"),
    ("optimizer", "b", "simulator", "t", True, "params / results", 5.08, 3.85, 1.4, "l"),
    ("simulator", "r", "checker", "l", False, "per-ion\ndata", 6.24, 4.04, 0.9, "c"),
    ("checker", "t", "runlog", "b", False, "metrics, plots", 8.47, 3.62, 1.1, "l"),
    ("runlog", "t", "critic", "b", False, "evidence", 8.47, 2.22, 1.1, "l"),
    ("runlog", "l", "planner", "br", False, "history", 6.55, 2.13, 0.8, "l"),
    ("planner", "bl", "editor", "tr", False, "new\ngeometry", 2.0, 2.18, 0.85, "r"),
    ("editor", "t", "human", "b", False, "variant for\napproval", 0.44, 2.35, 1.1, "r"),
    ("editor", "br", "simulator", "l", False, "approved\nvariant", 1.95, 4.12, 1.0, "r"),
]
NSTYLE = {  # outline, width, fill, dash
    "human": (TEXT, 1.25, None, True), "llm": (GREEN, 2.25, PALE, False),
    "tool": (BLUE, 1.5, PALEBLUE, False), "state": (GRAY, 1.25, None, False),
}


def nb(k):
    c, r, *_ = NODES[k]
    return CX[c], RY[r], BW, BH


def edge(k, side):
    x, y, w, h = nb(k)
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h),
            "tl": (x + 0.25, y), "bl": (x + 0.25, y + h), "tr": (x + w - 0.25, y), "br": (x + w - 0.25, y + h)}[side]


def loop_diagram(s):
    for k, (c, r, head, sub, st) in NODES.items():
        x, y, w, h = nb(k)
        o, wd, f, d = NSTYLE[st]
        box(s, x, y, w, h, outline=o, width=wd, fill=f, dash=d)
        text(s, x + 0.04, y + 0.07, w - 0.08, h - 0.1, [[(head, {"size": 14, "bold": True})], [(sub, {"size": 12})]],
             align=PP_ALIGN.CENTER, spacing=1, kind="card")
    for a, sa, b, sb, both, lab, lx, ly, lw, al in EDGES:
        (x1, y1), (x2, y2) = edge(a, sa), edge(b, sb)
        arrow(s, x1, y1, x2, y2, both=both)
        lines = lab.split("\n")
        text(s, lx, ly, lw, 0.2 * len(lines) + 0.05, lines, size=12, color=GRAY, spacing=0,
             align={"c": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT}[al], kind="label")
    x = 0.44
    for lab, st in [("LLM agent", "llm"), ("deterministic tool", "tool"), ("shared state", "state"),
                    ("human checkpoint", "human")]:
        o, wd, f, d = NSTYLE[st]
        box(s, x, 4.92, 0.3, 0.16, outline=o, width=wd, fill=f, dash=d, radius=0.03)
        text(s, x + 0.38, 4.88, 1.7, 0.24, [lab], size=12, color=GRAY, kind="caption")
        x += 2.2


# ---------------------------------------------------------------- "you are here" track for the step slides
STEPS = [("planner", "Planner", "llm"), ("validator", "Validator", "tool"), ("editor", "Editor", "llm"),
         ("optimizer", "Optimizer + COMSOL", "tool"), ("checker", "Checker", "tool"), ("critic", "Critic", "llm")]


def track(s, active):
    gap, y, h = 0.22, 1.28, 0.46
    w = (9.12 - gap * (len(STEPS) - 1)) / len(STEPS)
    for i, (k, lab, kind) in enumerate(STEPS):
        x = 0.44 + i * (w + gap)
        col = GREEN if kind == "llm" else BLUE
        on = k == active
        box(s, x, y, w, h, outline=col, width=2.0 if on else 1.25, fill=col if on else None)
        text(s, x + 0.05, y, w - 0.1, h, [lab], size=13 if on else 12, bold=on, color=WHITE if on else TEXT,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, kind="label")
        if i:
            arrow(s, x - gap + 0.03, y + h / 2, x - 0.03, y + h / 2)


# ---------------------------------------------------------------- lens stack schematic
# axial front faces (mm from the tip), as built: E1 at lens_gap 13.5, lens plates pitch 11.23, accelerators 12.23
AS_BUILT = {"e1": 13.5}
for k in range(2, 10):
    AS_BUILT[f"e{k}"] = 13.5 + 11.23 * min(k - 1, 4) + 12.23 * max(k - 5, 0)
THICK = {f"e{k}": 9 if k <= 4 else 10 for k in range(1, 10)}


def stack(s, x0, y0, w, h, plates, tip="LV1", defl=None, labels=True, names=True, beam=False, mcp_label="MCP"):
    """Schematic side view (not to scale). plates: {e1: 'LV2' | 'GND' | 'X' (removed), ...};
    a value may be (state, dz_mm) to show a moved plate. defl: None (absent), 'GND' or 'X'."""
    z0, z1 = -22.0, 205.0
    sx = w / (z1 - z0)
    rmax = 34.0
    sy = h / (2 * rmax)
    ya = y0 + h / 2                                   # beam axis

    def X(z):
        return x0 + (z - z0) * sx

    if beam:   # beam envelope: from the tip through the bores, then spreading to the MCP
        ff = s.shapes.build_freeform(Inches(X(0)), Inches(ya))
        pts = [(13, 3.8), (125, 3.8), (190, 19), (190, -19), (125, -3.8), (13, -3.8), (0, 0)]
        ff.add_line_segments([(Inches(X(z)), Inches(ya - r * sy)) for z, r in pts], close=True)
        sh = ff.convert_to_shape()
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(PALE)
        sh.line.fill.background()
        sh.shadow.inherit = False
    # tip (needle holder), pointing at the stack
    tipsh = shape(s, MSO_SHAPE.PENTAGON, X(-20), ya - 7 * sy, 20 * sx, 14 * sy, fill="D6EADF", line=DKGREEN,
                  width=1.25)
    tipsh.text_frame.text = ""
    if labels:
        text(s, X(-21), y0 - 0.27, 0.8, 0.24, [tip], size=12, color=DKGREEN, bold=True, kind="label")
    if names:
        text(s, X(-21), y0 + h + 0.03, 0.8, 0.24, ["tip"], size=12, color=GRAY, kind="label")
    for k in range(1, 10):
        name = f"e{k}"
        st = plates.get(name, "X")
        dz = 0.0
        if isinstance(st, tuple):
            st, dz = st
        z = AS_BUILT[name] + dz
        xx, ww = X(z), THICK[name] * sx
        removed = st == "X"
        fill = None if removed else (DKGREEN if st != "GND" else GRAY)
        line = GRAY if removed else None
        for top in (True, False):
            yy = ya - rmax * 0.92 * sy if top else ya + 5 * sy
            shape(s, MSO_SHAPE.RECTANGLE, xx, yy, ww, (rmax * 0.92 - 5) * sy, fill=fill, line=line, width=0.75,
                  dash=removed)
        cx = xx + ww / 2
        if labels and not removed:
            lab = "0 V" if st == "GND" else st
            text(s, cx - 0.3, y0 - 0.27, 0.6, 0.24, [lab], size=12, color=GRAY if st == "GND" else DKGREEN,
                 bold=st != "GND", align=PP_ALIGN.CENTER, kind="label")
        if names:
            text(s, cx - 0.3, y0 + h + 0.03, 0.6, 0.24, [f"E{k}"], size=12, color=GRAY if removed else TEXT,
                 align=PP_ALIGN.CENTER, kind="label")
    if defl:
        for i, z in enumerate((130.0, 145.0)):
            removed = defl == "X"
            for top in (True, False):
                yy = ya - 13 * sy if top else ya + 5 * sy
                shape(s, MSO_SHAPE.RECTANGLE, X(z), yy, 12 * sx, 8 * sy, fill=None if removed else GRAY,
                      line=GRAY if removed else None, width=0.75, dash=removed)
        if names:
            text(s, X(128), y0 + h + 0.03, 0.75, 0.24, ["d1, d2"], size=12, color=GRAY, align=PP_ALIGN.CENTER,
                 kind="label")
    # MCP detector
    shape(s, MSO_SHAPE.RECTANGLE, X(190), ya - 22 * sy, 4 * sx, 44 * sy, fill=BLACK)
    if labels:
        text(s, X(192) - 0.35, y0 - 0.27, 0.7, 0.24, ["HV"], size=12, color=DKGREEN, bold=True,
             align=PP_ALIGN.CENTER, kind="label")
    if names:
        text(s, X(192) - 0.4, y0 + h + 0.03, 0.8, 0.24, [mcp_label], size=12, color=TEXT, align=PP_ALIGN.CENTER,
             kind="label")
    log(s, "diagram", x0, y0, w, h)


def stack_legend(s, x, y):
    items = [(DKGREEN, None, False, "powered (own supply)"), (GRAY, None, False, "grounded (0 V)"),
             (None, GRAY, True, "removed")]
    for fill, line, dash, lab in items:
        shape(s, MSO_SHAPE.RECTANGLE, x, y + 0.04, 0.12, 0.18, fill=fill, line=line, width=0.75, dash=dash)
        text(s, x + 0.2, y, 2.0, 0.24, [lab], size=12, color=GRAY, kind="caption")
        x += 0.42 + 0.085 * len(lab)


# ================================================================ slides
# 1 Title
s = new_slide()
text(s, 0.5, 1.95, 9.0, 1.25, ["Agentic design of ion optics for imaging nanopore ion beams"], size=31,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, kind="title")
rule(s)
text(s, 0.5, 3.5, 9.0, 0.9, ["Kensuke Shimojo", "ME/AM/CE 295 final presentation, Fall 2026"], size=18,
     align=PP_ALIGN.CENTER, kind="text")
notes(s, ["Timing: 10 s",
          "Ten minutes, three parts: why we want to image these ion beams, how the agent loop designs the ion optics, and what it found compared with an optimizer alone."])

if not SAMPLE:
    # 2 Section
    section("Why image nanopore ion beams?", ["Timing: 5 s"])

    # 3 IFE (SURF slide 10 diagram + SURF 11 keywords)
    s = new_slide()
    title(s, "Nanopores emit ions straight into vacuum")
    surf = Presentation(SURF)
    copy_shapes(surf.slides[9], s, lambda sh: sh.left < Inches(6.6) and sh.top < Inches(5.0))
    LAYOUT_LOG.append((s._n, "diagram", 0.5, 1.35, 6.0, 3.2, 12))
    xs, w3 = 6.75, 2.81
    text(s, xs, 1.45, w3, 0.7, [[("93%", {"size": 40, "bold": True, "color": GREEN})]], kind="stat")
    text(s, xs, 2.2, w3, 0.5, ["of emitted ions reached a detector 50 cm away"], size=14, color=GRAY)
    bullets(s, xs, 2.95, w3, 1.6, ["Skip the vacuum stages", "Scale to dense nanopore arrays",
                                   [("Count single molecules by mass", {"bold": True})]], size=16)
    source(s, "Concept and 93% transmission: Drachman et al., Nature Communications 15, 7709 (2024). Schematic redrawn.")
    notes(s, ["Timing: 40 s",
              "Ion field emission (IFE): a glass tip filled with an ion or protein solution has an opening under 100 nm. A strong electric field from the extractor electrode pulls individual ions out of the liquid surface straight into high vacuum.",
              "Conventional electrospray goes liquid to droplets to smaller droplets to ions, and loses most ions on the way (about 1% reach the analyzer). IFE goes liquid to individual ions.",
              "Why it matters: in one salt-solution measurement 93% of emitted ions reached a detector 50 cm away; no differential vacuum stages; nanopores could be made in dense arrays on chips. That is a path to precise, scalable single-molecule mass spectrometry.",
              "Source: Drachman et al., Nat. Commun. 15, 7709 (2024)."])

    # 4 Measure the beam (SURF slide 16 diagram)
    s = new_slide()
    title(s, "Measure the beam on an image detector")
    copy_shapes(surf.slides[15], s, lambda sh: sh.top < Inches(4.6))
    LAYOUT_LOG.append((s._n, "diagram", 0.5, 1.55, 9.0, 2.7, 12))
    text(s, 0.44, 4.45, 9.12, 0.5, [[("We do not yet know how the ions leave the pore: their angles and energies.",
                                      {"bold": True})]], size=16)
    notes(s, ["Timing: 30 s",
              "To understand the emission mechanism we need to see the beam. A microchannel plate (MCP) turns each arriving ion into an electron avalanche; a phosphor screen turns that into a light spot; a camera outside the vacuum records the image.",
              "The image tells us the beam width, its divergence and where in the beam the ions are, which we can compare against models of the emission.",
              "Catch: the beam spreads at roughly 20 degrees half-angle and the MCP is only 4 cm across, so we need electrodes to steer and focus the beam onto it."])

    # 5 Steer and focus through the lens stack
    s = new_slide()
    title(s, "Steer and focus through a lens stack")
    stack(s, 0.6, 1.65, 8.8, 1.55, {f"e{k}": "LV" for k in range(1, 10)}, defl="GND", beam=True, labels=False)
    cw = 4.44
    card(s, 0.44, 3.75, cw, 0.95, "Collect ions: η", ["fraction of emitted ions that land on the MCP"])
    card(s, 0.44 + cw + 0.24, 3.75, cw, 0.95, "Resolve angles: δθ",
         ["smallest emission-angle difference the image can tell apart"])
    text(s, 0.44, 4.78, 9.12, 0.3, [[("Choose voltages, positions and which plates to keep: more η, finer δθ.",
                                      {"bold": True})]], size=16)
    source(s, "Schematic, not to scale: tip, 9 electrode plates E1 to E9, deflectors d1 and d2, MCP detector.")
    notes(s, ["Timing: 45 s",
              "This is the electrode stack in our chamber: the tip, nine plates E1 to E9 with 5 mm bores (4 lens plates and 5 accelerator plates), two deflectors, then the MCP.",
              "Every plate can sit on a voltage supply, be grounded, be moved along the axis, or be taken out. The tip-to-E1 gap and the MCP voltage are also free.",
              "Two numbers score a design. Collection efficiency eta: the fraction of emitted ions that land on the MCP. Angular resolution delta-theta: the worst-case smallest difference in emission angle we can tell apart from where ions land, given the detector's 70 micrometer resolution. A bigger, single-valued image gives a finer delta-theta.",
              "They fight each other: squeezing the beam through the bores keeps eta high but shrinks the image. The design problem is to get the finest delta-theta while collecting at least a set fraction of the ions."])

    # 6 Too many knobs
    s = new_slide()
    title(s, "Too many knobs to tune by hand")
    steps = [("Agent loop", "Choose the structure: plates, wiring", "llm"),
             ("Bayesian optimizer", "Tune voltages and positions", "tool"),
             ("COMSOL", "Simulate fields, trace ions", "tool"),
             ("Checker", "Score η and δθ", "tool")]
    gw, gap = 1.98, 0.40
    for i, (h_, b_, kind) in enumerate(steps):
        x = 0.44 + i * (gw + gap)
        col = GREEN if kind == "llm" else BLUE
        card(s, x, 1.6, gw, 1.35, h_, [b_], outline=col, fill=PALE if kind == "llm" else None)
        if i:
            arrow(s, x - gap + 0.05, 2.27, x - 0.05, 2.27)
    arrow(s, 9.0, 2.95, 9.0, 3.35, color=DKGREEN)
    arrow(s, 9.0, 3.35, 1.4, 3.35, color=DKGREEN)
    arrow(s, 1.4, 3.35, 1.4, 2.97, color=DKGREEN)
    text(s, 3.2, 3.43, 4.0, 0.3, ["repeat: 20 to 40 simulations per round"], size=12, color=GRAY,
         align=PP_ALIGN.CENTER, kind="label")
    bullets(s, 0.44, 3.95, 9.12, 1.0, ["Optimizer alone: tunes numbers in a fixed stack",
                                       "Agent loop: also changes the stack, then lets the optimizer tune it"],
            size=16)
    notes(s, ["Timing: 25 s",
              "About 10 to 15 continuous knobs (voltages, gap, MCP position) plus discrete structure choices (which of the plates stay, which supply each uses, which ones move).",
              "Bayesian optimization is good at the continuous part inside fixed bounds but cannot decide to take a plate out or rewire the supplies.",
              "So the agent loop owns the structural choices and the bounds; the optimizer tunes each proposal with COMSOL in the loop; a deterministic checker scores every simulation."])

    # 7 Section
    section("How the agent loop works", ["Timing: 5 s",
                                         "Running example: the Lab Report 3 demo, testing whether a wider screen mesh in front of the MCP helps."])

# 8 Agent loop diagram
s = new_slide()
title(s, "One round of the agent loop")
loop_diagram(s)
notes(s, ["Timing: 30 s",
          "Three LLM agents (green; Claude Opus 5.5 through headless Claude Code) sit around deterministic tools (blue).",
          "One round: the planner proposes a layout and bounds; the validator checks it; the Bayesian optimizer runs 20 to 40 COMSOL simulations; the checker scores each one; everything goes into the run log.",
          "The critic reads the plots and the planner's claims with a fresh context and accepts, disputes or rejects the round; its verdict and the history go back to the planner for the next round.",
          "If the planner needs geometry the model cannot express, the editor writes a sandboxed COMSOL edit and I approve it. The planner escalates to me when the spec itself is the problem.",
          "Design rule: the LLMs only make judgment calls; anything checkable is checked by code, between every agent step."])

if not SAMPLE:
    # 9 Planner
    s = new_slide()
    title(s, "Planner proposes a structure and bounds")
    track(s, "planner")
    card(s, 0.44, 2.05, 3.6, 2.2, "My goal", ["Test whether a wider screen mesh (10 to 40 mm) beats the as-built 11 mm mesh",
                                              "The spec still decides what is better"])
    arrow(s, 4.12, 3.15, 4.62, 3.15)
    card(s, 4.7, 2.05, 4.86, 2.2, "Planner: edit_then_optimize",
         ["Swap in the wide mesh, sweep its opening",
          "Reason: every B0 best sits at η 0.433, so the mesh may clip wide-angle ions",
          "Diagnoses failures: parametric, structural or spec"], fill=PALE)
    text(s, 0.44, 4.5, 9.12, 0.3, [[("Plausible reasoning, but the evidence later says otherwise.", {"bold": True})]],
         size=16)
    source(s, "Lab Report 3 demo-1 (Nov 15, 2026): 4 rounds, 80 COMSOL solves, 13 agent calls, about $2.07.")
    notes(s, ["Timing: 25 s",
              "I gave the planner a goal: test whether a wider screen mesh in front of the MCP helps.",
              "The planner chose edit_then_optimize: have the editor add the wide mesh, then sweep its opening from 10 to 40 mm. Its reason: every feasible baseline (B0) best sat at eta 0.433, so it guessed the 11 mm mesh was clipping wide-angle ions.",
              "Each proposal comes with testable claims, and when a round fails the planner classifies why: a parameter problem, a structural problem, or a problem with the spec itself.",
              "B0 = the Bayesian optimizer alone on the as-built stack with the same budget; it is the baseline throughout the talk."])

    # 10 Validator
    s = new_slide()
    title(s, "Validator stops bad plans before any solve")
    track(s, "validator")
    cw = 2.88
    card(s, 0.44, 2.05, cw, 2.3, "Every proposal",
         ["Parts exist in the inventory", "Plates keep 2.23 mm gaps", "Voltages within supply limits"],
         outline=BLUE)
    card(s, 0.44 + cw + 0.24, 2.05, cw, 2.3, "Missing constraint",
         ["Mesh to MCP gap was undefined", "Planner escalated it as a spec problem; I set 12.7 mm"],
         outline=BLUE)
    card(s, 0.44 + 2 * (cw + 0.24), 2.05, cw, 2.3, "Near-duplicate study",
         ["Bounds overlapped a past round by 80% or more", "Rejected; planner widened the opening to 20 to 40 mm"],
         outline=BLUE)
    source(s, "Lab Report 3 demo-1, rounds 2 and 4.")
    notes(s, ["Timing: 20 s",
              "The validator is plain code. It checks every proposal against the parts inventory, the mechanical rules (minimum gaps, what fits in each chamber) and the supply limits, before a single simulation is spent.",
              "In the demo it caught a missing constraint (the gap between mesh and MCP was undefined); the planner recognised this as a spec problem and asked me instead of guessing.",
              "It also blocks near-duplicate studies, so the planner cannot burn budget repeating itself."])

    # 11 Editor
    s = new_slide()
    title(s, "Editor builds new geometry; I approve it")
    track(s, "editor")
    w_img, h_img = image(s, "lr3_editor_0.png", 0.44, 2.0, w=5.5,
                         caption="COMSOL model after the edit: new parameter d_mesh_open (left), mesh line (right).",
                         alt="COMSOL parameter table with the new d_mesh_open parameter, and the 2D geometry with the mesh line")
    for fx, fy, fw, fh in [(0.0, 0.52, 0.21, 0.07), (0.625, 0.515, 0.09, 0.08)]:
        shape(s, MSO_SHAPE.OVAL, 0.44 + fx * w_img - 0.05, 2.0 + fy * h_img - 0.04, fw * w_img + 0.1,
              fh * h_img + 0.08, line=GREEN, width=2.25)
    bullets(s, 6.2, 2.05, 3.36, 2.6, ["Writes a sandboxed COMSOL edit script",
                                      "Made the mesh opening a parameter (11 mm as built)",
                                      "One call, 46 s", [("I approve every new variant", {"bold": True})]], size=16)
    source(s, "Lab Report 3 demo-1, round 1. Editor agent: Claude Opus 5.5 with COMSOL API docs and model introspection.")
    notes(s, ["Timing: 20 s",
              "When the planner needs geometry the model cannot express yet, the editor agent writes a sandboxed edit script against the COMSOL API, using introspection of the model tree and the COMSOL reference manual.",
              "Here it turned the screen mesh opening into a parameter, d_mesh_open, defaulting to the as-built 11 mm, in one call of 46 s.",
              "Checks: the variant must reproduce the parent exactly at the default value, and a human (me) approves it before any study uses it."])

    # 12 Optimizer + COMSOL
    s = new_slide()
    title(s, "Optimizer tunes voltages with COMSOL")
    track(s, "optimizer")
    image(s, "run5b_agent_best_trajectories.png", 0.44, 2.0, h=2.85,
          caption="Ion paths in one COMSOL solve (shade = launch angle).",
          alt="COMSOL ion trajectories from the tip through the plates to the MCP")
    bullets(s, 5.6, 2.05, 3.96, 2.6, ["Bayesian optimization inside the planner's bounds",
                                      "20 to 40 solves per round, 500 per run",
                                      "2D axisymmetric model: fields, then ion tracing, about 30 s",
                                      "A resume refuses to switch simulator backend"], size=16)
    source(s, "Trajectories: run 5b agent best design (job bdffd6d3).")
    notes(s, ["Timing: 20 s",
              "Inside each round, a Bayesian optimizer tunes the continuous knobs (supply voltages, tip-to-E1 gap, MCP voltage and position, positions of moved plates) within the bounds the planner set.",
              "Each evaluation is a full COMSOL solve: electrostatics, then particle tracing of ions launched over the emission cone. 2D axisymmetric, about 30 s each on the AWS machine.",
              "Guard added after the demo: a resumed run reuses its config and refuses to run on a different simulator backend (the reason comes on the critic slide)."])

    # 13 Checker
    s = new_slide()
    title(s, "Checker scores every simulation")
    track(s, "checker")
    image(s, "ghost_r_theta.png", 0.44, 2.0, h=2.85,
          caption="Ions at 28 to 34° fold back onto the image (ghosts).",
          alt="r(theta) plot with ghost ions at high angles landing inside the main image")
    card(s, 5.55, 2.05, 4.01, 1.15, "Scores", ["η, landing map r(θ), worst-case δθ"], outline=BLUE)
    card(s, 5.55, 3.4, 4.01, 1.45, "Catches",
         ["Crossovers and ghost ions (cap 1%)", "Unconverged or nonphysical solves"], outline=BLUE)
    source(s, "Ghost-ion rule: run 4, round 3 (job ce7a822a); commit 427f6c3.")
    notes(s, ["Timing: 25 s",
              "The checker is deterministic code run on every simulation: it builds the table of what happened to each ion, the landing map r(theta), collection eta and worst-case delta-theta.",
              "It flags designs where the image is not single-valued: crossovers, or ghost ions at high angles that slip between plates and land on top of the main image, which would make an angle ambiguous. Ghost weight is now capped at 1%.",
              "That ghost rule came from the critic: in run 4 the checker passed 0.112 deg at eta 0.713, the critic spotted the ghosts in this plot, and the real eta was about 0.55, infeasible. A critic finding became a checker rule."])

    # 14 Critic
    s = new_slide()
    title(s, "Critic rejects a result too good to be true")
    track(s, "critic")
    text(s, 0.44, 2.0, 3.2, 0.7, [[("0.60°", {"size": 40, "bold": True, "color": GREEN})]], kind="stat")
    text(s, 0.44, 2.75, 3.2, 1.6, ["at η 0.70, vs 1.08° for B0", "Checker said: valid, feasible"], size=16,
         spacing=6)
    card(s, 3.95, 2.05, 5.61, 2.0, "Critic: reject (83 s)",
         ["Rays run straight through ±140 V lenses", "Launch slopes need 4.2 keV; ions have 2 eV",
          "Time of flight fits no physics"], fill=PALE)
    text(s, 3.95, 4.25, 5.61, 0.6, [[("Cause: a resumed run used the mock simulator.", {"bold": True})],
                                    "Now a resume refuses a different backend."], size=16, spacing=2)
    source(s, "Lab Report 3 demo-1, round 2: 32 jobs on the mock backend.")
    notes(s, ["Timing: 30 s",
              "Round 2 came back at 0.60 deg with eta 0.70, much better than B0's 1.08 deg, and the checker marked it valid and feasible.",
              "The critic, with a fresh context and only the plots and claims, rejected it: the rays ran straight through the lenses, the launch slopes would need about 4.2 keV at the tip when ions have 2 eV, and the time of flight matched neither ballistic flight nor the plotted potential.",
              "Cause: the run was resumed without its config overrides, so all 32 jobs ran on the mock backend used for testing. The fix is now deterministic: a resume reuses the overrides and refuses a different backend.",
              "Pattern: the critic catches what the rules miss; then we turn the catch into a rule."])

    # 15 Demo outcome
    s = new_slide()
    title(s, "Demo outcome: the mesh was not the limit")
    cx, cy, R = 2.4, 3.05, 1.55
    shape(s, MSO_SHAPE.OVAL, cx - R, cy - R, 2 * R, 2 * R, fill=BLACK)
    r = R * 2.24 / 20
    shape(s, MSO_SHAPE.OVAL, cx - r, cy - r, 2 * r, 2 * r, fill=GREEN)
    LAYOUT_LOG.append((s._n, "diagram", cx - R, cy - R, 2 * R, 2 * R, None))
    arrow(s, cx + R + 0.08, cy - R + 0.2, cx + 0.12, cy - 0.1, color=GREEN, width=1.5)
    text(s, cx + R - 0.2, cy - R - 0.12, 1.6, 0.3, ["image: r ≈ 2 mm"], size=12, color=TEXT, kind="label")
    text(s, cx - R, cy + R + 0.08, 2 * R, 0.3, ["MCP active area: r = 20 mm"], size=12, color=GRAY,
         align=PP_ALIGN.CENTER, kind="label")
    bullets(s, 4.6, 1.7, 4.96, 2.2, ["Wide mesh: 1.45°, worse than B0's 1.08°",
                                     "Image fills 1/10 of the detector radius",
                                     "Detector pixels alone limit δθ to about 1.4°"], size=16)
    text(s, 4.6, 3.2, 4.96, 0.7, [[("Next: let the agent remove plates so the image can grow.", {"bold": True})]],
         size=16)
    source(s, "Lab Report 3 demo-1, rounds 3 and 4 (critic verdicts: dispute).")
    notes(s, ["Timing: 20 s",
              "On the real simulator, the wide mesh gave 1.45 deg at eta 0.607 (round 3) and 1.47 deg when forced to 25 mm (round 4): no better than B0.",
              "The critic disputed both rounds and found the real limit: the image only spans about 2 mm of the 20 mm MCP radius, so the 70 micrometer detector resolution alone sets delta-theta near 1.4 deg.",
              "That pointed to a structural change the optimizer cannot make: take plates out so the beam can spread. That is what the next runs test."])

    # 16 Section
    section("Does the loop beat the optimizer alone?",
            ["Timing: 5 s", "Equal budget comparisons: 500 COMSOL solves for B0 and 500 for the agent loop, same spec, collection eta at least 0.85, no screen mesh."])

    # 17 Run 5 setup
    s = new_slide()
    title(s, "Run 5: start from the as-built stack")
    b0_5 = {"e1": "LV2", "e2": "LV4", "e3": "LV3", "e4": "LV4"} | {f"e{k}": "GND" for k in range(5, 10)}
    stack(s, 0.6, 1.75, 8.8, 1.3, b0_5, defl="GND")
    stack_legend(s, 0.6, 3.45)
    cw = 2.88
    card(s, 0.44, 3.85, cw, 1.2, "5a and 5b", ["5a: joined chambers (cfg 3)", "5b: tube alone (cfg 1)"])
    card(s, 0.44 + cw + 0.24, 3.85, cw, 1.2, "B0: optimizer alone",
         ["9 plates, 4 supplies + MCP", "Tunes voltages, gap, MCP"], outline=BLUE)
    card(s, 0.44 + 2 * (cw + 0.24), 3.85, cw, 1.2, "Agent loop", ["May remove, move, rewire",
                                                                  "Saw the B0 results"], fill=PALE)
    source(s, "Both: η ≥ 0.85, 500 solves each. E2 and E4 share LV4 (Einzel lens). Not to scale.")
    notes(s, ["Timing: 35 s (hide with slide 18 if over time)",
              "Initial conditions for run 5: the as-built stack. The tip on LV1, E1 on LV2, and an Einzel lens E2-E3-E4 (E3 on LV3, E2 and E4 together on LV4). E5 to E9 are present and grounded; the MCP is on a high-voltage supply. So 9 plates, 4 low-voltage supplies plus the MCP supply.",
              "5a runs in the joined chambers (configuration 3, deflectors present and grounded, MCP far away). 5b runs in the tube chamber alone (configuration 1: no deflectors, the MCP rides on the tie rods right behind the stack).",
              "B0 tunes every voltage, the tip-to-E1 gap and the MCP within limits, 500 solves. The agent loop starts from the same stack and the same 4 supplies, may remove, move or rewire plates, and saw the B0 results. Both must collect eta at least 0.85."])

    # 18 Run 5 results
    s = new_slide()
    title(s, "Run 5: removing plates wins")
    image(s, "deck_run5.png", 0.75, 1.25, w=8.3,
          alt="Best angular resolution so far vs number of COMSOL simulations for runs 5a and 5b, B0 in blue and the agent loop in orange")
    text(s, 0.44, 4.95 - 0.12, 9.12, 0.3, [[("Agent removed E5 to E9 in both: ", {"bold": True}),
                                            ("3.0x", {"bold": True, "color": ORANGE}),
                                            (" (5a) and ", {"bold": True}),
                                            ("56x", {"bold": True, "color": ORANGE}),
                                            (" (5b) finer than B0", {"bold": True})]], size=16)
    source(s, "Source: scripts/presentation_compare.py on results/runlog.sqlite; dots are single feasible solves.")
    notes(s, ["Timing: 35 s (hide with slide 17 if over time)",
              "Read the plot: x is simulations spent, y is the best delta-theta found so far among designs that collect eta at least 0.85. Lower is better. Blue: optimizer alone. Orange: agent loop.",
              "5a: agent 0.151 deg (solve 55, round 2) vs B0 0.457 deg (solve 475): 3.0x finer. Its best keeps the B0 wiring but removes E5 to E9 and both deflectors, with the tip-to-E1 gap held to 10 to 20 mm.",
              "5b: agent 0.259 deg vs B0 14.5 deg: 56x. B0 keeps every plate and must squeeze the beam through the 5 mm bores, so the image is under 1 mm. The agent's first round already removed E5 to E9 and beat B0's final best by solve 15. Its best (round 5) also grounds E1 and moves the supplies onto E2 to E4.",
              "Cost: 26 LLM calls, $4.21 (5a); 24 calls, $3.91 (5b). Caveat: one run each, 2D model only."])

    # 19 Run 7 setup
    s = new_slide()
    title(s, "Run 7: every plate on its own supply")
    b0_7 = {f"e{k}": f"LV{k + 1}" for k in range(1, 10)}
    stack(s, 0.6, 1.75, 8.8, 1.3, b0_7, defl="X")
    stack_legend(s, 0.6, 3.45)
    card(s, 0.44, 3.9, 4.44, 1.1, "B0: optimizer alone", ["10 supplies, 9 plates; can set any plate near 0 V"],
         outline=BLUE)
    card(s, 5.12, 3.9, 4.44, 1.1, "Agent loop: cold start",
         ["Never sees B0's results; may remove, move, rewire"], fill=PALE)
    source(s, "Both: joined chambers (configuration 3), η ≥ 0.85, 500 solves each, deflectors removed. Not to scale.")
    notes(s, ["Timing: 35 s",
              "Run 7 gives B0 the strongest fixed baseline we could: the tip and all nine plates each on their own low-voltage supply, LV1 to LV10, plus the MCP high voltage. Deflectors removed. So the optimizer can effectively switch off any plate by setting it near 0 V.",
              "The agent loop gets the same chamber, the same 10 supplies and the same 500 solves, and may remove, move or rewire plates.",
              "Cold start: the agent never sees B0's results in its prompts, so it cannot copy B0's answer.",
              "We ran the agent loop twice (run A on the AWS machine, run B on the lab PC) to see how much it varies."])

    # 20 Run 7 results
    s = new_slide()
    title(s, "Run 7: agent beats B0, but varies")
    image(s, "deck_run7.png", 0.44, 1.25, w=5.35,
          alt="Run 7 best angular resolution so far vs simulations: B0 blue 0.291, agent run A orange 0.132, agent run B dashed orange 0.276")
    text(s, 6.05, 1.3, 3.5, 0.7, [[("0.132°", {"size": 40, "bold": True, "color": ORANGE})]], kind="stat")
    text(s, 6.05, 2.0, 3.5, 0.3, ["run A, 2.2x finer than B0 (0.291°)"], size=14)
    text(s, 6.05, 2.45, 3.5, 0.3, [[("Run A: tip, E1, moved E2", {"bold": True})]], size=14)
    stack(s, 6.15, 2.85, 3.3, 0.55, {"e1": "LV2", "e2": ("LV3", 5.3)}, defl=None, labels=False, names=False)
    text(s, 6.05, 3.55, 3.5, 0.3, [[("Run B: kept all 9 plates, 0.276°", {"bold": True})]], size=14)
    stack(s, 6.15, 3.95, 3.3, 0.55, {"e1": "LV2", "e2": "GND", "e3": "LV3", "e4": "GND", "e5": "GND",
                                     "e6": "LV4", "e7": "GND", "e8": "GND", "e9": ("LV5", 6.0)},
          defl=None, labels=False, names=False)
    text(s, 6.05, 4.62, 3.5, 0.45, [[("Same loop, different paths: repeat runs needed", {"bold": True})]], size=14)
    source(s, "Source: scripts/presentation_compare.py; jobs f42d7e3a (A), fb771752 (B), 5c41409a (B0).")
    notes(s, ["Timing: 40 s",
              "Run A: 0.132 deg at eta 0.898 (round 14) vs B0 0.291 deg: 2.2x finer. It passed B0's final best after 93 solves (1.1 h). Its path: round 2 removed E4 to E9; round 12 removed E3 and moved E2 back about 5 mm; rounds 13 and 14 refined. Best: tip 275 V, E1 62 V, E2 63 V, MCP -2802 V.",
              "Run B, same code and prompts: 0.276 deg, only just ahead of B0. It settled early on a structure that keeps all nine plates (tip, E1, E3, E6 and a moved E9 powered, the rest grounded), and later rounds that removed plates did worse, so it never found run A's short two-plate lens.",
              "So the loop's benefit is real but stochastic: the planner's early structural choices set which family of designs gets refined. One run each is not enough; we need repeats to report a success rate.",
              "Cost: run A 31 LLM calls, $4.74, about 0.3 h of LLM time vs about 4.6 h of COMSOL time."])

    # 21 Conclusion
    s = new_slide()
    title(s, "Conclusion")
    cw = 2.88
    card(s, 0.44, 1.35, cw, 1.9, "Change the structure",
         ["Removing plates beat tuning a fixed stack", "2.2x to 56x finer δθ than B0, η ≥ 0.85"], fill=PALE)
    card(s, 0.44 + cw + 0.24, 1.35, cw, 1.9, "Check between agents",
         ["Validator and checker block bad plans and false passes", "Critic catches the rest; catches become rules"])
    card(s, 0.44 + 2 * (cw + 0.24), 1.35, cw, 1.9, "Next",
         ["Repeat runs: the loop varies", "Re-score finalists in 3D", "Build and image the real beam"])
    text(s, 0.44, 3.55, 9.12, 0.6, [[("An agent loop that changes the structure, with code checks around it, "
                                     "found better ion optics than the optimizer alone for about $4 per run.",
                                     {"bold": True})]], size=16)
    notes(s, ["Timing: 35 s",
              "Structure matters more than tuning: in every run the agent's best design removed plates the optimizer had to keep, for 2.2x to 56x finer angular resolution at the same collection requirement and the same simulation budget.",
              "The agents are useful because they are not trusted alone: the validator and checker catch bad plans and bad scores in code, the critic catches what the rules miss, and each new catch becomes a rule.",
              "Limits: one run per setup (run 7's repeat shows the variance), and all scores are from the 2D model; Lab Report 3 found 3D delta-theta 4 to 6.5x worse, so finalists need 3D re-scoring.",
              "Next: repeat runs, a 3D check on a stronger machine, and then the real thing: imaging the nanopore beam in the lab."])

    # 22 Acknowledgments
    s = new_slide()
    title(s, "Acknowledgments")
    card(s, 0.44, 1.35, 4.44, 2.4, "ME/AM/CE 295",
         ["Prof. Chiara Daraio", "TAs: Alice Xiong, Lauren Yoon"])
    card(s, 5.12, 1.35, 4.44, 2.4, "Research",
         ["Mentors: Dvin Adalian, Prof. Michael Roukes", "Stein group, Brown University",
          "Will Davis Trust and the Student-Faculty Programs Office"])
    text(s, 0.44, 4.1, 9.12, 0.4, [[("Thank you! Questions?", {"bold": True, "color": GREEN, "size": 18})]], size=18)
    notes(s, ["Timing: 15 s",
              "Thank the course staff (Prof. Daraio, TAs Alice Xiong and Lauren Yoon), my mentors Dvin Adalian and Prof. Roukes, the Stein group at Brown, and the Will Davis Trust and SFP for funding.",
              "AI use: agents run Claude Opus 5.5 via headless Claude Code; Claude Code also helped build the tooling and this deck."])

prs.save(OUT if not SAMPLE else HERE / "Final_Presentation_sample.pptx")
json.dump(LAYOUT_LOG, open(HERE / "_layout_log.json", "w"))
print("wrote", OUT if not SAMPLE else "sample", "slides:", N[0])
