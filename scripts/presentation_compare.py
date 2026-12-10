"""Presentation figures: optimizer alone (B0) vs agent, runs 5a, 5b and 7 (both run 7 agent halves).

    python scripts/presentation_compare.py            # writes results/comparison_plots/

Edit STYLE (fonts, colors, sizes, formats) and RUNS (labels, subtitles, which runs) below, then rerun.
Data: the run log only (results/runlog.sqlite), through the same functions as scripts/compare_b0_agent.py: every
solve of the B0 study and every solve tagged with the agent run, in order; "best so far" = best worst-case dtheta
among solves that are valid, feasible and collect eta >= eta_min of the run's spec (its config override file).

Writes, each as .png and .svg (vector, for slides):
  <key>_b0_vs_agent      one run: best feasible design so far vs solve #
  all_runs_vs_solves     the runs side by side
  final_best_summary     final best of each arm, per run (bar chart)
  summary.csv            the numbers behind the figures
  README.md              what is here and how to rebuild
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

from compare_b0_agent import agent_solves, b0_solves, best_curve  # noqa: E402
from ionopt.config import load_config  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------- style (edit freely)
STYLE = {
    "font": ["Arial", "DejaVu Sans"],     # Proxima Nova is not installed on this VM      # first installed one is used
    "title_size": 18, "subtitle_size": 12, "label_size": 14, "tick_size": 12, "legend_size": 12, "value_size": 12,
    "label_min_ratio": 1.28,               # end-of-line value labels: min spacing (log scale)
    "colors": {"B0": "#3A6EA5", "agent": "#E07B39", "agent_pc": "#E07B39"},   # blue = baseline, orange = agent highlight
    "linestyles": {"B0": "-", "agent": "-", "agent_pc": (0, (4, 2.5))},  # run 7 repeat: dashed orange
    "ink": "#202729", "muted": "#666666", "grid": "#e1e0d9", "background": "#ffffff",
    "line_width": 2.8,
    "show_points": True,                   # faint dots: every feasible solve
    "point_alpha": 0.18, "point_size": 10,
    "b0_final_line": True,                 # dashed line at B0's final best
    "figsize_single": (10, 5.6),           # inches, 16:9
    "figsize_row": (16, 5.6),
    "figsize_summary": (10, 5.6),
    "dpi": 200,
    "formats": ["png", "svg"],
}

# --------------------------------------------------------------------------- runs (edit labels / subtitles here)
RUNS = [
    {"key": "run5a", "title": "Run 5a: configuration 3, no mesh",
     "subtitle": "500 solves each; agent saw the B0 results", "overrides": "config/exp_c3_nomesh_eta85.yaml",
     "b0": "b0-c3_asbuilt_einzel_nomesh-2d-run5",
     "agents": [("run-5-c3-nomesh-eta85", "agent loop", "agent")]},
    {"key": "run5b", "title": "Run 5b: configuration 1, no mesh",
     "subtitle": "500 solves each; agent saw the B0 results", "overrides": "config/exp_c1_nomesh_eta85.yaml",
     "b0": "b0-c1_asbuilt_einzel_nomesh-2d-run5b",
     "agents": [("run-5b-c1-nomesh-eta85", "agent loop", "agent")]},
    {"key": "run7", "title": "Run 7: configuration 3, 10 LV channels",
     "subtitle": "500 solves each; agents cold-started (no B0 results), run twice",
     "overrides": "config/exp_c3_nomesh_lv10.yaml",
     "b0": "b0-c3_asbuilt_allplates_nomesh_lv10-2d-run7",
     "agents": [("run-7-c3-nomesh-lv10-cold", "agent loop, run A", "agent"),
                ("run-7pc-c3-nomesh-lv10-cold", "agent loop, run B (repeat)", "agent_pc")]},
]
B0_LABEL = "optimizer alone (B0)"
DECK = REPO / "writings and reports" / "final_presentation" / "figs"
# legend of the bar chart: one entry per color
SUMMARY_LEGEND = {"B0": B0_LABEL, "agent": "agent", "agent_pc": "agent, run 7 repeat (lab PC)"}
OUT_DIR = REPO / "results" / "comparison_plots"


README = """# B0 vs agent comparison plots

Built by `scripts/presentation_compare.py` from `results/runlog.sqlite`; rerun it after editing STYLE (fonts, colors,
sizes, formats) or RUNS (titles, labels) at the top of the script. Every figure is written as PNG (200 dpi) and SVG
(vector; text stays editable in PowerPoint / Illustrator).

| file | shows |
|---|---|
| `run5a_b0_vs_agent` | run 5a: best feasible design so far vs solve #, B0 vs agent |
| `run5b_b0_vs_agent` | run 5b: the same |
| `run7_b0_vs_agent` | run 7: B0 vs both agent runs (this machine / AWS, and the lab PC repeat) |
| `all_runs_vs_solves` | the three side by side |
| `final_best_summary` | final best after 500 solves, per run and arm (log scale) |
| `summary.csv` | the numbers: solves, feasible solves, final best, its eta, solve # and job id |

Score: worst-case angular resolution dtheta (deg, lower is better) of solves that are valid, feasible and collect
eta >= 0.85. The detailed per-run comparison (wall-clock time, tightened eta levels, LLM cost) is
`results/runs/<run>/report/compare_b0_agent.md`.
"""


# --------------------------------------------------------------------------- data

def load_run(con, r: dict) -> dict:
    cfg = load_config(None, [], [REPO / r["overrides"]])
    sh, eta = cfg.spec_hash(), cfg.spec.requirements.eta_min
    arms = [{"label": B0_LABEL, "color": "B0", "id": r["b0"], "solves": b0_solves(con, r["b0"], sh)}]
    arms += [{"label": lab, "color": col, "id": rid, "solves": agent_solves(con, rid, sh)}
             for rid, lab, col in r["agents"]]
    for a in arms:
        if not a["solves"]:
            raise SystemExit(f"no solves for {a['id']}")
        a["curve"] = best_curve(a["solves"], eta)
        a["final"] = next((b for b in reversed(a["curve"]) if b is not None), None)
    return {**r, "eta_min": eta, "arms": arms}


# --------------------------------------------------------------------------- drawing

def apply_rc():
    plt.rcParams.update({
        "font.family": STYLE["font"], "axes.labelsize": STYLE["label_size"], "axes.labelcolor": STYLE["ink"],
        "xtick.labelsize": STYLE["tick_size"], "ytick.labelsize": STYLE["tick_size"],
        "xtick.color": STYLE["muted"], "ytick.color": STYLE["muted"], "axes.edgecolor": STYLE["muted"],
        "legend.fontsize": STYLE["legend_size"], "legend.frameon": False,
        "figure.facecolor": STYLE["background"], "axes.facecolor": STYLE["background"],
        "svg.fonttype": "none",            # SVG text stays editable in PowerPoint / Illustrator
    })


def style_ax(ax):
    ax.grid(True, color=STYLE["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}°"))
    ax.yaxis.set_minor_formatter(NullFormatter())


def draw_run(ax, run: dict, legend: bool = True, ylabel: bool = True):
    style_ax(ax)
    finals = []
    for a in run["arms"]:
        col = STYLE["colors"][a["color"]]
        if STYLE["show_points"]:
            pts = [(s["n"], s["score"]) for s in a["solves"] if s["feasible"] and s["eta"] is not None
                   and s["eta"] >= run["eta_min"] - 1e-12]
            if pts:
                ax.scatter(*zip(*pts), s=STYLE["point_size"], color=col, alpha=STYLE["point_alpha"], lw=0, zorder=1)
        pts = [(s["n"], b["score"]) for s, b in zip(a["solves"], a["curve"]) if b is not None]
        if not pts:
            continue
        x, y = map(list, zip(*pts))
        x.append(a["solves"][-1]["n"])
        y.append(y[-1])
        ax.step(x, y, where="post", color=col, lw=STYLE["line_width"], label=a["label"], zorder=3,
                ls=STYLE["linestyles"].get(a["color"], "-"))
        finals.append((x[-1], y[-1], col))
    b0 = run["arms"][0]["final"]
    x_end = max(a["solves"][-1]["n"] for a in run["arms"])
    if STYLE["b0_final_line"] and b0:
        ax.hlines(b0["score"], 0, x_end, color=STYLE["colors"]["B0"], lw=1.2, ls=(0, (5, 4)), alpha=0.7, zorder=2)
    # final value at the right end of each line, pushed apart so close values stay readable
    finals.sort(key=lambda f: f[1])
    ys = [f[1] for f in finals]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] * STYLE["label_min_ratio"])
    shift = 1.0                                               # lowest label stays on its line
    for (x, y, col), yl in zip(finals, ys):
        ax.annotate(f"{y:.3g}°", (x, y), xytext=(x + 0.02 * x_end, yl * shift), textcoords="data", va="center",
                    fontsize=STYLE["value_size"], color=col, fontweight="bold",
                    bbox={"boxstyle": "round,pad=0.15", "fc": STYLE["background"], "ec": "none"})
    curves = [b["score"] for a in run["arms"] for b in a["curve"] if b is not None]
    ax.set_ylim(min(curves) / 1.35, max(curves) * 1.35)
    ax.set_xlim(0, x_end * 1.15)
    ax.set_xlabel("COMSOL simulations run so far")
    if ylabel:   # resolution is finer when dtheta is smaller, so say "lower dtheta", not "lower resolution"
        ax.set_ylabel(f"best angular resolution so far\nδθ (deg), lower δθ is better", fontweight="bold",
                      color=STYLE["ink"])
    if legend:
        ax.legend(loc="upper right")


def titles(fig, title, subtitle):
    fig.text(0.012, 0.975, title, fontsize=STYLE["title_size"], color=STYLE["ink"], fontweight="bold", va="top")
    fig.text(0.012, 0.905, subtitle, fontsize=STYLE["subtitle_size"], color=STYLE["muted"], va="top")


def save(fig, stem: str) -> list[Path]:
    out = []
    for ext in STYLE["formats"]:
        p = OUT_DIR / f"{stem}.{ext}"
        fig.savefig(p, dpi=STYLE["dpi"], facecolor=STYLE["background"])
        out.append(p)
    plt.close(fig)
    return out


def single(run: dict) -> list[Path]:
    fig, ax = plt.subplots(figsize=STYLE["figsize_single"])
    draw_run(ax, run)
    titles(fig, run["title"], run["subtitle"] + "  ·  lower is better")
    fig.subplots_adjust(left=0.12, right=0.97, bottom=0.12, top=0.82)
    return save(fig, f"{run['key']}_b0_vs_agent")


def row(runs: list[dict]) -> list[Path]:
    fig, axs = plt.subplots(1, len(runs), figsize=STYLE["figsize_row"])
    for i, (ax, run) in enumerate(zip(axs, runs)):
        draw_run(ax, run, legend=True, ylabel=i == 0)
        ax.set_title(run["title"], loc="left", fontsize=STYLE["label_size"], color=STYLE["ink"], pad=10)
    titles(fig, "Optimizer alone (B0) vs agent: best feasible design found so far",
           "Worst-case angular resolution dθ, lower is better; 500 solves per arm")
    fig.subplots_adjust(left=0.07, right=0.98, bottom=0.12, top=0.76, wspace=0.22)
    return save(fig, "all_runs_vs_solves")


def summary(runs: list[dict]) -> list[Path]:
    fig, ax = plt.subplots(figsize=STYLE["figsize_summary"])
    style_ax(ax)                                              # log y: 5b's B0 is ~50x the others
    ax.grid(False, axis="x")
    width, ticks, labels, seen = 0.36, [], [], set()
    x = 0.0
    for run in runs:
        arms = run["arms"]
        start = x - width * (len(arms) - 1) / 2
        for i, a in enumerate(arms):
            v = a["final"]["score"] if a["final"] else float("nan")
            lab = SUMMARY_LEGEND[a["color"]] if a["color"] not in seen else None
            seen.add(a["color"])
            xi = start + i * width
            ax.bar(xi, v, width * 0.92, color=STYLE["colors"][a["color"]], label=lab)
            ax.text(xi, v, f"{v:.3f}°", ha="center", va="bottom", fontsize=STYLE["value_size"], color=STYLE["ink"])
        ticks.append(x)
        labels.append(run["title"].split(":")[0])
        x += 1.3
    ax.set_xticks(ticks, labels, fontsize=STYLE["label_size"], color=STYLE["ink"])
    ax.set_ylim(0.05, 40)
    ax.set_ylabel("final best worst-case dθ (log)")
    ax.legend(loc="upper right")
    titles(fig, "Best design after 500 solves", "Feasible designs with η ≥ 0.85; lower is better")
    fig.subplots_adjust(left=0.11, right=0.97, bottom=0.1, top=0.82)
    return save(fig, "final_best_summary")


def deck(runs: list[dict]) -> list[Path]:
    """Figures for the final presentation: no figure titles (the slide has one), sized for a slide."""
    DECK.mkdir(parents=True, exist_ok=True)
    out = []
    # the talk names the arms in plain words: test 1 (run 5b) = "baseline only", test 2 (run 7) = "optimizer only"
    names = {"run5a": ["optimizer alone", "agentic loop"], "run5b": ["baseline only", "agentic loop"],
             "run7": ["optimizer only", "agentic loop, run A", "agentic loop, run B (repeat)"]}
    by = {r["key"]: {**r, "arms": [{**a, "label": n} for a, n in zip(r["arms"], names[r["key"]])]} for r in runs}
    # drawn at the size they appear on the slide, so font sizes are real points
    for key, size, left in [("run5a", (4.5, 3.6), 0.25), ("run5b", (4.5, 3.6), 0.25), ("run7", (5.6, 3.7), 0.2)]:
        with plt.rc_context({"axes.labelsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12,
                             "legend.fontsize": 12}):
            fig, ax = plt.subplots(figsize=size)
            draw_run(ax, by[key])
            ax.legend(loc="upper right", handlelength=1.6)
            fig.subplots_adjust(left=left, right=0.97, bottom=0.15, top=0.97)
            p = DECK / f"deck_{key}.png"
            fig.savefig(p, dpi=STYLE["dpi"], facecolor=STYLE["background"])
            out.append(p)
            plt.close(fig)
    return out


def write_csv(runs: list[dict]) -> Path:
    p = OUT_DIR / "summary.csv"
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["run", "arm", "id", "eta_min", "solves", "feasible_solves", "final_best_deg", "final_best_eta",
                    "found_at_solve", "best_job_id"])
        for run in runs:
            for a in run["arms"]:
                f = a["final"]
                n_ok = sum(1 for b in a["solves"] if b["feasible"] and b["eta"] is not None
                           and b["eta"] >= run["eta_min"] - 1e-12)
                w.writerow([run["key"], a["label"], a["id"], run["eta_min"], len(a["solves"]), n_ok,
                            f and round(f["score"], 4), f and round(f["eta"], 4), f and f["n"], f and f["job_id"]])
    return p


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    apply_rc()
    con = sqlite3.connect(f"file:{(REPO / 'results' / 'runlog.sqlite').as_posix()}?mode=ro", uri=True)
    runs = [load_run(con, r) for r in RUNS]
    written = [p for r in runs for p in single(r)] + row(runs) + summary(runs) + deck(runs) + [write_csv(runs)]
    (OUT_DIR / "README.md").write_text(README, encoding="utf-8")
    written.append(OUT_DIR / "README.md")
    for p in written:
        print(f"written: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
