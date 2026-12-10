"""Re-draw the COMSOL snapshot plots for Lab Report 4 with larger, darker labels (data and colors as in src/ionopt/plots.py).

Run from the repo root with the project venv:
    .venv/Scripts/python.exe <this file> "writings and reports/lab4_figs"
Needs the job folders (found through ionopt.paths.job_dir, either results layout) (traj.csv, ions_launch.csv, geometry.json, metrics.json, ions_derived.csv).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize

sys.path.insert(0, "src")
from ionopt import paths, plots as P, units  # noqa: E402
from ionopt.config import load_config  # noqa: E402
from ionopt.results import load_job  # noqa: E402
from ionopt.utils import read_json  # noqa: E402

OUT = Path(sys.argv[1])
DARK = "#202729"
plt.rcParams.update({
    "axes.labelsize": 14, "axes.labelcolor": DARK, "axes.titlesize": 15, "axes.titlecolor": DARK,
    "xtick.labelsize": 13, "ytick.labelsize": 13, "xtick.color": DARK, "ytick.color": DARK,
    "axes.edgecolor": "#666666", "legend.fontsize": 12, "font.family": ["Arial", "DejaVu Sans"],
})
cfg = load_config(None, [], [])
FIGSIZE = (7.0, 4.2)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", OUT / name)


def trajectories(job_id, name):
    d = paths.job_dir(cfg, job_id)
    job, geom = load_job(d), read_json(d / "geometry.json")
    ions = pd.read_csv(d / "ions_launch.csv")
    tr = pd.read_csv(d / "traj.csv").merge(ions[["ion_id", "theta_deg"]], on="ion_id")
    fig, ax = plt.subplots(figsize=FIGSIZE)
    norm = Normalize(0, cfg.spec.launch.theta_max_deg)
    for _, g in tr.groupby("ion_id"):
        r = np.hypot(g["x_m"], g["y_m"]) / units.MM
        ax.plot(g["z_m"] / units.MM, r, color=P.SEQ(norm(g["theta_deg"].iloc[0])), lw=0.7, alpha=0.85)
    P._electrode_rects(ax, geom)
    ax.set_xlim(*P.z_limits_mm(cfg, job.cfg, geom))
    ax.set_ylim(0, 1.5 * P._r_active_mm(cfg))
    ax.set(xlabel="distance from emitter tip z (mm)", ylabel="radial distance r (mm)")
    ax.set_title("Ion trajectories (side view; boxes = lens plates)", loc="left", fontweight="bold")
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=P.SEQ), ax=ax, pad=0.01)
    cb.set_label("emission angle θ (deg)", color=DARK, size=14)
    cb.ax.tick_params(labelsize=12, colors=DARK)
    save(fig, name)


def r_theta(job_id, name):
    mp = read_json(paths.job_dir(cfg, job_id) / "metrics.json")["mapping"]
    th = np.array(mp["theta_deg"])
    r = np.array([np.nan if v is None else v for v in mp["r_mm"]])
    se = np.array([np.nan if v is None else v for v in mp["sigma_E_mm"]])
    st = np.sqrt(np.nan_to_num(se) ** 2 + mp["sigma_mcp_mm"] ** 2)
    ra = P._r_active_mm(cfg)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.fill_between(th, r - st, r + st, color=P.BLUE_LIGHT, lw=0, label="± spread")
    ax.plot(th, r, color=P.BLUE, marker="o", ms=4, label="mean landing radius")
    if mp.get("eval_theta_max_deg") is not None:
        ax.axvspan(mp["eval_theta_max_deg"], cfg.spec.launch.theta_max_deg, color=P.GRID, alpha=0.5, lw=0)
        ax.text(mp["eval_theta_max_deg"] + 0.8, 0.80, "outside the checker's\nevaluation range",
                transform=ax.get_xaxis_transform(), fontsize=13, color=DARK, va="center")
    ax.axhline(ra, color="#666666", lw=0.9, ls="--")
    ax.text(cfg.spec.launch.theta_max_deg, ra, "MCP active area edge ", fontsize=12, color=DARK, va="bottom", ha="right")
    ax.set_xlim(0, cfg.spec.launch.theta_max_deg)
    ax.set_ylim(0, 1.15 * ra)
    ax.set(xlabel="emission angle θ (deg)", ylabel="landing radius on MCP r (mm)")
    ax.set_title("Mapping r(θ)", loc="left", fontweight="bold")
    ax.legend(loc="lower right", frameon=False)
    save(fig, name)


def landing(job_id, name):
    dv = pd.read_csv(paths.job_dir(cfg, job_id) / "ions_derived.csv")
    ra = P._r_active_mm(cfg)
    on = dv[dv["fate"].isin(["mcp_active", "mcp_outside"])]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.hist(on["r_land_mm"], bins=np.linspace(0, 1.1 * ra, 45), weights=on["weight"], color=P.BLUE, rwidth=0.9)
    ax.axvline(ra, color="#666666", lw=0.9, ls="--")
    ax.text(ra, 0.97, " MCP active\n area edge", transform=ax.get_xaxis_transform(), fontsize=12, color=DARK, va="top")
    ax.set_xlim(0, 1.1 * ra)
    ax.set(xlabel="landing radius on MCP r (mm)", ylabel="fraction of emitted ions per bin")
    ax.set_title("Where ions land on the MCP", loc="left", fontweight="bold")
    save(fig, name)


trajectories("f42d7e3a0d2d46c480402aa1b230039b", "run7_agent_best_trajectories.png")
trajectories("2b559c41d11a41909cbefca4e19fd317", "run5b_b0_best_trajectories.png")
trajectories("bdffd6d340d344c9bca0bea8b81f13c7", "run5b_agent_best_trajectories.png")
trajectories("ce7a822afd8c47b9a3e2c46277d89582", "ghost_trajectories.png")
r_theta("ce7a822afd8c47b9a3e2c46277d89582", "ghost_r_theta.png")
landing("ce7a822afd8c47b9a3e2c46277d89582", "ghost_landing.png")
