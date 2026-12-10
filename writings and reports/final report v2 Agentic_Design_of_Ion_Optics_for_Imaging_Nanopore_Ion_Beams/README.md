# Final report (AM/ME/CE 295, due 2026-12-09)

IEEE conference paper (IEEEtran), 4-page limit for the body. References and the AI usage disclosure don't count toward it.

- `main.tex`: the paper
- `refs.bib`: references. [1]-[9] are carried over from Lab Reports 2 and 3; the rest are tools.
- `figs/`: every figure the paper uses
  - `agent_loop.pdf`: slide 7 of `final_presentation/Final_Presentation.pptx`, exported as vector PDF through PowerPoint. LaTeX crops it with `trim`.
  - The other figures are copies from `final_presentation/figs/`.
  - `run5b_best_so_far.png` is spare and not used yet.
- `final_report.pdf`: local build

## Overleaf
Upload `main.tex`, `refs.bib` and `figs/` into the course template project, replacing its `conference_101719.tex`. Compile with pdfLaTeX. The `\ifXeTeX` block in the preamble is ignored there.

## Local build
```
D:\Users\kshimojo\tools\tectonic\tectonic.exe -X compile main.tex
```
Tectonic runs XeTeX, so the preamble switches to TeX Gyre Termes/Cursor. These have Times/Courier metrics, so the page fit matches Overleaf. In the 2026-12-09 build, the body ends at the top of page 4, column 2, the references end on page 4, and the AI disclosure is on page 5.

## Sources for the numbers
- Table I runs 5a, 5b and 7A: `writings and reports/Lab_Report_4_handoff.md`
- Run 7B (repeat): `exports/run7-pc/compare_b0_agent.md`
- Planner reasoning quoted in Section IV: `results/runs/run-7-c3-nomesh-lv10-cold/report/transcript.md` (rounds 2 and 12) and `results/runs/run-5b-c1-nomesh-eta85/report/transcript.md` (round 1)
