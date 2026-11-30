"""Lab Report 4 figures in the Minimal Green palette + copies of simulation snapshots.

Run from the repo root with the project venv:
    .venv/Scripts/python.exe <this file> "writings and reports/lab4_figs"
"""
import shutil
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "scripts")
sys.path.insert(0, "src")
from compare_b0_agent import agent_solves, b0_solves, best_curve, ok  # noqa: E402
from ionopt.config import load_config  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

TEXT, GREEN, DKGREEN, GRAY, PALE = "#202729", "#4BA173", "#284E3F", "#666666", "#EDF6F1"
plt.rcParams.update({
    "font.family": ["Proxima Nova", "Arial", "DejaVu Sans"], "font.size": 13,
    "axes.edgecolor": GRAY, "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#E3E3E3", "grid.linewidth": 0.8, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.dpi": 220,
})

cfg = load_config(None, [], ["config/exp_c3_nomesh_lv10.yaml"])   # spec 672f8301, eta_min 0.85 (runs 5b and 7)
SPEC, ETA = cfg.spec_hash(), cfg.spec.requirements.eta_min
local = sqlite3.connect("results/runlog.sqlite")
pc = sqlite3.connect("file:exports/run7-pc/run7_pc.sqlite?mode=ro", uri=True)

RUNS = {
    "run7": dict(b0=b0_solves(pc, "b0-c3_asbuilt_allplates_nomesh_lv10-2d-run7", SPEC),
                 agent=agent_solves(local, "run-7-c3-nomesh-lv10-cold", SPEC)),
    "run5b": dict(b0=b0_solves(local, "b0-c1_asbuilt_einzel_nomesh-2d-run5b", SPEC),
                  agent=agent_solves(local, "run-5b-c1-nomesh-eta85", SPEC)),
}


def steps(curve):
    xs, ys = [], []
    for i, b in enumerate(curve, 1):
        if b is not None:
            xs.append(i)
            ys.append(b["score"])
    return xs, ys


def best_so_far(ax, r, eta_thr, scatter=True, annotate=True):
    b0, ag = r["b0"], r["agent"]
    cb, ca = best_curve(b0, eta_thr), best_curve(ag, eta_thr)
    if scatter:
        for sol, col in ((b0, GRAY), (ag, GREEN)):
            pts = [(s["n"], s["score"]) for s in sol if ok(s, eta_thr)]
            ax.scatter(*zip(*pts), s=7, color=col, alpha=0.22, lw=0, zorder=1)
    x, y = steps(cb)
    ax.step(x, y, where="post", color=GRAY, lw=2.4, label="B0, optimizer alone", zorder=3)
    x, y = steps(ca)
    ax.step(x, y, where="post", color=GREEN, lw=2.8, label="agent loop", zorder=4)
    b0_final = cb[-1]["score"]
    ax.axhline(b0_final, color=DKGREEN, lw=1.0, ls=(0, (4, 3)), zorder=2)
    if annotate:
        first = next(s for s, b in zip(ag, ca) if b is not None and b["score"] < b0_final)
        ax.plot([first["n"]], [ca[first["n"] - 1]["score"]], "o", ms=11, mfc="none", mec=DKGREEN, mew=1.6, zorder=5)
        ax.annotate(f"agent passes B0's final best\nat solve {first['n']}",
                    xy=(first["n"], ca[first["n"] - 1]["score"]), xytext=(25, -70) if annotate == "low" else (18, -34), textcoords="offset points",
                    fontsize=12, color=TEXT, arrowprops=dict(arrowstyle="-", color=DKGREEN, lw=1))
    ax.set_yscale("log")
    ax.set_xlim(0, 505)
    ax.set_xlabel("COMSOL solve #")
    ax.set_ylabel("best worst-case δθ so far (deg)")
    return cb[-1], ca[-1]


def yticks(ax, ticks):
    from matplotlib.ticker import FixedLocator, NullFormatter, NullLocator
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_yticklabels([f"{t:g}" for t in ticks])


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", OUT / name)


# 1. Run 7 best-so-far (slide)
fig, ax = plt.subplots(figsize=(6.4, 3.9))
b, a = best_so_far(ax, RUNS["run7"], ETA, annotate="low")
ax.set_ylim(0.1, 1.0)
yticks(ax, [0.1, 0.2, 0.3, 0.5, 1.0])
ax.legend(loc="upper right", frameon=False, fontsize=12)
save(fig, "run7_best_so_far.png")
print("run7 final", b["score"], b["eta"], a["score"], a["eta"])

# 2. Run 7 final best vs required collection (slide)
levels = [0.85, 0.90, 0.95, 0.98]
fig, ax = plt.subplots(figsize=(4.6, 3.9))
for key, col, lab in (("b0", GRAY, "B0"), ("agent", GREEN, "agent")):
    ys = [best_curve(RUNS["run7"][key], lv)[-1]["score"] for lv in levels]
    ax.plot(levels, ys, "o-", color=col, lw=2.4, ms=8, label=lab)
    for x, y in zip(levels, ys):
        ax.annotate(f"{y:.2f}" if y < 5 else f"{y:.1f}", (x, y), xytext=(-16 if key == "b0" else 14, 6 if key == "b0" else -16),
                    textcoords="offset points", ha="center", fontsize=12, color=TEXT)
ax.set_yscale("log")
ax.set_xticks(levels)
ax.set_xlim(0.83, 1.0)
ax.set_ylim(0.06, 30)
yticks(ax, [0.1, 0.2, 0.5, 1, 2, 5, 10])
ax.set_xlabel("required collection η (at least)")
ax.set_ylabel("final best δθ (deg)")
ax.legend(loc="upper left", frameon=False, fontsize=12)
save(fig, "run7_vs_eta.png")

# 3. Run 5b best-so-far (slide)
fig, ax = plt.subplots(figsize=(6.4, 3.9))
best_so_far(ax, RUNS["run5b"], ETA)
ax.set_ylim(0.15, 100)
yticks(ax, [0.2, 0.5, 1, 2, 5, 10, 20, 50, 100])
ax.legend(loc="center right", frameon=False, fontsize=12)
save(fig, "run5b_best_so_far.png")

# 4. Two-panel version for the 2-page report
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8))
for ax, key, title, yl in ((axs[0], "run7", "Run 7 (cfg 3, η ≥ 0.85)", (0.1, 1.0)),
                           (axs[1], "run5b", "Run 5b (cfg 1, η ≥ 0.85)", (0.15, 100))):
    best_so_far(ax, RUNS[key], ETA, scatter=False, annotate=False)
    ax.set_ylim(*yl)
    yticks(ax, [0.1, 0.2, 0.3, 0.5, 1.0] if key == "run7" else [0.2, 0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.set_title(title, fontsize=11, color=TEXT, loc="left")
    ax.xaxis.label.set_size(10)
    ax.yaxis.label.set_size(10)
    ax.tick_params(labelsize=9)
axs[1].set_ylabel("")
axs[0].legend(loc="upper right", frameon=False, fontsize=9)
save(fig, "report_b0_vs_agent.png")

# 5. Simulation snapshots (kept as original images)
COPY = {
    "run7_agent_best_trajectories.png": "results/f42d7e3a0d2d46c480402aa1b230039b/plots/trajectories.png",
    "run7_agent_best_summary.png": "results/f42d7e3a0d2d46c480402aa1b230039b/plots/summary.png",
    "run7_agent_best_r_theta.png": "results/f42d7e3a0d2d46c480402aa1b230039b/plots/r_theta.png",
    "run7_rounds.png": "results/runs/run-7-c3-nomesh-lv10-cold/report/rounds.png",
    "run7_compare_original.png": "results/runs/run-7-c3-nomesh-lv10-cold/report/compare_b0_agent_aws.png",
    "ghost_r_theta.png": "results/ce7a822afd8c47b9a3e2c46277d89582/plots/r_theta.png",
    "ghost_landing.png": "results/ce7a822afd8c47b9a3e2c46277d89582/plots/landing.png",
    "ghost_trajectories.png": "results/ce7a822afd8c47b9a3e2c46277d89582/plots/trajectories.png",
    "ghost_summary.png": "results/ce7a822afd8c47b9a3e2c46277d89582/plots/summary.png",
    "run5b_b0_best_trajectories.png": "results/2b559c41d11a41909cbefca4e19fd317/plots/trajectories.png",
    "run5b_b0_best_r_theta.png": "results/2b559c41d11a41909cbefca4e19fd317/plots/r_theta.png",
    "run5b_agent_best_trajectories.png": "results/bdffd6d340d344c9bca0bea8b81f13c7/plots/trajectories.png",
    "run5b_agent_best_r_theta.png": "results/bdffd6d340d344c9bca0bea8b81f13c7/plots/r_theta.png",
    "run5b_agent_best_summary.png": "results/bdffd6d340d344c9bca0bea8b81f13c7/plots/summary.png",
    "run5b_rounds.png": "results/runs/run-5b-c1-nomesh-eta85/report/rounds.png",
    "run5b_compare_original.png": "results/runs/run-5b-c1-nomesh-eta85/report/compare_b0_agent.png",
}
for dst, src in COPY.items():
    shutil.copyfile(src, OUT / dst)
print("copied", len(COPY), "snapshots")
