"""Estimate text fit: wrap each paragraph with Arial metrics x1.06 (Proxima Nova slack), compare to box height/width."""
import sys
from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu
F = {}
def font(pt, b):
    k = (pt, b)
    if k not in F:
        F[k] = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if b else "C:/Windows/Fonts/arial.ttf", int(pt * 10))
    return F[k]
def width_in(t, pt, b):
    return font(pt, b).getlength(t) / 10 / 72 * 1.06
prs = Presentation(sys.argv[1])
for n, s in enumerate(prs.slides, 1):
    for sh in s.shapes:
        if not sh.has_text_frame or not sh.text_frame.text.strip():
            continue
        W = Emu(sh.width).inches; H = Emu(sh.height).inches
        tot = 0
        for p in sh.text_frame.paragraphs:
            runs = [r for r in p.runs if r.text]
            if not runs:
                continue
            pt = max(r.font.size.pt for r in runs)
            b = any(r.font.bold for r in runs)
            text = "".join(r.text for r in runs)
            indent = 0.22 if p._p.pPr is not None and p._p.pPr.get("marL") else 0
            for seg in text.split("\n"):
                lines, cur = 1, ""
                for w in seg.split(" "):
                    t = (cur + " " + w).strip()
                    if width_in(t, pt, b) > W - indent:
                        if cur and width_in(w, pt, b) <= W - indent:
                            lines += 1; cur = w
                        else:
                            print(f"slide {n}: word too wide '{w}' in {text[:40]!r}"); cur = w
                    else:
                        cur = t
                tot += lines * pt * 1.2 / 72
            tot += (p.space_after.pt if p.space_after else 0) / 72
        if tot > H + 0.02:
            print(f"slide {n}: overflow {tot:.2f} > {H:.2f} in: {sh.text_frame.text[:60]!r}")
print("fit check done")
