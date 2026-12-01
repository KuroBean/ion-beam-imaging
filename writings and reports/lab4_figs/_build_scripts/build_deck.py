"""Build writings and reports/Lab_Report_4_demo.pptx (Minimal Green style) and the agent-diagram PNG.

Run from the repo root:  <scratch venv python> build_deck.py
"""
import json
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
FIG = ROOT / "lab4_figs"
OUT = ROOT / "Lab_Report_4_demo.pptx"
FONT = "Proxima Nova"
TEXT, GREEN, DKGREEN, PALE, GRAY, MINT = "202729", "4BA173", "284E3F", "EDF6F1", "666666", "63D297"
LAYOUT_LOG = []          # (slide, kind, x, y, w, h, min_pt) for the geometry check


def rgb(h):
    return RGBColor.from_string(h)


import shutil
shutil.copyfile("exports/run7-pc/b0_best_5c41409a/plots/trajectories.png", FIG / "run7_b0_best_trajectories.png")
shutil.copyfile("exports/run5a/compare_b0_agent.png", FIG / "run5a_compare_original.png")
_im = Image.open("exports/run5a/compare_b0_agent.png")
_im.crop((0, 66, 795, 712)).save(FIG / "run5a_best_so_far_crop.png")
_im.crop((1540, 134, 2240, 712)).save(FIG / "run5a_vs_eta_crop.png")

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(10), Inches(5.625)
BLANK = prs.slide_layouts[6]
N = [0]


def new_slide():
    s = prs.slides.add_slide(BLANK)
    N[0] += 1
    s._n = N[0]
    return s


def log(s, kind, x, y, w, h, pt=None):
    LAYOUT_LOG.append((s._n, kind, x, y, w, h, pt))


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


def bullets(s, x, y, w, h, items, size=16):
    tb = text(s, x, y, w, h, items, size=size, spacing=8)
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
    # slide number, bottom right
    text(s, 8.96, 5.16, 0.6, 0.25, [str(s._n)], size=10, color=GRAY, align=PP_ALIGN.RIGHT, kind="footer")


def source(s, t):
    text(s, 0.44, 5.14, 8.3, 0.25, [t], size=10, color=GRAY, kind="footer")


def rule(s):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, Inches(3.28), prs.slide_width, Inches(3.28))
    ln.line.color.rgb = rgb(MINT)
    ln.line.width = Pt(1.5)


def box(s, x, y, w, h, outline=GREEN, width=1.25, fill=None, dash=False, radius=0.08):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius / min(w, h)
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    sh.line.color.rgb = rgb(outline)
    sh.line.width = Pt(width)
    if dash:
        sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    log(s, "box", x, y, w, h)
    return sh


def card(s, x, y, w, h, head, lines, fill=None, head_size=16, body_size=14):
    box(s, x, y, w, h, fill=fill)
    paras = [[(head, {"size": head_size, "bold": True})]] + [[(l, {"size": body_size})] for l in lines]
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


def placeholder(s, x, y, w, h, msg):
    box(s, x, y, w, h, outline=GRAY, dash=True)
    text(s, x + 0.2, y + h / 2 - 0.3, w - 0.4, 0.6, [msg], size=14, color=GRAY, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE, kind="card")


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
    s.notes_slide.notes_text_frame.text = "\n".join("- " + l for l in lines)


def section(t, note):
    s = new_slide()
    text(s, 0.56, 2.45, 8.9, 0.75, [t], size=32, anchor=MSO_ANCHOR.BOTTOM, kind="title")
    rule(s)
    notes(s, note)
    return s


# ---------------------------------------------------------------- agent design diagram (shared spec)
BW, BH = 2.35, 0.66
CX = {"A": 0.44, "B": 3.825, "C": 7.21}
RY = {1: 1.30, 2: 2.24, 2.5: 2.71, 3: 3.18, 4: 4.12}
NODES = {  # key: (col, row, heading, subtitle, style)
    "human": ("A", 1, "Human (author)", "Sets spec, approves edits", "human"),
    "planner": ("B", 1, "Planner agent (LLM)", "Proposes layout + bounds", "llm"),
    "critic": ("C", 1, "Critic agent (LLM)", "Judges runs from the plots", "llm_hi"),
    "editor": ("A", 3, "Editor agent (LLM)", "Writes geometry variants", "llm"),
    "validator": ("B", 2, "Constraint validator", "Checks parts and gaps", "tool"),
    "runlog": ("C", 2.5, "Run log", "SQLite results + plots", "state"),
    "optimizer": ("B", 3, "Optimizer (Bayesian)", "Tunes voltages, positions", "tool"),
    "simulator": ("B", 4, "Simulator (COMSOL)", "Fields + ion tracing", "tool"),
    "checker": ("C", 4, "Checker", "Scores η, r(θ), δθ, ghosts", "tool"),
}


def nb(k):
    c, r, *_ = NODES[k]
    return CX[c], RY[r], BW, BH


def edge(k, side):
    x, y, w, h = nb(k)
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h),
            "tl": (x + 0.25, y), "bl": (x + 0.25, y + h), "tr": (x + w - 0.25, y), "br": (x + w - 0.25, y + h)}[side]


EDGES = [  # (from, side, to, side, both, label, label box x, y, w, align)
    ("human", "r", "planner", "l", True, "spec /\nescalate", 2.85, 1.26, 0.9, "c"),
    ("planner", "r", "critic", "l", True, "claims /\nverdict", 6.24, 1.26, 0.9, "c"),
    ("planner", "b", "validator", "t", False, "proposal", 5.08, 1.97, 1.2, "l"),
    ("validator", "b", "optimizer", "t", False, "bounds", 5.08, 2.91, 1.2, "l"),
    ("optimizer", "b", "simulator", "t", True, "params / results", 5.08, 3.85, 1.4, "l"),
    ("simulator", "r", "checker", "l", False, "per-ion\ndata", 6.24, 4.04, 0.9, "c"),
    ("checker", "t", "runlog", "b", False, "metrics, plots", 8.47, 3.62, 1.1, "l"),
    ("runlog", "t", "critic", "b", False, "evidence", 8.47, 2.22, 1.1, "l"),
    ("runlog", "l", "planner", "br", False, "history", 6.25, 2.95, 0.8, "l"),
    ("planner", "bl", "editor", "tr", False, "new\ngeometry", 2.0, 2.18, 0.85, "r"),
    ("editor", "t", "human", "b", False, "variant for\napproval", 0.44, 2.35, 1.1, "r"),
    ("editor", "br", "simulator", "l", False, "approved\nvariant", 1.95, 4.12, 1.0, "r"),
]
STYLE = {  # outline, width, fill, dash
    "human": (TEXT, 1.25, None, True), "llm": (GREEN, 2.25, None, False), "llm_hi": (GREEN, 2.25, PALE, False),
    "tool": (DKGREEN, 1.0, None, False), "state": (GRAY, 1.25, None, False),
}


def diagram_pptx(s):
    for k, (c, r, head, sub, st) in NODES.items():
        x, y, w, h = nb(k)
        o, wd, f, d = STYLE[st]
        box(s, x, y, w, h, outline=o, width=wd, fill=f, dash=d)
        text(s, x + 0.04, y + 0.07, w - 0.08, h - 0.1, [[(head, {"size": 14, "bold": True})], [(sub, {"size": 12})]],
             align=PP_ALIGN.CENTER, spacing=1, kind="card")
    for a, sa, b, sb, both, lab, lx, ly, lw, al in EDGES:
        (x1, y1), (x2, y2) = edge(a, sa), edge(b, sb)
        arrow(s, x1, y1, x2, y2, both=both)
        lines = lab.split("\n")
        text(s, lx, ly, lw, 0.2 * len(lines) + 0.05, lines, size=12, color=GRAY, spacing=0,
             align={"c": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT}[al], kind="label")
    # legend
    ly = 4.86
    items = [("LLM agent", "llm"), ("deterministic tool", "tool"), ("shared state", "state"), ("human checkpoint", "human")]
    x = 0.44
    for lab, st in items:
        o, wd, f, d = STYLE[st]
        box(s, x, ly + 0.02, 0.3, 0.16, outline=o, width=wd, fill=f, dash=d, radius=0.03)
        text(s, x + 0.38, ly - 0.02, 1.7, 0.24, [lab], size=10, color=GRAY, kind="caption")
        x += 2.2


def diagram_png(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    plt.rcParams["font.family"] = ["Proxima Nova", "Arial"]
    W, H = 9.30, 4.02
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0.35, 0.35 + W)
    ax.set_ylim(1.18 + H, 1.18)
    ax.axis("off")
    for k, (c, r, head, sub, st) in NODES.items():
        x, y, w, h = nb(k)
        o, wd, f, d = STYLE[st]
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", fc="#" + f if f else "white",
                                    ec="#" + o, lw=wd, ls="--" if d else "-"))
        ax.text(x + w / 2, y + 0.24, head, ha="center", va="center", fontsize=12.5, fontweight="bold", color="#" + TEXT)
        ax.text(x + w / 2, y + 0.47, sub, ha="center", va="center", fontsize=10.5, color="#" + TEXT)
    for a, sa, b, sb, both, lab, lx, ly, lw, al in EDGES:
        (x1, y1), (x2, y2) = edge(a, sa), edge(b, sb)
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>", mutation_scale=10,
                                     color="#" + DKGREEN, lw=1.1, shrinkA=0, shrinkB=0))
        hx = {"c": lx + lw / 2, "l": lx, "r": lx + lw}[al]
        ax.text(hx, ly, lab, ha={"c": "center", "l": "left", "r": "right"}[al], va="top", fontsize=10,
                color="#" + GRAY, linespacing=1.05)
    x = 0.44
    for lab, st in [("LLM agent", "llm"), ("deterministic tool", "tool"), ("shared state", "state"), ("human checkpoint", "human")]:
        o, wd, f, d = STYLE[st]
        ax.add_patch(FancyBboxPatch((x, 4.95), 0.3, 0.16, boxstyle="round,pad=0,rounding_size=0.03",
                                    fc="#" + f if f else "white", ec="#" + o, lw=wd, ls="--" if d else "-"))
        ax.text(x + 0.38, 5.03, lab, va="center", fontsize=9.5, color="#" + GRAY)
        x += 2.2
    fig.savefig(path, dpi=250, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- slides
# 1 Title
s = new_slide()
text(s, 0.5, 2.1, 9.0, 1.1, ["Agentic design of ion optics for imaging a nanopore ion beam"], size=31,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, kind="title")
rule(s)
text(s, 0.5, 3.5, 9.0, 0.9, ["Kensuke Shimojo", "AM/ME/CE 295, Lab Report 4 demo, Nov 29, 2026"], size=18,
     align=PP_ALIGN.CENTER, kind="text")
notes(s, ["Timing: 20 s",
          "Two weeks since Lab Report 3: three findings in this deck.",
          "Run 7: agent loop vs optimizer alone (B0) at the same 500-solve budget.",
          "Run 4: the critic finds ghost ions that the deterministic checker passed.",
          "Runs 5a and 5b: the agent starts from the as-built full lens stack and restructures it."])

# 2 Agent design
s = new_slide()
title(s, "Agent loop: plan, simulate, critique")
image(s, "agent_design_diagram_lr3.png", 0.44, 1.2, h=3.9,
      alt="Agent design diagram from Lab Report 3: planner, critic and editor agents around validator, optimizer, simulator, checker and run log")
notes(s, ["Timing: 45 s",
          "Same diagram as Lab Report 3. Three LLM agents (planner, critic, editor; Opus 5.5 via headless Claude Code) around deterministic tools.",
          "The planner proposes a layout (which plates are present, moved, wired to which supply) plus bounds; the validator checks it; the Bayesian optimizer tunes voltages and positions with COMSOL in the loop.",
          "The checker scores every solve: collection eta, mapping r(theta), worst-case resolution dtheta, and since run 4 a ghost-ion check.",
          "The critic sees the plots and the planner's claims with a fresh context and can accept, dispute or reject a round (the critic is the story of slides 10 and 11).",
          "Code changes since LR3: ghost check in the checker, 10 LV channels option, cold-start mode, supervisor for long unattended runs."])

# 3 Section
section("Agent vs optimizer at equal budget (run 7)",
        ["Timing: 5 s", "First controlled comparison: same chamber, same spec, same number of COMSOL solves."])

# 4 Run 7 setup
s = new_slide()
title(s, "Run 7: same chamber, same 500 solves")
cw, gap = 2.88, 0.24
card(s, 0.44, 1.35, cw, 2.2, "Shared rules", ["Joined chambers (cfg 3)", "No screen mesh", "Collect η ≥ 0.85",
                                              "2D COMSOL, 500 solves each"])
card(s, 0.44 + cw + gap, 1.35, cw, 2.2, "B0: optimizer alone",
     ["All 9 plates in place", "Each plate on its own supply (10 LV)", "Tunes voltages and positions"])
card(s, 0.44 + 2 * (cw + gap), 1.35, cw, 2.2, "Agent loop", ["Cold start: sees no B0 results",
                                                           "May remove, move, rewire plates", "Optimizer inside each round"],
     )
text(s, 0.44, 3.85, 9.12, 0.4, [[("Question: does choosing the structure beat tuning a fixed structure?",
                                  {"bold": True})]], size=16, kind="text")
source(s, "Config: config/exp_c3_nomesh_lv10.yaml; B0 entry c3_asbuilt_allplates_nomesh_lv10")
notes(s, ["Timing: 40 s",
          "Both arms: cfg 3 (chambers joined), no screen mesh (transmission 1, so eta = fraction on the MCP), eta_min 0.85, extraction 120 to 300 V, 2D axisymmetric COMSOL, 500 solves.",
          "B0 is the strongest fixed baseline we could give it: every plate (tip + E1 to E9) on its own LV channel, LV1 to LV10, so the optimizer can effectively switch any plate to ~0 V; deflectors removed.",
          "The agent ran cold-start: no B0 table in its prompts, so it could not copy B0's answer.",
          "B0 ran on the lab PC, agent on the AWS machine; both used the same spec hash 672f8301. Solver time: 4.65 h (B0) vs 4.63 h (agent)."])

# 5 Run 7 result
s = new_slide()
title(s, "Agent reaches 2.2x finer resolution")
image(s, "run7_best_so_far.png", 0.44, 1.3, w=5.75,
      caption="Best feasible worst-case δθ so far (η ≥ 0.85); dots are individual feasible solves.",
      alt="Run 7 best-so-far worst-case angular resolution vs COMSOL solve number for B0 and the agent")
text(s, 6.55, 1.35, 3.0, 0.78, [[("0.132°", {"size": 40, "bold": True, "color": GREEN})]], kind="stat")
text(s, 6.55, 2.2, 3.0, 2.6, ["agent best δθ at η 0.898",
                                "B0 best: 0.291° at η 0.867",
                                [("Passes B0's final best at solve 93 (1.1 h)", {"bold": True})],
                                "31 LLM calls, $4.74"], size=16, spacing=10)
source(s, "Source: scripts/compare_b0_agent.py; results/runs/run-7-c3-nomesh-lv10-cold/report/compare_b0_agent_aws.md")
notes(s, ["Timing: 45 s",
          "Final bests at eta >= 0.85: agent 0.132 deg (eta 0.898, job f42d7e3a, solve 472) vs B0 0.291 deg (eta 0.867, job 5c41409a, solve 469). Ratio 2.21x.",
          "The agent passes B0's final best at solve 93 (1.10 h); B0 needed 219 solves to get within 10% of its own final best.",
          "Feasible solves: B0 346/500, agent 213/500. The agent spends solves on exploratory layouts that fail.",
          "LLM overhead: 31 calls, $4.74, 0.30 h of call time on top of ~4.6 h of solver time for each arm.",
          "Caveat: one run each; 2D only; no 3D re-scoring yet."])

# 6 Higher collection
s = new_slide()
title(s, "Agent stays ahead at higher collection")
image(s, "run7_vs_eta.png", 0.44, 1.3, h=3.45,
      caption="Final best δθ when the run must also reach η ≥ x.",
      alt="Final best resolution vs required collection for B0 and the agent")
bullets(s, 5.0, 1.5, 4.5, 1.9, ["η ≥ 0.90: 0.138° vs 0.367°", "η ≥ 0.95: 0.207° vs 0.449°",
                                "η ≥ 0.98: 0.545° vs 9.95°"], size=16)
text(s, 5.0, 3.6, 4.5, 0.6, [[("Agent's lead grows as the collection requirement tightens.", {"bold": True})]],
     size=16, kind="text")
source(s, "Source: compare_b0_agent_aws.md, tightened-collection table (agent vs B0)")
notes(s, ["Timing: 35 s",
          "Same 500 solves each, filtered after the fact to solves with eta >= 0.90, 0.95, 0.98.",
          "At 0.98 B0's best is 9.95 deg (job 54d95ec6), essentially no usable image; the agent still holds 0.545 deg (job bff60539, eta 1.000).",
          "The agent first beats B0's best at each level at solves 60 (0.90), 196 (0.95), 164 (0.98)."])

# 7 Best designs side by side
s = new_slide()
title(s, "Run 7 best designs side by side")
image(s, "run7_b0_best_trajectories.png", 0.44, 1.35, w=4.4,
      alt="Run 7 B0 best trajectories: beam squeezed through all nine plates, image to about 10 mm")
text(s, 0.44, 4.08, 4.4, 0.6, [[("B0: all 9 plates, tuned", {"bold": True})], "0.291° at η 0.867"], size=14, spacing=2)
image(s, "run7_agent_best_trajectories.png", 5.16, 1.35, w=4.4,
      alt="Agent best design ion trajectories: tip, E1 and moved E2 only, rays spread over the MCP")
text(s, 5.16, 4.08, 4.4, 0.6, [[("Agent: tip, E1, moved E2; rest removed", {"bold": True})], "0.132° at η 0.898"],
     size=14, spacing=2)
source(s, "Trajectories: results/<job>/plots/trajectories.png (shade = launch angle)")
notes(s, ["Timing: 35 s",
          "Agent best (round 14): tip on LV1 275 V, E1 on LV2 62 V, E2 moved next to E1 on LV3 63 V; E3 to E9 and both deflectors removed; MCP front -2802 V; lens_gap 14.6 mm.",
          "Near point projection: rays leave the short lens almost straight and spread over most of the 20 mm MCP radius, so dr/dtheta is large and dtheta small.",
          "B0 cannot remove plates; the 5 mm plate bores along the full stack constrain the beam.",
          "B0 best (job 5c41409a, exported from the lab PC): the beam crosses over several times inside the nine-plate stack and lands within about 10 mm on the MCP."])

# 8 Rounds
s = new_slide()
title(s, "Planner strips the stack round by round")
image(s, "run7_rounds.png", 0.44, 1.3, h=3.55, alt="Best run of each of the 15 agent rounds in run 7")
bullets(s, 5.75, 1.4, 3.81, 3.3, ["Round 1: all plates kept, η 0.08",
                                  "Round 2: removes E4 to E9, 0.317°",
                                  "Round 12: removes E3, moves E2, 0.141°",
                                  "Round 14: best, 0.132° at η 0.898"], size=16)
source(s, "Source: results/runs/run-7-c3-nomesh-lv10-cold/report/rounds.png and transcript.md")
notes(s, ["Timing: 40 s",
          "15 rounds, 20 to 40 solves each. Each dot is the best solve of one optimizer study the planner proposed.",
          "Round 1 kept all plates and wired only tip, E1, E5: best eta 0.083, infeasible (critic disputed).",
          "Round 2 removed E4 to E9 and the deflectors (Einzel-like E1 to E3): first feasible, 0.317 deg at eta 0.924.",
          "Rounds 3 to 11 explored moving E3, E9, E4; round 11 dropped to eta 0.083 again (critic disputed).",
          "Round 12 removed E3 and moved E2 next to E1: 0.141 deg; rounds 13 to 15 refined to 0.132 deg.",
          "Critic: 5 accepts, 10 disputes. Disputed rounds still count toward the best only if feasible; critic-rejected ones do not."])

# 9 Section
section("The critic finds ghost ions (run 4)",
        ["Timing: 5 s", "Where the system broke: a feasible score that was not physically meaningful."])

# 10 Ghost discovery
s = new_slide()
title(s, "Critic catches ghost ions the checker passed")
image(s, "ghost_r_theta.png", 0.44, 1.3, w=5.5,
      caption="Rejected design (run 4, round 3): 28 to 34° ions fold back onto the image.",
      alt="r(theta) of the rejected design: monotonic 0 to 20 degrees, then 28 to 34 degree ions land at 0.6 to 12 mm")
card(s, 6.2, 1.3, 3.36, 1.25, "Checker: feasible", ["0.112° at η 0.713", "Monotonic over 0 to 20° only"])
card(s, 6.2, 2.75, 3.36, 1.6, "Critic: reject", ["Ions at 28 to 34° land at 0.6 to 12 mm, inside the image",
                                                 "About 0.16 of η is ghosts"])
source(s, "Source: results/runs/run-4-cfg1-nomesh/report/transcript.md, round 3 critic (62 s, $0.24); job ce7a822a")
notes(s, ["Timing: 50 s",
          "Run 4: cfg 1 (tube chamber alone), no screen mesh, eta_min 0.6, 400 solves. Round 3 best: 0.112 deg, eta 0.713, checker said valid and feasible.",
          "The checker tests monotonicity only over the contiguous range of angles that land (0 to 20 deg here). 22 to 26 deg hit electrodes, so the range stopped.",
          "But 28, 30, 32, 34 deg ions slip between plates and land at r = 0.56, 12.0, 6.92, 8.24 mm, on top of the 1, 16, 9, 11 deg ions. An ion at 12 mm could be from 16 or 30 deg.",
          "Those ghost ions were still counted in eta: about 0.16 of the weight. The single-valued image alone gives eta about 0.55, below 0.6, so the design is infeasible.",
          "The critic found this from the r(theta) plot and the landing histogram, with no instruction to look for it. It also flagged ions nearly stopping in E3 (+266 V vs 270 eV)."])

# 11 Fix
s = new_slide()
title(s, "Fix: count only the main image in η")
image(s, "ghost_landing.png", 0.44, 1.3, w=4.8,
      caption="Rejected design: ghost bars at 0.6, 6.9, 8.2, 12.0 mm.",
      alt="Landing radius histogram of the rejected design with extra ghost bars")
bullets(s, 5.55, 1.4, 4.0, 2.4, ["η counts the single-valued main image only",
                                 "Ghost weight capped at 1% (max_ghost_frac)",
                                 "Recheck: run 2's 0.088° best became infeasible (η 0.551)"], size=16)
text(s, 5.55, 3.95, 4.0, 0.8, [[("A critic finding became a deterministic checker rule.", {"bold": True})]], size=16)
source(s, "Fix: commit 427f6c3 (src/ionopt/checker.py, spec.tolerances.max_ghost_frac, tests/test_checker.py)")
notes(s, ["Timing: 40 s",
          "Fix in the checker (commit 427f6c3): eta now counts only the main, single-valued image; landed weight outside it (ghosts) must be at most 1% (spec.tolerances.max_ghost_frac 0.01).",
          "All stored runs were rescored with `ionopt recheck`. Run 2's previous best 0.0879 deg became infeasible (main-image eta 0.551 < 0.6). Rechecked bests: cfg 1 no mesh 0.116 deg, cfg 3 no mesh 0.0915 deg.",
          "Lesson for evaluation (template C2): the critic is most useful where the checker's rules are incomplete; once it finds a failure mode, move it into the deterministic checker so it no longer depends on the LLM.",
          "Runs 5 and 7 were scored with the fixed checker."])

# 12 Section
section("Building on the full lens stack (runs 5a, 5b)",
        ["Timing: 5 s", "Both runs: B0 keeps the as-built stack; the agent may restructure it. eta_min 0.85, no mesh, 500 solves each."])

# 13 Run 5a
s = new_slide()
title(s, "Run 5a: agent passes B0 by solve 55")
image(s, "run5a_best_so_far_crop.png", 0.44, 1.3, h=3.5,
      caption="Original colors: B0 blue, agent orange; η ≥ 0.85.",
      alt="Run 5a best-so-far worst-case resolution vs solve number, B0 blue and agent orange")
text(s, 5.2, 1.35, 4.3, 0.78, [[("3.0x", {"size": 40, "bold": True, "color": GREEN})]], kind="stat")
text(s, 5.2, 2.2, 4.3, 2.6, ["finer than B0 at η ≥ 0.85",
                               "0.151° vs 0.457° (both η 0.867)",
                               [("Agent's best at solve 55 (1.05 h); B0's at solve 475 (12 h)", {"bold": True})],
                               "26 LLM calls, $4.21"], size=16, spacing=10)
source(s, "Source: exports/run5a/compare_b0_agent.md (run on the lab PC; cfg 3, no mesh, η ≥ 0.85)")
notes(s, ["Timing: 45 s",
          "Run 5 (5a): cfg 3, no mesh, eta_min 0.85, 500 solves each, run on the lab PC. B0 entry c3_asbuilt_einzel_nomesh: tip LV1, E1 LV2, Einzel E2-E3-E4 (E3 LV3, E2+E4 LV4), other plates present and grounded. Agent not cold-start (saw B0 results).",
          "Final bests: agent 0.151 deg (job ccf40f76, solve 55, eta 0.867) vs B0 0.457 deg (job 6c246a3b, solve 475, eta 0.867): 3.03x.",
          "Tightened collection: eta >= 0.90: 0.164 vs 0.730; 0.95: 0.209 vs 1.311; 0.98: 0.304 vs 1.526.",
          "Wall time: B0 12.6 h, agent 9.4 h (lab PC is slower than AWS). Feasible solves: B0 278, agent 181. LLM: 26 calls, $4.21, 0.28 h.",
          "Plot kept in its original colors: only the PNG was exported, not the run log, so it was not regenerated in the deck palette.",
          "TODO (author): agent best layout for 5a (which plates were removed) from the lab PC transcript."])

# 14 Run 5b designs
s = new_slide()
title(s, "Run 5b: removing plates frees the beam")
image(s, "run5b_b0_best_trajectories.png", 0.44, 1.35, w=4.4,
      alt="Run 5b B0 best trajectories: beam held inside the 5 mm plate bores, tiny image")
text(s, 0.44, 4.08, 4.4, 0.6, [[("B0: all 9 plates, Einzel E2 to E4", {"bold": True})], "14.5° at η 0.924"],
     size=14, spacing=2)
image(s, "run5b_agent_best_trajectories.png", 5.16, 1.35, w=4.4,
      alt="Run 5b agent best trajectories: E5 to E9 removed, rays spread to 17 mm on the MCP")
text(s, 5.16, 4.08, 4.4, 0.6, [[("Agent: E1 grounded, E5 to E9 removed", {"bold": True})], "0.259° at η 0.867"],
     size=14, spacing=2)
source(s, "Run 5b: cfg 1, no mesh, η ≥ 0.85; jobs 2b559c41 (B0) and bdffd6d3 (agent, round 5)")
notes(s, ["Timing: 45 s",
          "Run 5b: cfg 1 (tube chamber alone, MCP rides on the tie rods behind the stack), no mesh, eta_min 0.85, 500 solves each. The agent saw the B0 results (not cold start).",
          "B0 layout c1_asbuilt_einzel_nomesh: tip LV1, E1 LV2, E3 LV3, E2+E4 LV4, E5 to E9 present and grounded. To keep eta >= 0.85 the optimizer squeezes the beam through the 5 mm bores of the full stack; the image is a fraction of a mm, so dtheta is 14.5 deg.",
          "Agent round 1 started from B0's Einzel wiring and removed E5 to E9: 0.937 deg immediately. Round 5 grounded E1 and moved the outer Einzel electrode to LV2: 0.259 deg at eta 0.867 (critic accepted).",
          "Agent best: tip 180 V, E2 -274 V, E3 136 V, E4 -184 V, MCP front -4063 V at z 143.8 mm, lens_gap 17.0 mm."])

# 15 Run 5b result
s = new_slide()
title(s, "Run 5b: agent passes B0 by solve 15")
image(s, "run5b_best_so_far.png", 0.44, 1.3, w=5.75,
      caption="Best feasible worst-case δθ so far (η ≥ 0.85); dots are individual feasible solves.",
      alt="Run 5b best-so-far worst-case resolution vs solve number for B0 and the agent")
text(s, 6.55, 1.35, 3.0, 0.78, [[("56x", {"size": 40, "bold": True, "color": GREEN})]], kind="stat")
text(s, 6.55, 2.2, 3.0, 2.6, ["finer than B0 at η ≥ 0.85",
                                "0.259° vs 14.5°",
                                [("B0 never reached η ≥ 0.98; agent did (0.611°)", {"bold": True})],
                                "24 LLM calls, $3.91"], size=16, spacing=10)
source(s, "Source: results/runs/run-5b-c1-nomesh-eta85/report/compare_b0_agent.md")
notes(s, ["Timing: 40 s",
          "Final bests at eta >= 0.85: agent 0.259 deg (solve 211, eta 0.867) vs B0 14.54 deg (solve 86, eta 0.924); 56x.",
          "The agent's first round already beat B0's final best (solve 15, 0.15 h): removing E5 to E9 is a choice the optimizer cannot make.",
          "Tightened collection: eta >= 0.90: 0.302 vs 14.54; eta >= 0.95: 0.371 vs 50.97; eta >= 0.98: agent 0.611 (eta 0.992), B0 none.",
          "Feasible solves: B0 280/500, agent 211/500. LLM: 24 calls, $3.91, 0.26 h.",
          "Critic: accepted 3 of 12 rounds (2, 3, 5), disputed 9."])

# 16 Summary
s = new_slide()
title(s, "What the loop added over the optimizer")
cw = 2.88
card(s, 0.44, 1.35, cw, 2.3, "Choose the structure", ["Removes plates the optimizer must keep",
                                                     "2.2x to 56x finer than B0 (runs 7, 5a, 5b)"])
card(s, 0.44 + cw + 0.24, 1.35, cw, 2.3, "Catch false passes", ["Critic found ghost ions in run 4",
                                                               "Now a checker rule (≤1% ghosts)"])
card(s, 0.44 + 2 * (cw + 0.24), 1.35, cw, 2.3, "Cost", ["$3.91 to $4.74 per 500-solve run",
                                                       "About 0.3 h of LLM time vs 4.6 h of COMSOL"])
text(s, 0.44, 3.95, 9.12, 0.4, [[("Next: repeat runs, ablations, 3D check of the finalists.", {"bold": True})]],
     size=16)
notes(s, ["Timing: 40 s",
          "Draft summary; author to edit.",
          "Single runs so far: repeats are needed before claiming a success rate (run 7 was also started on the lab PC as a repeat: 351/500 solves at the time of export).",
          "All results are 2D axisymmetric; the 2D vs 3D check in LR3 showed 3D dtheta 4 to 6.5x worse, so finalists need 3D re-scoring on the stronger machine."])

prs.save(OUT)
print("wrote", OUT, "slides:", N[0])
json.dump(LAYOUT_LOG, open(FIG.parent / "lab4_figs" / "_layout_log.json", "w"))
