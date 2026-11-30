import json, itertools, sys
L = json.load(open("writings and reports/lab4_figs/_layout_log.json"))
bad = []
for n, kind, x, y, w, h, pt in L:
    if kind in ("footer",):
        continue
    if n != 1 and kind != "title" and (x < 0.43 or x + w > 9.57):
        bad.append((n, kind, "x-out", round(x, 2), round(x + w, 2)))
    if y + h > 5.13:
        bad.append((n, kind, "y-out", round(y, 2), round(y + h, 2)))
    if pt is not None and pt < 12 and kind not in ("caption",):
        bad.append((n, kind, "small font", pt))
# overlaps between free-standing elements (images, captions, stats, plain text) on non-diagram slides
def ov(a, b):
    return a[2] < b[2] + b[4] - 0.01 and b[2] < a[2] + a[4] - 0.01 and a[3] < b[3] + b[5] - 0.01 and b[3] < a[3] + a[5] - 0.01
for n in sorted({r[0] for r in L}):
    if n == 2:
        continue
    els = [r for r in L if r[0] == n and r[1] in ("image", "caption", "stat", "text", "title")]
    for a, b in itertools.combinations(els, 2):
        if ov(a, b):
            bad.append((n, "overlap", a[1], b[1], [round(v, 2) for v in a[2:6]], [round(v, 2) for v in b[2:6]]))
print("\n".join(map(str, bad)) or "layout OK")
