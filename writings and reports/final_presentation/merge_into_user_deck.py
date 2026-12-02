"""Apply the 2026-12-02 edits to the author-edited deck, keeping every hand edit on the other slides.

Run from the repo root (after build_final_deck.py has written _build_output.pptx):
    .venv/Scripts/python "writings and reports/final_presentation/merge_into_user_deck.py"

Base: _user_base_2026-12-01.pptx (the author's hand-edited deck). Output: Final_Presentation.pptx.
- Replaces the shapes and notes of the changed slides with the freshly built ones (pictures re-embedded).
- Old slide 5 becomes the combined "detector" slide; the author's beam image, vacuum window and camera from old
  slide 4 are moved to the right of the MCP. Old slide 4 and the run 5a slide (old 18) are deleted.
- The conclusion slide keeps the author's edits; only the B0 / run wording is replaced in place.
- Footer page numbers are renumbered; hidden flags are kept (the test 1 results slide is shown again).
"""
import copy
import re
import io
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches

HERE = Path("writings and reports") / "final_presentation"
U = Presentation(HERE / "_user_base_2026-12-01.pptx")
B = Presentation(HERE / "_build_output.pptx")
us, bs = list(U.slides), list(B.slides)

# user slide (1-based, before deletions) <- built slide (1-based)
REPLACE = {5: 4, 13: 12, 14: 13, 15: 14, 17: 16, 19: 17, 20: 18, 21: 19, 22: 20}
KEEP_USER_TITLE = {14}                # author retitled the critic slide
NOTES_ONLY = {16: 15, 23: 21}         # section and conclusion: new notes, author's shapes kept
DELETE = [4, 18]
EMU = 914400


def is_title(sh):
    return sh.has_text_frame and sh.top is not None and 0.5 * EMU < sh.top < 0.75 * EMU and sh.width > 8 * EMU


def replace_shapes(dst, src, keep_title=False):
    user_title = next((copy.deepcopy(sh._element) for sh in dst.shapes if is_title(sh)), None) if keep_title else None
    tree = dst.shapes._spTree
    for el in list(tree):
        if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            tree.remove(el)
    for sh in src.shapes:
        if sh.shape_type == 13:       # picture: re-embed the image in this deck
            pic = dst.shapes.add_picture(io.BytesIO(sh.image.blob), sh.left, sh.top, sh.width, sh.height)
            pic._element.nvPicPr.cNvPr.set("descr", sh._element.nvPicPr.cNvPr.get("descr") or "")
        elif keep_title and user_title is not None and is_title(sh):
            tree.append(user_title)
        else:
            tree.append(copy.deepcopy(sh._element))


def set_notes(dst, src):
    dst.notes_slide.notes_text_frame.text = src.notes_slide.notes_text_frame.text


for u, b in REPLACE.items():
    replace_shapes(us[u - 1], bs[b - 1], keep_title=u in KEEP_USER_TITLE)
    set_notes(us[u - 1], bs[b - 1])
for u, b in NOTES_ONLY.items():
    set_notes(us[u - 1], bs[b - 1])
us[19 - 1]._element.attrib.pop("show", None)        # test 1 results: shown again (run 5a slide is gone)

# combined slide: the author's image of the beam, window and camera from old slide 4, right of the MCP
old4, new = us[4 - 1], us[5 - 1]
ya = 1.7 + 1.55 / 2                                  # beam axis on the combined slide (see build_final_deck.py)
dy = ya - 2.76                                       # camera axis on old slide 4
moves = {                                            # shape name -> (left, top, width or None) in inches
    "Group 4": (6.22, ya - 0.62, 1.4),               # image of the beam (scaled from 1.7 in wide)
    "Google Shape;753;p14": (7.66, ya, 0.34),        # arrow to the window
}
WINDOW = {"Google Shape;711;p14": (ya - 0.85, 0.6), "Google Shape;713;p14": (ya - 0.25, 0.5),
          "Google Shape;712;p14": (ya + 0.25, 0.6)}
for sh in old4.shapes:
    if sh.name in moves:
        el = copy.deepcopy(sh._element)
        new.shapes._spTree.append(el)
        c = new.shapes[-1]
        x, y, w = moves[sh.name]
        if w and sh.width:
            k = w / (sh.width / EMU)
            c.width, c.height = int(sh.width * k), int(sh.height * k)
        c.left, c.top = Inches(x), Inches(y)
    elif sh.name in WINDOW:                          # vacuum window, shortened to clear the cards below
        el = copy.deepcopy(sh._element)
        new.shapes._spTree.append(el)
        c = new.shapes[-1]
        y, h = WINDOW[sh.name]
        c.left, c.top, c.height = sh.left + Inches(0.44), Inches(y), Inches(h)
    elif sh.name in {f"Google Shape;{n};p14" for n in (714, 715)}:
        el = copy.deepcopy(sh._element)
        new.shapes._spTree.append(el)
        c = new.shapes[-1]
        c.left, c.top = sh.left + Inches(0.44), sh.top + Inches(dy)
    elif sh.name == "Google Shape;757;p14":          # "camera outside the vacuum"
        el = copy.deepcopy(sh._element)
        new.shapes._spTree.append(el)
        c = new.shapes[-1]
        c.left, c.top, c.width = Inches(8.22), Inches(ya + 0.32), Inches(1.34)

# conclusion: the author's slide, with the arms renamed in place
CONCL = {"2.2x to 56x finer δθ than B0 at η ≥ 0.85": "2.2x to 56x finer δθ than the optimizer only",
         "Beat B0's final best within 15 to 93 of 500 simulations": "Passed its final best within 15 to 93 of 500 simulations",
         "two identical run 7 loops": "two identical test 2 loops"}
INPLACE = {23: CONCL, 12: {"run 5b agent best design": "test 1 agentic loop best design"}}
for u, reps in INPLACE.items():
  for sh in us[u - 1].shapes:
    if not sh.has_text_frame:
        continue
    for p in sh.text_frame.paragraphs:
        t = "".join(r.text for r in p.runs)
        for old, rep in reps.items():
            if old in t:
                p.runs[0].text = t.replace(old, rep)
                for r in p.runs[1:]:
                    r.text = ""

# delete old slide 4 and the run 5a slide
lst = U.slides._sldIdLst
ids = list(lst)
for n in sorted(DELETE, reverse=True):
    sid = ids[n - 1]
    U.part.drop_rel(sid.rId)
    lst.remove(sid)

# 2026-12-02: say "electrode(s)", never "plate(s)", on every slide and in the notes (word-level, per text run)
WORDS = [(r"\belectrode plates\b", "electrodes"), (r"\b([Aa]) plate\b", r"\1n electrode"),
         (r"(?<!microchannel )\bplates\b", "electrodes"), (r"\bPlates\b", "Electrodes"),
         (r"(?<!microchannel )\bplate\b", "electrode"), (r"\bPlate\b", "Electrode")]


def fix_words(tf):
    for p in tf.paragraphs:
        for r in p.runs:
            t = r.text
            for a, b in WORDS:
                t = re.sub(a, b, t)
            if t != r.text:
                r.text = t


def text_frames(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from text_frames(sh.shapes)
        elif sh.has_text_frame:
            yield sh.text_frame


for s in U.slides:
    for tf in text_frames(s.shapes):
        fix_words(tf)
    fix_words(s.notes_slide.notes_text_frame)

# optimizer slide: the trajectory snapshot retitled "boxes = electrodes" (same size, so the author's MCP label
# and line drawn over it stay aligned)
opt = U.slides[11 - 1]
pic = next(sh for sh in opt.shapes if sh.shape_type == 13)
opt.part.related_part(pic._element.blipFill.blip.rEmbed)._blob = \
    (HERE / "figs" / "run5b_agent_best_trajectories_electrodes.png").read_bytes()

# renumber the footers
for i, s in enumerate(U.slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip().isdigit() and sh.top and sh.top > 5.0 * EMU \
                and sh.left > 8.5 * EMU:
            r = sh.text_frame.paragraphs[0].runs
            r[0].text = str(i)
            for x in r[1:]:
                x.text = ""

U.save(HERE / "Final_Presentation.pptx")
print("wrote", HERE / "Final_Presentation.pptx", "slides:", len(U.slides))
