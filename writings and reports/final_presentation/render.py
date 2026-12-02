"""Render a pptx to PNGs with PowerPoint (Windows COM).  python render.py <deck.pptx> <out_dir>"""
import sys
from pathlib import Path

import win32com.client

deck, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
app = win32com.client.Dispatch("PowerPoint.Application")
pres = app.Presentations.Open(str(deck), ReadOnly=True, WithWindow=False)
try:
    for i, slide in enumerate(pres.Slides, 1):
        slide.Export(str(out / f"slide{i:02d}.png"), "PNG", 1600, 900)
    print("rendered", pres.Slides.Count, "slides to", out)
finally:
    pres.Close()
