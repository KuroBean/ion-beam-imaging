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
OUT = HERE / "_build_output.pptx"   # merge_into_user_deck.py copies the changed slides into the author-edited deck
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


def stack(s, x0, y0, w, h, plates, tip="LV1", labels=True, names=True, beam=False, mcp_label="MCP", mcp_z=190.0, z1=205.0):
    """Schematic side view (not to scale). plates: {e1: 'LV2' | 'GND' | 'X' (removed), ...};
    a value may be (state, dz_mm) to show a moved plate. Deflectors are left out (not needed for the talk)."""
    z0 = -22.0
    sx = w / (z1 - z0)
    rmax = 34.0
    sy = h / (2 * rmax)
    ya = y0 + h / 2                                   # beam axis

    def X(z):
        return x0 + (z - z0) * sx

    if beam:   # beam envelope: from the tip through the bores, then spreading to the MCP
        ff = s.shapes.build_freeform(Inches(X(0)), Inches(ya))
        pts = [(13, 3.8), (125, 3.8), (mcp_z, 19), (mcp_z, -19), (125, -3.8), (13, -3.8), (0, 0)]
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
    # MCP detector
    shape(s, MSO_SHAPE.RECTANGLE, X(mcp_z), ya - 22 * sy, 4 * sx, 44 * sy, fill=BLACK)
    if labels:
        text(s, X(mcp_z + 2) - 0.35, y0 - 0.27, 0.7, 0.24, ["HV"], size=12, color=DKGREEN, bold=True,
             align=PP_ALIGN.CENTER, kind="label")
    if names:
        text(s, X(mcp_z + 2) - 0.4, y0 + h + 0.03, 0.8, 0.24, [mcp_label], size=12, color=TEXT, align=PP_ALIGN.CENTER,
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
    notes(s, ["Timing: 35 s",
              "Ion field emission (IFE): a strong field from the extractor pulls individual ions out of the liquid at a nanopore tip under 100 nm, straight into high vacuum.",
              "Electrospray goes through droplets and loses most ions; IFE goes liquid to ions directly. In one measurement 93% of emitted ions reached a detector 50 cm away.",
              "No vacuum stages, and nanopores can be made in dense arrays: a path to precise, scalable single-molecule mass spectrometry."])

    # 4 Focus the beam onto an image detector (old slides 4 and 5 combined; introduces theta, r, eta, dtheta).
    # The beam image, vacuum window and camera to the right of the MCP are the author's shapes from the old
    # slide 4; merge_into_user_deck.py copies them in. This build leaves x > 6.1 in free for them.
    s = new_slide()
    title(s, "Focus the beam onto an image detector")
    x0, y0, w0, h0, mz, z1 = 0.44, 1.7, 5.75, 1.55, 160.0, 168.0
    stack(s, x0, y0, w0, h0, {f"e{k}": "LV" for k in range(1, 10)}, beam=True, labels=False, mcp_z=mz, z1=z1)
    sx, sy, ya = w0 / (z1 + 22.0), h0 / 68.0, y0 + h0 / 2

    def X(z):
        return x0 + (z + 22.0) * sx

    axis = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(X(0)), Inches(ya), Inches(X(mz - 1)), Inches(ya))
    axis.line.color.rgb = rgb(GRAY)
    axis.line.width = Pt(1.0)
    axis.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    arrow(s, X(0), ya, X(10), ya - 17 * sy, color=DKGREEN, width=2.25)           # one emitted ion: angle theta
    text(s, X(0) + 0.24, ya - 0.31, 0.25, 0.3, [[("θ", {"bold": True})]], size=18, color=DKGREEN, kind="label")
    arrow(s, X(mz - 4), ya, X(mz - 4), ya - 18.5 * sy, color=DKGREEN, width=2.25)  # where it lands: radius r
    text(s, X(mz - 4) - 0.3, ya - 0.36, 0.22, 0.3, [[("r", {"bold": True})]], size=18, color=DKGREEN,
         align=PP_ALIGN.RIGHT, kind="label")
    text(s, 0.44, y0 - 0.33, 3.0, 0.26, [[("θ", {"bold": True, "color": DKGREEN}), (": angle the ion leaves the tip", {})]],
         size=14, kind="label")
    text(s, X(mz + 4) - 1.9, y0 - 0.33, 1.9, 0.26, [[("r", {"bold": True, "color": DKGREEN}), (": where it lands", {})]],
         size=14, align=PP_ALIGN.RIGHT, kind="label")
    cw = 4.44
    card(s, 0.44, 3.65, cw, 1.1, "Collect ions: η", ["fraction of emitted ions that land on the MCP"])
    card(s, 0.44 + cw + 0.24, 3.65, cw, 1.1, "Resolve angles: δθ",
         ["smallest change in θ we can read from r; smaller δθ = finer resolution"])
    text(s, 0.44, 4.83, 9.12, 0.3, [[("Choose voltages, positions and which plates to keep: more η, smaller δθ.",
                                      {"bold": True})]], size=16)
    source(s, "Schematic, not to scale: tip, 9 electrode plates E1 to E9, MCP detector with phosphor screen, camera.")
    notes(s, ["Timing: 45 s",
              "To understand how the emission works and to use it well, we need to see how the ions are distributed within the beam.",
              "We assume the beam spreads at about 20 degrees (a reasonable guess from prior physics), so we use electrodes to focus and magnify the image onto an MCP image detector.",
              "The MCP turns each ion into a flash of light on a phosphor screen, which a camera outside the vacuum records.",
              "Two variables: theta is the angle an ion leaves the tip; r is where it lands on the MCP. The lenses map each theta to an r, so from the image we read theta back.",
              "Two scores: eta, the fraction of ions that land on the MCP; delta-theta, the smallest change in theta we can tell apart from r (smaller is finer). They trade off: squeezing the beam keeps eta high but shrinks the image."])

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
    notes(s, ["Timing: 20 s",
              "About 10 to 15 continuous knobs plus discrete choices: which plates stay, which supply each uses, which ones move.",
              "Bayesian optimization handles the continuous part inside fixed bounds but cannot take a plate out. The agent loop owns the structure; the optimizer tunes it with COMSOL in the loop."])

    # 7 Section
    section("How the agent loop works", ["Timing: 5 s",
                                         "Running example: the Lab Report 3 demo, testing whether a wider screen mesh in front of the MCP helps."])

# 8 Agent loop diagram
s = new_slide()
title(s, "One round of the agent loop")
loop_diagram(s)
notes(s, ["Timing: 30 s",
          "Three LLM agents (green; Claude Opus 5.5) around deterministic tools (blue).",
          "One round: planner proposes, validator checks, the optimizer runs 20 to 40 COMSOL simulations, the checker scores each, and the critic judges the round from the run log. The editor builds new geometry when needed; I approve it.",
          "Design rule: LLMs only make judgment calls; anything checkable is checked by code between agent steps. Next, one slide per piece: what goes in, what comes out."])

if not SAMPLE:
    # 9 to 14: one slide per module, input -> output, with the Lab Report 3 demo as the example
    def io(s, inp, out, col):
        x, w = 0.44, 4.3
        card(s, x, 1.98, w, 1.3, "Input", inp, outline=col)
        arrow(s, x + w / 2, 3.3, x + w / 2, 3.58)
        card(s, x, 3.6, w, 1.3, "Output", out, outline=col, fill=PALE if col == GREEN else PALEBLUE)

    def example(s, head, lines, y=1.98, h=2.92):
        card(s, 5.0, y, 4.56, h, head, lines, outline=GRAY)

    EX = "Example: Lab Report 3 demo, “does a wider screen mesh help?”"

    # 9 Planner
    s = new_slide()
    title(s, "Planner: decide what to try next")
    track(s, "planner")
    io(s, ["Spec and goal from me", "Run log: results, critic verdicts"],
       ["Next study: plates, wiring, bounds", "Claims to test, or a question for me"], GREEN)
    example(s, "Example: “try a wider mesh”", ["Plan: editor adds a mesh-opening parameter, optimizer sweeps it 10 to 40 mm",
                                              "Claim: the 11 mm mesh clips wide-angle ions"], h=1.6)
    source(s, EX)
    notes(s, ["Timing: 20 s",
              "Input: my spec and goal, plus the run log. Output: the next study (which plates, which supply each uses, what bounds), with claims the round should test.",
              "When a round fails it says why: a parameter, the structure, or the spec itself; a spec problem goes to me.",
              "Example: I asked whether a wider screen mesh helps; it planned to have the editor add the mesh opening as a parameter and sweep it."])

    # 10 Validator
    s = new_slide()
    title(s, "Validator: stop bad plans before any solve")
    track(s, "validator")
    io(s, ["Planner's proposed study"], ["Pass to the optimizer, or reject with a reason"], BLUE)
    card(s, 5.0, 1.98, 4.56, 1.95, "Checks (plain code, no LLM)",
         ["Parts exist; plates keep 2.23 mm gaps", "Voltages within supply limits", "Not a near-duplicate of a past study"],
         outline=BLUE)
    text(s, 5.0, 4.1, 4.56, 0.8, ["Example: blocked a study 80% overlapping an earlier one; the planner widened its range."],
         size=14, color=GRAY)
    source(s, EX)
    notes(s, ["Timing: 15 s",
              "Plain code, run on every proposal before a single simulation is spent: parts inventory, mechanical rules, supply limits, and duplicate studies.",
              "It is cheap and certain, so the agents never have to be trusted with these rules."])

    # 11 Editor
    s = new_slide()
    title(s, "Editor: build new geometry; I approve it")
    track(s, "editor")
    io(s, ["Planner's request for new geometry", "COMSOL model tree and API docs"],
       ["Sandboxed edit script: a new model variant", "Must match the old model at defaults"], GREEN)
    w_img, h_img = image(s, "lr3_editor_0.png", 5.0, 2.0, w=4.56,
                         caption="Example: made the mesh opening a parameter, d_mesh_open (one call, 46 s).",
                         alt="COMSOL parameter table with the new d_mesh_open parameter, and the 2D geometry with the mesh line")
    for fx, fy, fw, fh in [(0.0, 0.52, 0.21, 0.07), (0.625, 0.515, 0.09, 0.08)]:
        shape(s, MSO_SHAPE.OVAL, 5.0 + fx * w_img - 0.05, 2.0 + fy * h_img - 0.04, fw * w_img + 0.1,
              fh * h_img + 0.08, line=GREEN, width=2.25)
    text(s, 5.0, 4.45, 4.56, 0.4, [[("I approve every new variant.", {"bold": True})]], size=16)
    source(s, EX)
    notes(s, ["Timing: 15 s",
              "When the plan needs geometry the model cannot express, the editor writes a sandboxed COMSOL edit from the model tree and the API docs.",
              "A new variant must reproduce the old model at its default values, and I approve it before any study uses it."])

    # 12 Optimizer + COMSOL
    s = new_slide()
    title(s, "Optimizer + COMSOL: tune and simulate")
    track(s, "optimizer")
    io(s, ["Approved structure and the planner's bounds"],
       ["20 to 40 simulated designs per round", "Each: voltages, positions, ion paths"], BLUE)
    image(s, "run5b_agent_best_trajectories.png", 5.0, 2.0, w=4.4,
          caption="Ion paths in one COMSOL simulation (shade = emission angle).",
          alt="COMSOL ion trajectories from the tip through the plates to the MCP")
    source(s, "Trajectories: run 5b agent best design (job bdffd6d3).")
    notes(s, ["Timing: 15 s",
              "Bayesian optimization tunes the continuous knobs (voltages, gaps, MCP position) inside the planner's bounds.",
              "Each evaluation is a full COMSOL simulation: fields, then ion tracing, about 30 s in 2D."])

    # 13 Checker
    s = new_slide()
    title(s, "Checker: score every simulation")
    track(s, "checker")
    io(s, ["Per-ion data: launch angle, landing point, energy, fate"],
       ["Score: worst-case δθ from r(θ)", "Pass or fail: η ≥ 0.85, one radius per angle, physics sanity"], BLUE)
    image(s, "deck_checker.png", 5.0, 2.0, w=4.56,
          caption="Example: one simulation, as the checker sees it.",
          alt="Bar chart of where ions end up (90% on the MCP) and a straight rising landing map r(theta) with dtheta 0.13 deg")
    source(s, "Checker views of the test 2 best design (job f42d7e3a).")
    notes(s, ["Timing: 20 s",
              "Plain code run on every simulation. It computes the score: from the landing map r(theta), delta-theta at each angle is the spot size divided by the slope dr/dtheta, and the score is the worst one.",
              "Pass or fail: eta at least 0.85, each radius maps back to one angle, and sanity checks (every ion accounted for, energy conserved, plate voltages as assigned, no ion still in flight)."])

    # 14 Critic
    s = new_slide()
    title(s, "Critic: judge the round like a physicist")
    track(s, "critic")
    io(s, ["Trajectory and r(θ) plots, ion fate tables", "Planner's claims for the round"],
       ["Verdict: accept, dispute or reject", "Critique and suggestions for the planner"], GREEN)
    text(s, 5.0, 1.98, 4.56, 0.3, [[("Example: too good to be true", {"bold": True})]], size=16)
    image(s, "deck_mock_traj.png", 5.0, 2.32, w=4.56,
          alt="Trajectories from the mock simulator: straight lines through charged plates")
    bullets(s, 5.0, 4.15, 4.56, 0.8, [[("0.60°: suspiciously high resolution", {"bold": True}),
                                       (" (optimizer only: 1.08°)", {})],
                                      "Cause: the run used the test (mock) simulator"], size=14, spacing=3)
    source(s, EX + " Round 2.")
    notes(s, ["Timing: 20 s",
              "A fresh-context LLM that reads the plots and fate tables and checks the planner's claims against them, then returns a verdict and suggestions.",
              "It catches what the rules miss: the checker passed 0.60 deg, suspiciously fine next to the optimizer's 1.08 deg. The critic saw the ions fly in straight lines through charged plates, which is physically impossible: a resumed run had used the mock simulator. That catch became a code check."])

    # 15 Demo outcome
    s = new_slide()
    title(s, "Example outcome: the image was too small")
    cx, cy, R = 2.4, 3.05, 1.55
    shape(s, MSO_SHAPE.OVAL, cx - R, cy - R, 2 * R, 2 * R, fill=BLACK)
    r = R * 2.24 / 20
    shape(s, MSO_SHAPE.OVAL, cx - r, cy - r, 2 * r, 2 * r, fill=GREEN)
    LAYOUT_LOG.append((s._n, "diagram", cx - R, cy - R, 2 * R, 2 * R, None))
    arrow(s, cx + R + 0.08, cy - R + 0.2, cx + 0.12, cy - 0.1, color=GREEN, width=1.5)
    text(s, cx + R - 0.2, cy - R - 0.12, 1.6, 0.3, ["image: r ≈ 2 mm"], size=12, color=TEXT, kind="label")
    text(s, cx - R, cy + R + 0.08, 2 * R, 0.3, ["MCP active area: r = 20 mm"], size=12, color=GRAY,
         align=PP_ALIGN.CENTER, kind="label")
    bullets(s, 4.6, 1.7, 4.96, 1.4, ["Wider mesh: no better than the optimizer alone", "Image fills 1/10 of the detector radius"],
            size=16)
    text(s, 4.6, 2.9, 4.96, 0.7, [[("Next: let the agent remove plates so the image can grow.", {"bold": True})]],
         size=16)
    source(s, "Lab Report 3 demo, rounds 3 and 4: 1.45° vs 1.08° for the optimizer alone.")
    notes(s, ["Timing: 15 s",
              "The critic found the real limit: the image used only a tenth of the detector radius, so the detector pixels alone capped delta-theta.",
              "That points to a structural change the optimizer cannot make: take plates out so the beam can spread. That is what the next runs test."])

    # 16 Section
    section("Does the loop beat the optimizer alone?",
            ["Timing: 5 s", "Equal budget comparisons: 500 COMSOL simulations for the optimizer and 500 for the agentic loop, same spec, collection eta at least 0.85, no screen mesh."])

    # 17 Test 1 setup (run 5b): baseline only vs agentic loop
    s = new_slide()
    title(s, "Test 1: baseline only vs agentic loop")
    b0_5 = {"e1": "LV2", "e2": "LV4", "e3": "LV3", "e4": "LV4"} | {f"e{k}": "GND" for k in range(5, 10)}
    stack(s, 0.6, 1.75, 8.8, 1.3, b0_5)
    stack_legend(s, 0.6, 3.45)
    cw = 2.88
    card(s, 0.44, 3.85, cw, 1.2, "Setup", ["Short tube, MCP 14 cm away", "500 simulations, η ≥ 0.85"])
    card(s, 0.44 + cw + 0.24, 3.85, cw, 1.2, "Baseline only",
         ["Optimizer tunes the stack", "9 plates, 4 supplies + MCP"], outline=BLUE)
    card(s, 0.44 + 2 * (cw + 0.24), 3.85, cw, 1.2, "Agentic loop", ["May remove, move, rewire",
                                                                    "Saw the baseline results"], fill=PALE)
    source(s, "The as-built stack: E2 and E4 share LV4 (Einzel lens). Not to scale.")
    notes(s, ["Timing: 30 s",
              "Test 1 starts from the as-built stack: tip on LV1, an Einzel lens E1 to E4 on LV2 to LV4, and E5 to E9 grounded. 9 plates on 4 low-voltage supplies plus the MCP supply, in the short tube with the MCP 14 cm away.",
              "Baseline only: the Bayesian optimizer tunes every voltage and gap of this fixed stack for 500 simulations.",
              "Agentic loop: same supplies and budget, may remove, move or rewire plates, and saw the baseline's results. Both must collect eta at least 0.85."])

    # 18 Test 1 results
    s = new_slide()
    title(s, "Test 1: fewer plates, 56x finer")
    image(s, "deck_run5b.png", 0.44, 1.3, w=4.45,
          alt="Test 1 best angular resolution so far vs simulations: baseline only blue 14.5, agentic loop orange 0.259")
    image(s, "deck_traj_run5b.png", 4.96, 1.3, w=4.6,
          alt="Side views of the test 1 best designs: baseline beam squeezed to a millimeter, agentic loop beam spread over the MCP")
    source(s, "Short tube, η ≥ 0.85. Best designs: jobs 2b559c41 (baseline only), bdffd6d3 (agentic loop).")
    notes(s, ["Timing: 25 s",
              "Left: best delta-theta found so far vs simulations spent; lower is better. Blue: baseline only; orange: agentic loop.",
              "With the MCP only 14 cm away, the baseline has to squeeze the beam through all nine plates: the image is under a millimeter and delta-theta is 14.5 deg.",
              "The agentic loop removed E5 to E9 in its first round and passed the baseline's final best by simulation 15. Its best: 0.259 deg, 56x finer."])

    # 19 Test 2 setup (run 7): optimizer only vs agentic loop
    s = new_slide()
    title(s, "Test 2: optimizer only vs agentic loop")
    b0_7 = {f"e{k}": f"LV{k + 1}" for k in range(1, 10)}
    stack(s, 0.6, 1.75, 8.8, 1.3, b0_7)
    stack_legend(s, 0.6, 3.45)
    card(s, 0.44, 3.9, 4.44, 1.1, "Optimizer only", ["Every plate on its own supply (10); can set any plate near 0 V"],
         outline=BLUE)
    card(s, 5.12, 3.9, 4.44, 1.1, "Agentic loop: cold start",
         ["Never sees the optimizer's results; may remove, move, rewire"], fill=PALE)
    source(s, "Both: joined chambers (MCP 41 cm away), η ≥ 0.85, 500 simulations each. Not to scale.")
    notes(s, ["Timing: 25 s",
              "Test 2 gives the optimizer the strongest fixed setup: the tip and all nine plates each on their own supply, LV1 to LV10. It can effectively switch off a plate by setting it near 0 V.",
              "The agentic loop gets the same chamber, supplies and budget, but starts cold: it never sees the optimizer's results.",
              "We ran the agentic loop twice, run A and run B, to see how much it varies."])

    # 20 Test 2 results
    s = new_slide()
    title(s, "Test 2: agentic loop wins, but varies")
    image(s, "deck_run7.png", 0.44, 1.3, w=5.5,
          alt="Test 2 best angular resolution so far vs simulations: optimizer only blue 0.291, agentic loop run A orange 0.132, run B dashed orange 0.276")
    xs, ws = 6.2, 3.36
    text(s, xs, 1.35, ws, 0.65, [[("0.132°", {"size": 40, "bold": True, "color": ORANGE})]], kind="stat")
    text(s, xs, 2.05, ws, 0.5, ["run A: 2.2x finer than the optimizer only (0.291°)"], size=14)
    text(s, xs, 2.7, ws, 0.5, [[("0.276°", {"size": 28, "bold": True, "color": ORANGE})]], kind="stat")
    text(s, xs, 3.25, ws, 0.3, ["run B (repeat): just beats it"], size=14)
    text(s, xs, 3.8, ws, 1.0, [[("Same loop, different paths: early structure choices decide the result.",
                                 {"bold": True})]], size=16)
    source(s, "Jobs 5c41409a (optimizer only), f42d7e3a (run A), fb771752 (run B).")
    notes(s, ["Timing: 25 s",
              "Run A: 0.132 deg, 2.2x finer than the optimizer's 0.291 deg; it passed the optimizer's final best after 93 simulations.",
              "Run B, same code and prompts: 0.276 deg, only just ahead.",
              "So the benefit is real but stochastic. We need repeat runs to report a success rate, not a single best."])

    # 21 Test 2 trajectories
    s = new_slide()
    title(s, "Test 2: run A's short lens spreads the beam")
    image(s, "deck_traj_run7.png", 0.44, 1.28, w=9.12,
          alt="Side views of the test 2 best designs: optimizer only with 9 powered plates, agentic loop run A with 2 plates, run B with 9 plates")
    source(s, "Dark green: powered plate; gray: grounded; black bar: MCP active area (r = 20 mm).")
    notes(s, ["Timing: 25 s",
              "The optimizer kept all nine plates powered; its beam stays narrow and uses about half the detector.",
              "Run A removed all but E1 and E2 and moved E2 back: a short lens that lets the beam spread to fill the detector, so each angle gets more room.",
              "Run B settled early on a design that keeps all nine plates, and later rounds that removed plates did worse, so it never found run A's design."])

    # 21 Conclusion: ends on the talk's message (author's practice-run wording)
    s = new_slide()
    title(s, "Conclusion: the best of both worlds")
    cw, gap, y, h = 2.72, 0.48, 1.4, 1.75
    xs = [0.44 + k * (cw + gap) for k in range(3)]
    card(s, xs[0], y, cw, h, "LLM agents", ["Make the discrete design choices", "Physical reasoning gives good starting points"],
         fill=PALE)
    text(s, xs[0] + cw, y + h / 2 - 0.25, gap, 0.5, [[("+", {"size": 28, "bold": True, "color": DKGREEN})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, kind="label")
    card(s, xs[1], y, cw, h, "Bayesian optimizer", ["Tunes the continuous knobs", "Improves on the agents' starting points"],
         outline=BLUE, fill=PALEBLUE)
    arrow(s, xs[1] + cw + 0.06, y + h / 2, xs[2] - 0.06, y + h / 2, width=1.75)
    card(s, xs[2], y, cw, h, "Best beam image", ["2.2x to 56x finer δθ than the optimizer only",
                                                 "Passed its final best within 15 to 93 of 500 simulations"],
         outline=ORANGE, head_color=ORANGE)
    text(s, 0.44, 3.4, 9.12, 0.3, ["Still stochastic: two identical test 2 loops reached 0.132° and 0.276°."], size=14,
         color=GRAY)
    box(s, 0.44, 3.95, 9.12, 0.95, outline=GREEN, fill=PALE, width=1.5)
    text(s, 0.64, 3.95, 8.72, 0.95, [[("Agents + optimizer: better designs, found faster, than the optimizer alone.",
                                      {"bold": True})]], size=20, color=DKGREEN, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    source(s, "Tests 1 and 2 (run A); η ≥ 0.85; 2D model. Next: repeat runs for a success rate, 3D check, image the real beam.")
    notes(s, ["Timing: 30 s",
              "So what did we accomplish? We brought together the best of both worlds: the LLM agents and the Bayesian optimizer.",
              "The agents decide the discrete design choices and use physical reasoning to give the optimizer good starting points; the optimizer improves on them, giving the design with the best beam image.",
              "There is still some stochasticity in the LLMs' behavior, but the loop optimizes better and faster than the optimizer by itself.",
              "If asked: in test 1 and test 2 run A the agentic loop passed the optimizer's final best after 15 and 93 of 500 simulations. Next steps are repeat runs, a 3D check and imaging the real beam."])

    # 22 Acknowledgments
    s = new_slide()
    title(s, "Acknowledgments")
    card(s, 0.44, 1.35, 4.44, 2.4, "ME/AM/CE 295",
         ["Prof. Chiara Daraio", "TAs: Alice Xiong, Lauren Yoon"])
    card(s, 5.12, 1.35, 4.44, 2.4, "Research",
         ["Mentors: Dvin Adalian, Prof. Michael Roukes", "Stein group, Brown University",
          "Will Davis Trust and the Student-Faculty Programs Office"])
    text(s, 0.44, 4.1, 9.12, 0.4, [[("Thank you! Questions?", {"bold": True, "color": GREEN, "size": 18})]], size=18)
    notes(s, ["Timing: 10 s",
              "Thank the course staff, my mentors, the Stein group at Brown, and the Will Davis Trust and SFP for funding.",
              "AI use: agents run Claude Opus 5.5 via headless Claude Code; Claude Code also helped build the tooling and this deck."])

prs.save(OUT if not SAMPLE else HERE / "Final_Presentation_sample.pptx")
json.dump(LAYOUT_LOG, open(HERE / "_layout_log.json", "w"))
print("wrote", OUT if not SAMPLE else "sample", "slides:", N[0])
