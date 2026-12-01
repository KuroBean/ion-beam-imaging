"""Compare the optimizer-alone baseline (B0 study) with an agent run: best feasible design found vs solves and time.

    python scripts/compare_b0_agent.py <b0_study_id> <agent_run_id> [--overrides F ...] [--set k=v ...]

Writes results/runs/<agent_run_id>/report/:
  compare_b0_agent.png   best-feasible-so-far worst-case dtheta vs solve index and vs wall-clock hours (at the spec's
                         eta_min), the final best at tightened collection levels, and vs solves at eta >= 0.90/0.95/0.98
  compare_b0_agent.md    table: final bests, when the agent first beats B0's final best, solves to come within 10% of
                         each run's own final best, wall time, agent LLM cost, final bests at the tightened eta levels

Solves counted:
  B0     every job of the B0 study, in created_at order
  agent  every job tagged with the agent run's run_id (config_json tags: optimizer trials and editor
         equivalence/smoke runs alike; all spend the budget), in created_at order
Metrics: each job's row under the current spec hash (cfg.spec_hash()); a job without one falls back to its latest
metrics row (the table flags how many did). A solve is "feasible at eta >= x" when it is valid and feasible under
the spec AND its eta >= x. Hours: from the start of the first solve (its created_at minus its solve time; jobs are
recorded when the solve finishes) to the finish of each solve, so the agent's LLM time between studies is included.
Reads only the run log (results/runlog.sqlite); with --agent-db the agent run (jobs, metrics, LLM calls) is read
from that copy instead, e.g. the same run id run on another machine:
    python scripts/compare_b0_agent.py <b0> <run> --overrides F --agent-db results/aws/runlog.sqlite --name compare_b0_agent_aws
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

from ionopt.config import load_config  # noqa: E402

# dataviz reference palette (light), as in scripts/agent_run_report.py: categorical slots in fixed order, ink, grid
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#fcfcfb"
COL = {"B0": SERIES[0], "agent": SERIES[1]}       # slot 1 = baseline, slot 2 = agent, in every panel
TIGHT = (0.90, 0.95, 0.98)
WITHIN = 0.10                                    # "within 10% of the run's own final best"


# --------------------------------------------------------------------------- data


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s)


def load_solves(con: sqlite3.Connection, jobs: list[tuple], spec_hash: str) -> list[dict]:
    """jobs: (job_id, created_at, solve_time_s, status, backend, config_json) rows. One dict per solve, in order."""
    out = []
    for jid, created, solve_s, status, backend, cj in sorted(jobs, key=lambda r: (r[1] or "", r[0])):
        m = con.execute("select valid, feasible, score, eta, spec_hash from metrics where job_id = ? "
                        "order by (spec_hash = ?) desc, created_at desc, rowid desc limit 1",
                        (jid, spec_hash)).fetchone()
        tags = json.loads(cj or "{}").get("tags", {})
        valid, feas, score, eta, sh = m if m else (0, 0, None, None, None)
        out.append({"job_id": jid, "created_at": created, "solve_s": solve_s or 0.0, "status": status,
                    "backend": backend, "purpose": tags.get("purpose"), "round": tags.get("round"),
                    "valid": bool(valid), "feasible": bool(valid and feas and score is not None),
                    "score": score, "eta": eta, "has_metrics": m is not None, "current_spec": sh == spec_hash})
    if out:
        t0 = _t(out[0]["created_at"]).timestamp() - out[0]["solve_s"]
        for i, s in enumerate(out, 1):
            s["n"] = i
            s["hours"] = (_t(s["created_at"]).timestamp() - t0) / 3600.0
    return out


def b0_solves(con, study_id: str, spec_hash: str) -> list[dict]:
    rows = con.execute("select job_id, created_at, solve_time_s, status, backend, config_json from jobs "
                       "where study_id = ?", (study_id,)).fetchall()
    return load_solves(con, rows, spec_hash)


def agent_solves(con, run_id: str, spec_hash: str) -> list[dict]:
    rows = con.execute("select job_id, created_at, solve_time_s, status, backend, config_json from jobs "
                       "where config_json like ?", (f"%{run_id}%",)).fetchall()
    rows = [r for r in rows if json.loads(r[5] or "{}").get("tags", {}).get("run_id") == run_id]
    return load_solves(con, rows, spec_hash)


def ok(s: dict, eta_thr: float | None) -> bool:
    return s["feasible"] and (eta_thr is None or (s["eta"] is not None and s["eta"] >= eta_thr - 1e-12))


def best_curve(solves: list[dict], eta_thr: float | None) -> list[dict | None]:
    """Best qualifying solve so far after each solve (None before the first)."""
    cur, out = None, []
    for s in solves:
        if ok(s, eta_thr) and (cur is None or s["score"] < cur["score"]):
            cur = s
        out.append(cur)
    return out


def first_at_or_below(curve: list[dict | None], solves: list[dict], level: float, strict: bool = False):
    for s, b in zip(solves, curve):
        if b is not None and (b["score"] < level if strict else b["score"] <= level):
            return s
    return None


def llm_cost(con, run_id: str) -> dict:
    r = con.execute("select count(*), sum(cost_usd), sum(duration_s) from agent_calls where run_id = ?",
                    (run_id,)).fetchone()
    run = con.execute("select started_at, finished_at, stop_reason, solves_used, best_job_id, best_score "
                      "from agent_runs where run_id = ?", (run_id,)).fetchone()
    return {"n_calls": r[0] or 0, "cost_usd": r[1], "llm_s": r[2],
            "run": dict(zip(("started_at", "finished_at", "stop_reason", "solves_used", "best_job_id",
                             "best_score"), run)) if run else None}


# --------------------------------------------------------------------------- figure


def _style(ax, title: str, xlabel: str, ylabel: str | None):
    ax.set_facecolor(SURFACE)
    ax.grid(True, which="major", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)


def _logy(ax):
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_formatter(NullFormatter())


def _step(ax, xs, curve, col, label, lw=2.0):
    pts = [(x, b["score"]) for x, b in zip(xs, curve) if b is not None]
    if not pts:
        return
    x, y = zip(*pts)
    ax.step(list(x) + [xs[-1]], list(y) + [y[-1]], where="post", color=col, linewidth=lw, label=label, zorder=3)


def _curve_range(runs: dict[str, list[dict]], eta_thr: float | None) -> tuple[float, float]:
    """y range of the best-so-far curves (not of every solve, so a few wild runs don't flatten them)."""
    ys = [b["score"] for sol in runs.values() for b in best_curve(sol, eta_thr) if b is not None]
    return min(ys) / 1.4, max(ys) * 1.4


def figure(path: Path, runs: dict[str, list[dict]], eta_min: float, labels: dict[str, str], b0_id: str,
           run_id: str) -> None:
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(2, 3, figsize=(15.5, 8.6), facecolor=SURFACE,
                            gridspec_kw={"hspace": 0.42, "wspace": 0.22})
    ylab = "best worst-case dθ so far (deg, log)"
    ylo, yhi = _curve_range(runs, eta_min)

    # (a) vs solves, at eta_min: faint dots = every feasible solve, step = best so far
    ax = axs[0, 0]
    for k, sol in runs.items():
        fe = [s for s in sol if ok(s, eta_min)]
        ax.scatter([s["n"] for s in fe], [s["score"] for s in fe], s=7, color=COL[k], alpha=0.22, linewidths=0,
                   zorder=2)
        _step(ax, [s["n"] for s in sol], best_curve(sol, eta_min), COL[k], labels[k])
    b0_final = best_curve(runs["B0"], eta_min)[-1]
    if b0_final is not None:
        ax.axhline(b0_final["score"], color=INK2, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
        hit = first_at_or_below(best_curve(runs["agent"], eta_min), runs["agent"], b0_final["score"], strict=True)
        if hit is not None:
            ax.scatter([hit["n"]], [best_curve(runs["agent"], eta_min)[hit["n"] - 1]["score"]], s=70,
                       facecolors="none", edgecolors=INK, linewidths=1.2, zorder=4)
            ax.annotate(f"agent beats B0's final best at solve {hit['n']}",
                        (hit["n"], best_curve(runs["agent"], eta_min)[hit["n"] - 1]["score"]),
                        xytext=(10, 6), textcoords="offset points", fontsize=8.5, color=INK2)
    _logy(ax)
    ax.set_ylim(ylo, yhi)
    _style(ax, f"(a) vs solves, η ≥ {eta_min:g} (spec)", "solve #", ylab)

    # (b) vs wall-clock hours, at eta_min
    ax = axs[0, 1]
    for k, sol in runs.items():
        _step(ax, [s["hours"] for s in sol], best_curve(sol, eta_min), COL[k], labels[k])
    if b0_final is not None:
        ax.axhline(b0_final["score"], color=INK2, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    _logy(ax)
    ax.set_ylim(ylo, yhi)
    _style(ax, f"(b) vs wall-clock hours, η ≥ {eta_min:g}", "hours since the first solve started", None)

    # (c) final best vs required collection
    ax = axs[0, 2]
    levels = [eta_min] + [x for x in TIGHT if x > eta_min]
    for j, (k, sol) in enumerate(runs.items()):
        xs, ys = [], []
        for x in levels:
            b = best_curve(sol, x)[-1]
            if b is not None:
                xs.append(x + (j - 0.5) * 0.004)
                ys.append(b["score"])
        ax.plot(xs, ys, color=COL[k], linewidth=1.2, alpha=0.6, zorder=2)
        ax.scatter(xs, ys, s=64, color=COL[k], edgecolors=SURFACE, linewidths=2, zorder=3, label=labels[k])
        for x, y in zip(xs, ys):
            ax.annotate(f"{y:.3g}", (x, y), xytext=(0, 8), textcoords="offset points", ha="center",
                        fontsize=8, color=INK2)
    _logy(ax)
    ax.set_xticks(levels)
    ax.set_xticklabels([f"{x:g}" for x in levels])
    ax.set_xlim(levels[0] - 0.02, levels[-1] + 0.02)
    _style(ax, "(c) final best vs required collection", "η required (feasible and η ≥ x)",
           "final best worst-case dθ (deg, log)")

    # (d-f) vs solves at tightened eta
    for ax, x in zip(axs[1], TIGHT):
        sc = [s["score"] for r in runs.values() for s in r if ok(s, x)]
        for k, sol in runs.items():
            _step(ax, [s["n"] for s in sol], best_curve(sol, x), COL[k], labels[k])
        _logy(ax)
        if sc:
            ax.set_ylim(*_curve_range(runs, x))
        else:
            ax.text(0.5, 0.5, f"no solve reached η ≥ {x:g}", transform=ax.transAxes, ha="center", color=MUTED)
        _style(ax, f"({'def'[TIGHT.index(x)]}) vs solves, feasible and η ≥ {x:g}", "solve #",
               ylab if x == TIGHT[0] else None)
    for ax in axs.flat:
        ax.set_xlim(left=0)
    axs[0, 2].set_xlim(levels[0] - 0.02, levels[-1] + 0.02)

    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.06, 0.955), ncol=2, frameon=False, fontsize=9.5,
               labelcolor=INK2)
    fig.suptitle(f"B0 (study {b0_id}) vs agent run {run_id}: best feasible design found so far "
                 "(lower is better; dashed = B0's final best)", x=0.06, y=0.99, ha="left", fontsize=11, color=INK)
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


# --------------------------------------------------------------------------- table


def _f(x, fmt=".3f", none="-"):
    return none if x is None or (isinstance(x, float) and math.isnan(x)) else format(x, fmt)


def summary(sol: list[dict], eta_thr: float | None) -> dict:
    cur = best_curve(sol, eta_thr)
    fin = cur[-1] if cur else None
    near = first_at_or_below(cur, sol, fin["score"] * (1 + WITHIN)) if fin else None
    return {"final": fin, "near": near, "n_feasible": sum(ok(s, eta_thr) for s in sol)}


def report_md(runs: dict[str, list[dict]], eta_min: float, b0_id: str, run_id: str, spec_hash: str,
              llm: dict, png: str) -> str:
    sm = {k: summary(v, eta_min) for k, v in runs.items()}
    lines = [f"# B0 vs agent: `{b0_id}` vs `{run_id}`", "",
             "Generated by `scripts/compare_b0_agent.py` from the run log. Score = worst-case dθ (deg, lower is "
             f"better); feasible = valid and feasible under the current spec (`{spec_hash[:12]}`, eta_min "
             f"{eta_min:g}). Agent solves = every job tagged with the run id (optimizer trials and editor runs).", "",
             f"![comparison]({png})", "", f"## At the spec's eta_min ({eta_min:g})", "",
             "| | B0 (optimizer alone) | agent |", "|---|---|---|"]

    def row(name, fn):
        lines.append(f"| {name} | {fn('B0')} | {fn('agent')} |")

    def fin(k, key):
        f = sm[k]["final"]
        return f if f is None else f[key]

    row("solves", lambda k: str(len(runs[k])))
    row("feasible solves", lambda k: str(sm[k]["n_feasible"]))
    row("final best score (deg)", lambda k: _f(fin(k, "score")))
    row("its eta", lambda k: _f(fin(k, "eta")))
    row("its job id", lambda k: f"`{fin(k, 'job_id')}`" if sm[k]["final"] else "-")
    row("found at solve #", lambda k: _f(fin(k, "n"), "d"))
    row("found after (h)", lambda k: _f(fin(k, "hours"), ".2f"))
    row(f"solves to within {WITHIN:.0%} of own final best",
        lambda k: (f"{sm[k]['near']['n']} ({sm[k]['near']['hours']:.2f} h; best then "
                   f"{best_curve(runs[k], eta_min)[sm[k]['near']['n'] - 1]['score']:.3f})") if sm[k]["near"] else "-")
    row("total wall time (h)", lambda k: _f(runs[k][-1]["hours"] if runs[k] else None, ".2f"))
    row("solver time, sum (h)", lambda k: _f(sum(s["solve_s"] for s in runs[k]) / 3600, ".2f"))
    b0f = sm["B0"]["final"]
    if b0f is not None:
        hit = first_at_or_below(best_curve(runs["agent"], eta_min), runs["agent"], b0f["score"], strict=True)
        hit_txt = f"solve {hit['n']} ({hit['hours']:.2f} h)" if hit else "never"
        row("first beats B0's final best", lambda k: "-" if k == "B0" else hit_txt)
        if sm["agent"]["final"] is not None:
            ratio = b0f["score"] / sm["agent"]["final"]["score"]
            row("B0 final / agent final", lambda k: "-" if k == "B0" else f"{ratio:.2f}×")
    cost = llm["cost_usd"]
    row("LLM calls / cost", lambda k: "-" if k == "B0" else
        (f"{llm['n_calls']} calls, ${cost:.2f}, {llm['llm_s'] / 3600:.2f} h of call time" if cost is not None
         else f"{llm['n_calls']} calls, cost not recorded"))
    purposes = {}
    for s in runs["agent"]:
        purposes[s["purpose"] or "?"] = purposes.get(s["purpose"] or "?", 0) + 1
    row("solves by purpose", lambda k: "-" if k == "B0" else ", ".join(f"{p} {n}" for p, n in purposes.items()))
    row("solves scored under an older spec / unscored",
        lambda k: f"{sum(s['has_metrics'] and not s['current_spec'] for s in runs[k])} / "
                  f"{sum(not s['has_metrics'] for s in runs[k])}")

    lines += ["", "## Tightened collection (feasible AND eta >= x)", "",
              "| eta >= | B0 best (deg) | B0 eta | B0 solve # | B0 job | agent best (deg) | agent eta | agent solve # "
              "| agent job | agent first beats B0's best at this level |", "|---|---|---|---|---|---|---|---|---|---|"]
    for x in TIGHT:
        sb, sa = summary(runs["B0"], x)["final"], summary(runs["agent"], x)["final"]
        beat = "-"
        if sb is not None:
            h = first_at_or_below(best_curve(runs["agent"], x), runs["agent"], sb["score"], strict=True)
            beat = f"solve {h['n']}" if h else "never"
        elif sa is not None:
            beat = f"B0 none; agent first at solve {first_at_or_below(best_curve(runs['agent'], x), runs['agent'], 1e9)['n']}"

        def cells(s):
            return [_f(s and s["score"]), _f(s and s["eta"]), _f(s and s["n"], "d"), f"`{s['job_id']}`" if s else "-"]
        lines.append("| " + " | ".join([f"{x:g}"] + cells(sb) + cells(sa) + [beat]) + " |")
    run = llm.get("run")
    if run:
        lines += ["", f"Agent run record: started {run['started_at']}, finished {run['finished_at']}, stop reason "
                  f"{run['stop_reason']}, solves used {run['solves_used']}, best `{run['best_job_id']}` "
                  f"({run['best_score']})."]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("b0_study_id")
    ap.add_argument("agent_run_id")
    ap.add_argument("--overrides", action="append", default=[], help="config override files (as the runs used)")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--agent-db", default=None,
                    help="read the agent run from this run log instead (e.g. a copy from another machine, "
                         "results/aws/runlog.sqlite); B0 still comes from the local run log")
    ap.add_argument("--b0-db", default=None,
                    help="read the B0 study from this run log instead (e.g. an export from another machine)")
    ap.add_argument("--name", default="compare_b0_agent", help="output file stem (e.g. compare_b0_agent_aws)")
    a = ap.parse_args()

    cfg = load_config(None, a.set, a.overrides)
    spec_hash = cfg.spec_hash()
    eta_min = cfg.spec.requirements.eta_min
    out = cfg.path("results_dir") / "runs" / a.agent_run_id / "report"
    out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(cfg.path("db_path")))
    acon = sqlite3.connect(f"file:{Path(a.agent_db).resolve().as_posix()}?mode=ro", uri=True) if a.agent_db else con
    bcon = sqlite3.connect(f"file:{Path(a.b0_db).resolve().as_posix()}?mode=ro", uri=True) if a.b0_db else con
    runs = {"B0": b0_solves(bcon, a.b0_study_id, spec_hash), "agent": agent_solves(acon, a.agent_run_id, spec_hash)}
    for k, v in runs.items():
        if not v:
            raise SystemExit(f"no solves found for {k} ({a.b0_study_id if k == 'B0' else a.agent_run_id})")
        if not any(ok(s, eta_min) for s in v):
            print(f"warning: no feasible solve for {k}")
    llm = llm_cost(acon, a.agent_run_id)
    labels = {"B0": f"B0, optimizer alone ({len(runs['B0'])} solves)",
              "agent": f"agent ({len(runs['agent'])} solves)"}

    png = out / f"{a.name}.png"
    figure(png, runs, eta_min, labels, a.b0_study_id, a.agent_run_id)
    md = report_md(runs, eta_min, a.b0_study_id, a.agent_run_id, spec_hash, llm, png.name)
    (out / f"{a.name}.md").write_text(md, encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):          # Windows consoles default to cp1252 (no theta)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(md)
    print(f"written: {png}\nwritten: {out / (a.name + '.md')}")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    raise SystemExit(main())
