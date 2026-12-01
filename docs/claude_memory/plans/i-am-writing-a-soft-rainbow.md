# Lab Report 4: gather data into a .pptx demo deck and a .docx report skeleton

## Context
Lab Report 4 (due 2026-11-29) covers the last 2 weeks: (1) Run 7, B0 (optimizer alone) vs agent at equal 500-solve budget;
(2) the critic's discovery of ghost ions (run 4, round 3) and the checker fix it caused; (3) runs 5a (cfg 3) and 5b (cfg 1):
starting from the as-built full lens stack, the agent removes and rewires plates to beat B0.
Report = max 2 pages following the LR4 template (A goal, B agent design diagram + demo deck link, C evaluation:
how it empowered / where it broke and needed verifiers, E plan). Demo deck carries the bulk of the data and follows
"Presentation Style Guide: Minimal Green". This step: **gather figures and numbers into both files** (draft text only
where the data dictates it); the user writes and refines the prose.

## Data located (all on this machine unless noted)
**Run 7 (cfg 3, no mesh, eta_min 0.85, 10 LV channels, cold-start agent)**
- `results/runs/run-7-c3-nomesh-lv10-cold/report/compare_b0_agent_aws.png` + `.md`: B0 0.291° (eta 0.867) vs agent
  0.132° (eta 0.898), 500 solves each; agent beats B0's final best at solve 93 (1.10 h); 2.21x; 31 LLM calls, $4.74;
  tightened eta table (0.9: 0.367 vs 0.138; 0.95: 0.449 vs 0.207; 0.98: 9.95 vs 0.545).
  B0 is from the PC export `exports/run7-pc/run7_pc.sqlite`; agent from local `results/runlog.sqlite`.
- `results/runs/run-7-c3-nomesh-lv10-cold/report/rounds.png`, `index.html`, `transcript.md` (15 rounds, per-round planner/critic)
- Best design figures: `results/best/run-7-c3-nomesh-lv10-cold_r14_0.132deg_{summary,trajectories,r_theta,dtheta,fates}.png`
- B0 best job `5c41409a...` plots: `results/5c41409ab0874a4f938e6fe728fc20bd/plots/` if present locally (else from PC)
**Ghost ions (run 4 cfg 1 no mesh, round 3)**
- Critic text: `results/runs/run-4-cfg1-nomesh/report/transcript.md` lines ~341-383 (28-34° ions land at r 0.56/12.0/6.92/8.24 mm
  inside the 0-16 mm image; ~0.16 of eta is aliased; true eta ≈ 0.55 < 0.6; checker only checked 0-20°).
- Rejected job plots: `results/ce7a822afd8c47b9a3e2c46277d89582/plots/{r_theta,landing,trajectories,summary}.png`
- Fix: commit 427f6c3 (eta = main image only, `spec.tolerances.max_ghost_frac 0.01`, tests in `tests/test_checker.py`);
  recheck consequence: run 2's 0.0879° became infeasible (main-image eta 0.551).
**Run 5b (cfg 1, no mesh, eta 0.85)**: B0 14.54° (280/500 feasible) vs agent 0.259° at eta 0.867 (round 5; tip + E2/E3/E4
  Einzel, E1 grounded, E5-E9 removed). `results/best/run-5b-...r05_0.259deg_*.png`, `results/runs/run-5b-.../report/rounds.png`,
  `results/report_b0_run5b.html` + `report_b0-c1_asbuilt_einzel_nomesh-2d-run5b_history.png`.
  Generate `compare_b0_agent.png` for 5b with existing `scripts/compare_b0_agent.py b0-c1_asbuilt_einzel_nomesh-2d-run5b run-5b-c1-nomesh-eta85 --overrides config/exp_c1_nomesh_eta85.yaml`.
**Run 5a (cfg 3)**: not on this machine. User decision: skip for now, leave a clearly marked placeholder slide.

## User decisions (2026-11-29)
- Run 5a: placeholder slide only.
- Plots: regenerate B0-vs-agent curves (run 7, run 5b) in green/gray; COMSOL snapshots stay original.
- Agent design diagram: redraw as native pptx shapes in the Minimal Green palette; also render it to PNG for the docx.
- Word report: template headings + figures + key-number bullets only; user writes the prose.
**Agent design diagram**: LR3 figure (in `writings and reports/Lab_Report_3_final.docx`, extract from the docx media).

## Deliverables (in `writings and reports/`)
1. `Lab_Report_4_demo.pptx`, built with the pptx skill (python-pptx), Minimal Green rules: 10 x 5.625 in, Proxima Nova set
   on every text box, palette #202729 / #4BA173 / #284E3F / #EDF6F1 / #666666, mint rule only on title/section slides,
   28 pt titles at (0.44, 0.59), no em dashes, ≤40 words per slide, speaker notes with timing + talking points + numbers.
   Draft outline (~10 slides):
   1. Title
   2. Agent design (diagram, redrawn as native shapes in palette)
   3. Section: Does the agent beat the optimizer? (Run 7)
   4. Run 7 setup: same layout, same 500 solves, B0 vs agent (cards)
   5. Best-so-far vs solves (regenerated in palette: B0 gray, agent green); headline "2.2x finer, beats B0 at solve 93"
   6. Final best vs required collection (panel c) + best design trajectories
   7. Section: The critic finds ghost ions (run 4)
   8. r(θ) folding + landing histogram of job ce7a822a, critic quote; checker fix (max_ghost_frac) as takeaway
   9. Section: Building on the full lens stack (runs 5a, 5b)
   10. Run 5a: B0 as-built vs agent best (user's summary graph)
   11. Run 5b: B0 14.5° vs agent 0.259°, what the agent removed (rounds.png / trajectories)
   12. What each part contributed / next steps
2. `Lab_Report_4.docx`: LR4 template headings (Name/Team/GitHub, A1, B1 diagram, B2 deck link, C1, C2, E1, AI disclosure),
   figure for B1 inserted, key-number bullets pre-filled under C1/C2 from the data above for the user to rewrite; 2-page check.
3. Palette versions of evidence plots: small script in the scratchpad reading the run logs (reuse query logic from
   `scripts/compare_b0_agent.py`) to redraw the run 7 (and 5b) best-so-far curves in green/gray. Simulation snapshots
   (trajectories, r(θ)) kept as original images, cropped, with 10 pt captions.

## Verification
- Render pptx to PNG (LibreOffice `soffice --headless --convert-to pdf`, then page images) and inspect every slide for
  overflow, font sizes ≥12 pt, palette, no em dashes (grep the XML).
- Convert docx to PDF and confirm ≤2 pages.
- Cross-check every quoted number against the .md tables / runlog.
