"""Side-view ion trajectory panels of the best designs, sized for the final presentation slides.

Run from the repo root with the project venv (needs the job folders under results/):
    .venv/Scripts/python "writings and reports/final_presentation/deck_traj_figs.py"

Writes figs/deck_traj_run5a.png, deck_traj_run5b.png (B0 over agent) and deck_traj_run7.png (B0, agent A, agent B).
Plates are filled by their solved potential: dark green = powered, gray = grounded (as in the deck's stack diagrams).
The grounded deflectors d1 and d2 in the run 5a B0 model are not drawn (the deck leaves deflectors out).
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIG = Path(__file__).resolve().parent / "figs"
INK, MUTED, GRID, DKGREEN, GRAY = "#202729", "#666666", "#e1e0d9", "#284E3F", "#9a9a9a"
BLUE, ORANGE = "#3A6EA5", "#E07B39"
SEQ = LinearSegmentedColormap.from_list("seq_green", ["#9FD3B5", "#4BA173", "#284E3F", "#14281F"])
THETA_MAX = 50.0          # launch cone half-angle in the runs (deg)
R_ACTIVE = 20.0           # MCP active radius (mm)
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "axes.labelsize": 12, "axes.labelcolor": INK,
                     "xtick.labelsize": 11, "ytick.labelsize": 11, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.edgecolor": MUTED})

JOBS = {  # job id -> folder (B0 studies or agent runs)
    "6c246a3ba7624379b6eb1c47f2ad1c84": "studies/b0-c3_asbuilt_einzel_nomesh-2d-run5",
    "ccf40f76b7e74e449f133ed8e6e1907e": "runs/run-5-c3-nomesh-eta85",
    "2b559c41d11a41909cbefca4e19fd317": "studies/b0-c1_asbuilt_einzel_nomesh-2d-run5b",
    "bdffd6d340d344c9bca0bea8b81f13c7": "runs/run-5b-c1-nomesh-eta85",
    "5c41409ab0874a4f938e6fe728fc20bd": "studies/b0-c3_asbuilt_allplates_nomesh_lv10-2d-run7",
    "f42d7e3a0d2d46c480402aa1b230039b": "runs/run-7-c3-nomesh-lv10-cold",
    "fb77175212aa40a8adc8bd78e258b586": "runs/run-7pc-c3-nomesh-lv10-cold",
    "e708fe7e29a94336ac3def8c0cd2f7a5": "runs/demo-1",          # LR3 demo round 2: ran on the mock backend
}


def panel(ax, job, label, color):
    d = REPO / "results" / JOBS[job] / "jobs" / job
    geom = json.loads((d / "geometry.json").read_text())
    pot = {r["selection"]: float(r["V_mean_V"]) for r in csv.DictReader(open(d / "electrode_potentials.csv"))}
    ions = pd.read_csv(d / "ions_launch.csv")
    tr = pd.read_csv(d / "traj.csv").merge(ions[["ion_id", "theta_deg"]], on="ion_id")
    norm = Normalize(0, THETA_MAX)
    for _, g in tr.groupby("ion_id"):
        ax.plot(g["z_m"] * 1e3, np.hypot(g["x_m"], g["y_m"]) * 1e3, color=SEQ(norm(g["theta_deg"].iloc[0])),
                lw=0.75, alpha=0.9)
    for e in geom["electrodes"]:
        if e["name"].startswith("d"):
            continue
        powered = abs(pot.get(e["selection"], 0.0)) > 0.5
        t = 9.0 if int(e["name"][1:]) <= 4 else 10.0   # plate thickness (mm); geometry.json holds a 14 mm model box
        z0 = e["z_m"] * 1e3 - t / 2
        ax.add_patch(Rectangle((z0, e["r_in_m"] * 1e3), t,
                               (e["r_out_m"] - e["r_in_m"]) * 1e3, fc=DKGREEN if powered else GRAY, ec="none",
                               zorder=3))
    zm = geom["z_mcp_m"] * 1e3
    ax.add_patch(Rectangle((zm, 0), 3.0, R_ACTIVE, fc=INK, ec="none", zorder=3))
    ax.set_ylim(0, 31)
    ax.set_yticks([0, 10, 20, 30])
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title(label, loc="left", fontsize=12, fontweight="bold", color=color, pad=3)
    return zm


def figure(name, rows, size, zmax):
    fig, axs = plt.subplots(len(rows), 1, figsize=size, sharex=True)
    for ax, (job, label, color) in zip(axs, rows):
        panel(ax, job, label, color)
    axs[-1].set_xlim(-3, zmax)
    axs[-1].set_xlabel("distance from tip z (mm)")
    wide = size[0] > 6
    fig.supylabel("radius r (mm)", fontsize=12, color=INK, x=0.005 if wide else 0.01)
    fig.subplots_adjust(left=0.07 if wide else 0.1, right=0.9 if wide else 0.83,
                        bottom=0.14 if len(rows) == 2 else 0.12, top=0.93, hspace=0.42)
    cax = fig.add_axes([0.915 if wide else 0.855, 0.2, 0.012 if wide else 0.018, 0.66])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, THETA_MAX), cmap=SEQ), cax=cax)
    cb.set_label("emission angle θ (deg)", fontsize=12, color=INK)
    cb.ax.tick_params(labelsize=11, colors=MUTED)
    fig.savefig(FIG / name, dpi=220, facecolor="white")
    plt.close(fig)
    print("wrote", FIG / name)


def checker_fig(job="f42d7e3a0d2d46c480402aa1b230039b", name="deck_checker.png"):
    """Two simple checker views of one simulation: where the ions end up, and the landing map r(theta)."""
    d = REPO / "results" / JOBS[job] / "jobs" / job
    m = json.loads((d / "metrics.json").read_text())
    fates, mp = m["fates"], m["mapping"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.56, 2.75), gridspec_kw={"height_ratios": [1, 1.5]})
    labels = ["on the MCP (η)", "hit a plate", "missed the MCP"]
    vals = [fates["mcp_active"], fates["electrode"] + fates["wall"], fates["mcp_outside"]]
    cols = [DKGREEN, GRAY, GRAY]
    a1.barh(labels[::-1], [v * 100 for v in vals[::-1]], color=cols[::-1], height=0.62)
    for k, v in enumerate(vals[::-1]):
        a1.text(v * 100 + 1.5, k, f"{v:.0%}", va="center", fontsize=12, color=INK)
    a1.set_xlim(0, 112)
    a1.set_xticks([])
    a1.tick_params(axis="y", labelsize=12, colors=INK, length=0)
    for sp in ("top", "right", "bottom"):
        a1.spines[sp].set_visible(False)
    a1.set_title("Where the ions end up", loc="left", fontsize=12, fontweight="bold", color=INK, pad=2)
    th = np.array(mp["theta_deg"][:mp["n_eval"]])
    r = np.array(mp["r_mm"][:mp["n_eval"]])
    a2.plot(th, r, color=DKGREEN, marker="o", ms=3, lw=1.6)
    a2.set_xlim(0, 35)
    a2.set_ylim(0, 21)
    a2.set_xlabel("emission angle θ (deg)", fontsize=12)
    a2.set_ylabel("r (mm)", fontsize=12)
    a2.tick_params(labelsize=11)
    a2.grid(True, color=GRID, lw=0.6)
    for sp in ("top", "right"):
        a2.spines[sp].set_visible(False)
    a2.set_title("Landing map r(θ): one radius per angle", loc="left", fontsize=12, fontweight="bold", color=INK,
                 pad=2)
    a2.text(34, 3, f"δθ = {m['score']:.2f}°\nfrom spot size ÷ slope", ha="right", va="bottom", fontsize=12,
            color=INK)
    fig.subplots_adjust(left=0.31, right=0.97, bottom=0.17, top=0.92, hspace=0.75)
    fig.savefig(FIG / name, dpi=220, facecolor="white")
    plt.close(fig)
    print("wrote", FIG / name)


def mock_fig(job="e708fe7e29a94336ac3def8c0cd2f7a5", name="deck_mock_traj.png"):
    """The LR3 demo round-2 'best' (mock backend): straight rays through charged plates."""
    fig, ax = plt.subplots(figsize=(4.56, 1.75))
    panel(ax, job, "", INK)
    ax.set_xlim(-3, 425)
    ax.set_xlabel("distance from tip z (mm)", fontsize=11)
    ax.set_ylabel("r (mm)", fontsize=11)
    ax.tick_params(labelsize=10)
    ax.annotate("straight lines, as if the\nplates had no voltage", xy=(300, 5.2), xytext=(185, 17), fontsize=11,
                color=INK, arrowprops={"arrowstyle": "->", "color": INK, "lw": 1})
    fig.subplots_adjust(left=0.13, right=0.98, bottom=0.27, top=0.97)
    fig.savefig(FIG / name, dpi=220, facecolor="white")
    plt.close(fig)
    print("wrote", FIG / name)


if __name__ == "__main__":
    figure("deck_traj_run5a.png",
           [("6c246a3ba7624379b6eb1c47f2ad1c84", "Optimizer alone: 0.457°", BLUE),
            ("ccf40f76b7e74e449f133ed8e6e1907e", "Agentic loop: 0.151°", ORANGE)], (4.7, 3.6), 425)
    figure("deck_traj_run5b.png",
           [("2b559c41d11a41909cbefca4e19fd317", "Baseline only: 14.5°", BLUE),
            ("bdffd6d340d344c9bca0bea8b81f13c7", "Agentic loop: 0.259°", ORANGE)], (4.7, 3.6), 150)
    figure("deck_traj_run7.png",
           [("5c41409ab0874a4f938e6fe728fc20bd", "Optimizer only: 0.291°", BLUE),
            ("f42d7e3a0d2d46c480402aa1b230039b", "Agentic loop, run A: 0.132°", ORANGE),
            ("fb77175212aa40a8adc8bd78e258b586", "Agentic loop, run B (repeat): 0.276°", ORANGE)], (9.1, 3.75), 425)
    checker_fig()
    mock_fig()
