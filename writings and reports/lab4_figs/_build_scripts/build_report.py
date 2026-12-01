"""Build writings and reports/Lab_Report_4.docx: LR4 template headings, figures, data bullets for the author to write up."""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = "writings and reports"
FIG = f"{ROOT}/lab4_figs"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(0.75)
sec.top_margin = sec.bottom_margin = Inches(0.7)

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(2)
st.paragraph_format.space_before = Pt(0)
lb = doc.styles["List Bullet"]
lb.font.name = "Calibri"
lb.font.size = Pt(10.5)
lb.paragraph_format.space_after = Pt(1)


def para(runs, size=None, after=2, before=0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    for r in ([runs] if isinstance(runs, str) else runs):
        t, o = (r, {}) if isinstance(r, str) else r
        run = p.add_run(t)
        run.bold = o.get("bold", False)
        run.italic = o.get("italic", False)
        if size or o.get("size"):
            run.font.size = Pt(o.get("size", size))
        if o.get("todo"):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if o.get("color"):
            run.font.color.rgb = RGBColor.from_string(o["color"])
    return p


def todo(t):
    return (f"[{t}]", {"todo": True})


def bottom_rule(p):
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "8"), ("w:space", "1"), ("w:color", "000000")):
        b.set(qn(k), v)
    bdr.append(b)
    pPr.append(bdr)


def heading(letter, t, sub=None):
    p = para([(f"{letter}  ", {"bold": True, "size": 12, "color": "C55A11"}), (t, {"bold": True, "size": 12})],
             before=6, after=1)
    bottom_rule(p)
    if sub:
        para([(sub, {"italic": True, "color": "666666"})], after=2)


def sub(t):
    para([(t, {"bold": True})], before=3, after=1)


def bullet(runs):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(1)
    for r in ([runs] if isinstance(runs, str) else runs):
        t, o = (r, {}) if isinstance(r, str) else r
        run = p.add_run(t)
        run.bold = o.get("bold", False)
        if o.get("todo"):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return p


def figure(path, width, caption_bold, caption):
    p = doc.add_paragraph()
    p.alignment = 1
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(path, width=Inches(width))
    para([(caption_bold + " ", {"bold": True, "size": 9}), (caption, {"size": 9})], after=4)


# ---- header
para([("AM/ME/CE 295 · Lab Report 4: Agentic Design of Ion Optics for Imaging a Nanopore Ion Beam",
       {"bold": True, "size": 14})], after=2)
para([("Name: ", {"bold": True}), "Kensuke Shimojo  |  Individual project  |  ",
      ("GitHub: ", {"bold": True}), "https://github.com/KuroBean/ion-beam-imaging"], after=2)
para([("Status date: ", {"bold": True}), "Nov 29, 2026. Covers Nov 15 to 29: agent vs optimizer-alone (B0) at equal "
      "budget (runs 5a, 5b, 7) and the critic's ghost-ion finding (run 4)."], after=4)

# ---- A
heading("A", "Project description & goal")
sub("1  Problem statement & the goal of the project (max 5 sentences)")
para([todo("Author: condense LR3 A1 to at most 5 sentences. Facts to keep: image the nanopore ion beam on a 40 mm MCP; "
           "map emission angle θ to landing radius r monotonically with fine δθ; collect enough ions (η); the agent picks "
           "structure (plates present / moved / wired) and the Bayesian optimizer tunes voltages and positions in COMSOL; "
           "must beat optimizer-only B0 at an equal solve budget. Na+ from NaCl.")])

# ---- B
heading("B", "Agent design", "What the system is made of, and why each part is there.")
sub("1  Agent design diagram")
figure(f"{FIG}/agent_design_diagram_lr3.png", 6.6, "Figure 1. Agentic loop (as in Lab Report 3).",
       "Three LLM agents (Opus 5.5 via headless Claude Code) around deterministic tools. Code decides what runs next and "
       "counts the solve budget. Since LR3 the checker also rejects ghost ions (Section C2).")
para([todo("Author: 1 to 2 sentences on why each agent is separate (LR3 argument, shortened) and what changed since LR3: "
           "ghost check, 10 LV channels, cold-start mode, supervisor for unattended 500-solve runs.")])
sub("2  Demonstration (Demo)")
para(["Slide deck: ", todo("Author: link to the Google Slides copy of Lab_Report_4_demo.pptx")])

# ---- C
heading("C", "Evaluation on your workflow and judgement", "How you will know the agent is right, and what it must beat.")
sub("1  How did this agent system empower your research/goal?")
para("Equal-budget comparison, 500 COMSOL solves per arm, η ≥ 0.85, no screen mesh, 2D axisymmetric, same spec (672f8301).",
     after=2)
rows = [
    ("Run", "Chamber; B0 layout", "B0 best δθ (η)", "Agent best δθ (η)", "Ratio", "Agent passes B0 at", "LLM cost"),
    ("7", "cfg 3; all 9 plates, 10 LV ch.; agent cold start", "0.291° (0.867)", "0.132° (0.898)", "2.2×", "solve 93 (1.1 h)", "31 calls, $4.74"),
    ("5a", "cfg 3; as-built Einzel E2–E4", "0.457° (0.867)", "0.151° (0.867)", "3.0×", "solve 55 (1.05 h)", "26 calls, $4.21"),
    ("5b", "cfg 1; as-built Einzel E2–E4", "14.54° (0.924)", "0.259° (0.867)", "56×", "solve 15 (0.15 h)", "24 calls, $3.91"),
]
tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
tbl.style = "Table Grid"
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
widths = [0.4, 1.95, 0.95, 1.0, 0.5, 1.1, 1.0]
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = tbl.cell(i, j)
        c.width = Inches(widths[j])
        c.text = ""
        run = c.paragraphs[0].add_run(v)
        run.font.size = Pt(9)
        run.bold = i == 0
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
para([("Table 1. ", {"bold": True, "size": 9}),
      ("B0 = optimizer alone on a fixed layout; agent = planner/critic/editor loop that may remove, move and rewire plates. "
       "Run 5a ran on the lab PC (exports/run5a). Each row is one run.", {"size": 9})], after=3)
figure(f"{FIG}/report_run7_b0_vs_agent.png", 6.3, "Figure 2. Run 7: lowest worst-case angular resolution δθ so far vs COMSOL simulations run (η ≥ 0.85).",
       "Dashed: B0's final best. Runs 5a and 5b: deck slides 13 and 15.")
bullet([("Structure beats tuning: ", {"bold": True}),
        "every agent best removes plates B0 must keep (run 7: tip + E1 + moved E2 only; run 5b: E1 grounded, E5–E9 removed)."])
bullet([("Lead grows with collection: ", {"bold": True}),
        "run 7 at η ≥ 0.98: agent 0.545° vs B0 9.95°; run 5b at η ≥ 0.98: agent 0.611°, B0 none feasible."])
bullet([("Cost: ", {"bold": True}), "about $4 and 0.3 h of LLM time per run vs about 4.6 h of COMSOL time per arm."])
bullet([todo("Author: what this means for your research (which layout you would test in the lab next, and why).")])

sub("2  Where did the system break, and where did you add verifiers/checks or decide your input is mandatory?")
bullet([("Ghost ions (run 4, round 3): ", {"bold": True}),
        "the checker passed 0.112° at η 0.713 because it tested monotonicity only over 0–20° (the contiguous landed range). "
        "The critic saw in r(θ) and the landing histogram that 28–34° ions slip between plates and land at r = 0.6–12 mm "
        "inside the image (≈0.16 of η); the single-valued image gives η ≈ 0.55 < 0.6, so the design is infeasible."])
bullet([("Fix: ", {"bold": True}),
        "η now counts only the main image, and ghost weight must be ≤ 1% (spec max_ghost_frac; commit 427f6c3). "
        "Rescoring made run 2's 0.088° best infeasible (η 0.551). Runs 5 and 7 used the fixed checker."])
bullet([("Critic disputes: ", {"bold": True}), "run 7: 10 of 15 rounds disputed; run 5b: 9 of 12. ",
        todo("Author: were the disputes useful or noise? one sentence")])
bullet([todo("Author: where your input stayed mandatory (geometry rules such as cfg 1 MCP on the rods, eta_min, "
             "extraction window; choosing cold start for run 7)")])

# ---- E
heading("E", "Plan and risks", "What you will build by when, and what could go wrong.")
sub("1  Last improvement steps until the final report/presentation")
bullet([todo("Author: final list. Candidates: repeat runs for a success rate (a run 7 repeat on the lab PC reached "
             "351/500 solves at export); ablations A1 (no critic) and A2 (no editor); B1 (random layouts + optimizer); "
             "planted-failure test for the critic; 3D re-scoring of the finalists (LR3: 3D δθ 4–6.5× the 2D value).")])

# ---- AI disclosure
heading("", "AI usage disclosure")
para("Code for the simulation tools, checker, optimizer, agent loop and figures was written with Claude Code (Anthropic, "
     "Claude Opus 5.5) under the author's direction. All physical values, design decisions and approvals came from the "
     "author. Figures, tables and this report's skeleton were assembled by Claude Code from the project repository and "
     "run logs; the text, results and conclusions were checked and verified by the author.")

out = f"{ROOT}/Lab_Report_4.docx"
doc.save(out)
print("wrote", out)
