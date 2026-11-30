#!/usr/bin/env python3
"""Storm x load crossing: the four policies under storms (COHORT) and scattered outages at each load.

The published grid varies one factor at a time, so the storm regime exists at rho = 0.7 only. The
crossing adds `storm_rho0.4`, `storm_rho0.9` and `storm_rho1.1` (ScenarioGrid.crossing(), 20 seeds
each in results/crossing) and puts them next to the existing cells:

    load rho          0.4            0.7      0.9            1.1
    scattered         rho0.4         base     rho0.9         rho1.1
    storm             storm_rho0.4   storm    storm_rho0.9   storm_rho1.1

Same statistics as analysis/stats.py (its functions are imported, see docs/STATISTICS.md): Student-t
95% CIs, paired comparisons on per-seed log-ratios (t-test and Wilcoxon, Holm within each family of
6 pairs), "better" only when both tests agree. The BCa cross-check is left out so the numbers of the
four published cells stay exactly those of analysis/stats/cells.csv. Benjamini-Hochberg q-values are
taken over the comparisons of this crossing only.

Inputs : results/runs, results/replications, results/crossing (run CSVs)
Outputs: analysis/crossing/*.csv, analysis/CROSSING.md, analysis/figures/crossing_*.png

Usage:   python analysis/crossing.py [--alpha 0.05] [--no-figures]
"""
import argparse
import csv
import math
import sys
import warnings
from itertools import combinations

import numpy as np
import stats as S  # analysis/stats.py (the script's directory is on sys.path): loading, tests, formatting

ROOT = S.ROOT
LOADS = [0.4, 0.7, 0.9, 1.1]
REGIMES = {
    "scattered": ["rho0.4", "base", "rho0.9", "rho1.1"],
    "storm": ["storm_rho0.4", "storm", "storm_rho0.9", "storm_rho1.1"],
}
REGIME_VI = {"scattered": "rải rác", "storm": "storm"}
HEADLINE = ["newDelayMean", "backDelayMean", "backlogPeak", "drainMean", "backDelivered"]


def analyse(runs, alpha):
    cells, pairs, winners = [], [], []
    for regime, scens in REGIMES.items():
        for rho, sc in zip(LOADS, scens):
            for key, _label, _unit, direction in S.METRICS:
                seeds, data = S.paired_matrix(runs, sc, key)
                if not seeds:
                    continue
                means = {}
                for p in S.POLICIES:
                    ci = S.t_ci(data[p], alpha)
                    cells.append(dict(regime=regime, rho=rho, scenario=sc, metric=key, policy=p, n=ci["n"],
                                      mean=ci["mean"], sd=ci["sd"], ci_lo=ci["lo"], ci_hi=ci["hi"]))
                    means[p] = ci["mean"]
                fr = S.friedman(data)
                family = []
                for a, b in combinations(S.POLICIES, 2):
                    r = S.paired(data[a], data[b], alpha, direction)
                    family.append(dict(regime=regime, rho=rho, scenario=sc, metric=key, a=a, b=b, **r))
                for f, h, hw in zip(family, S.holm([f["p_t"] for f in family]),
                                    S.holm([f["p_w"] for f in family])):
                    f["p_t_holm"], f["p_w_holm"] = float(h), float(hw)
                pairs.extend(family)
                valid = [p for p in S.POLICIES if not math.isnan(means[p])]
                if not valid:
                    continue
                ranked = sorted(valid, key=lambda p: means[p], reverse=(direction == "max"))
                best, tied = ranked[0], []
                for p in ranked[1:]:
                    f = next(f for f in family if {f["a"], f["b"]} == {best, p})
                    robust = all(not math.isnan(f[k]) and f[k] < alpha for k in ("p_t_holm", "p_w_holm"))
                    if not robust or not S.favours(f, best, direction):
                        tied.append(p)
                # a policy without any value (drain time: no drain completed in any seed) is neither
                # beaten nor tied, so the best policy cannot be called robustly better than all others
                missing = [p for p in S.POLICIES if p not in valid]
                winners.append(dict(regime=regime, rho=rho, scenario=sc, metric=key, best=best,
                                    tied="+".join(tied), ranking=" > ".join(ranked), friedman_p=fr["p"],
                                    friedman_W=fr["W"], n=len(seeds), missing="+".join(missing)))
    for f, q in zip(pairs, S.bh([f["p_t"] for f in pairs])):
        f["q_bh"] = float(q)
    return cells, pairs, winners


def storm_effect(runs, alpha):
    """Per policy and load: storm / scattered ratio of each metric, paired by seed (same seed, same
    arrival streams; only the outage regime differs)."""
    rows = []
    for rho, sc0, sc1 in zip(LOADS, REGIMES["scattered"], REGIMES["storm"]):
        for key, _label, _unit, direction in S.METRICS:
            for p in S.POLICIES:
                seeds = sorted({k[2] for k in runs if k[0] == sc0 and k[1] == p} &
                               {k[2] for k in runs if k[0] == sc1 and k[1] == p})
                if len(seeds) < 2:
                    continue
                a = np.array([runs[(sc1, p, s)][key] for s in seeds], dtype=float)
                b = np.array([runs[(sc0, p, s)][key] for s in seeds], dtype=float)
                r = S.paired(a, b, alpha, direction)
                rows.append(dict(rho=rho, metric=key, policy=p, n=r["n"], storm_over_scattered=r["ratio"],
                                 ratio_lo=r["ratio_lo"], ratio_hi=r["ratio_hi"], p_t=r["p_t"], p_w=r["p_w"]))
    return rows


# ------------------------------------------------------------------------------ output

def cell_of(cells, sc, key, p):
    return next((c for c in cells if c["scenario"] == sc and c["metric"] == key and c["policy"] == p), None)


def winner_of(winners, sc, key):
    return next((w for w in winners if w["scenario"] == sc and w["metric"] == key), None)


def winner_text(w):
    if w is None:
        return "—"
    names = [S.NICE[w["best"]]] + ([S.NICE[t] for t in w["tied"].split("+")] if w["tied"] else [])
    if w["missing"]:
        return " = ".join(names) + " (no value: " + ", ".join(S.NICE[m] for m in w["missing"].split("+")) + ")"
    return " = ".join(names) + ("" if w["tied"] else " ✓")


def fmt_cell(c, unit, n_all):
    if c is None or math.isnan(c["mean"]):
        return "—"
    txt = f"{S.fmt(c['mean'], unit)} [{S.fmt(c['ci_lo'], unit)}; {S.fmt(c['ci_hi'], unit)}]"
    return txt + (f" (n = {c['n']})" if c["n"] < n_all else "")


def markdown(runs, cells, winners, effects, alpha, path):
    n_cross = sum(1 for k in runs if k[0] in REGIMES["storm"][:1] + REGIMES["storm"][2:])
    lines = [
        "# Storm × load crossing (generated)",
        "",
        ("Generated by `analysis/crossing.py`. The storm regime of the grid (`storm`: every 120 s, 3 of "
         "the 6 edges drop together, storms only) at the four load levels of the ρ sweep, next to the "
         "scattered regime at the same loads: 8 cells × 4 policies × 20 replications (seeds 0-19), "
         f"{n_cross} of the runs new in `results/crossing`. Method as in [`STATS.md`](STATS.md) and "
         "[`docs/STATISTICS.md`](../docs/STATISTICS.md): mean [95% t-CI], comparisons paired by seed."),
        "",
        ("**Best** = best mean; `=` lists the policies that are not robustly different from it (paired "
         f"t-test and Wilcoxon signed-rank on the per-seed log-ratio, Holm, α = {alpha}); ✓ = the best "
         "policy is robustly better than all three others; *no value* = the metric is undefined in every "
         "seed (drain time: no drain completed in the window, see docs/MODEL.md), so no ✓ is given. "
         "A mean that covers only some of the seeds (the metric is undefined in the others) carries its `n`."),
        "",
        "## 1. Best policy per regime and load",
        "",
    ]
    for key in HEADLINE:
        label, unit, direction = S.METRIC[key][1], S.METRIC[key][2], S.METRIC[key][3]
        arrow = "↓" if direction == "min" else "↑"
        lines += [f"### {label} ({unit}, {arrow})", "",
                  "| regime | " + " | ".join(f"ρ = {r}" for r in LOADS) + " |",
                  "|---|" + "---|" * len(LOADS)]
        for regime, scens in REGIMES.items():
            lines.append(f"| {regime} | " + " | ".join(winner_text(winner_of(winners, sc, key)) for sc in scens) + " |")
        lines.append("")
    lines += ["## 2. Means per cell", ""]
    for key in HEADLINE:
        label, unit = S.METRIC[key][1], S.METRIC[key][2]
        lines += [f"### {label} ({unit})", "",
                  "| regime | ρ | " + " | ".join(S.NICE[p] for p in S.POLICIES) + " |",
                  "|---|---|" + "---|" * len(S.POLICIES)]
        for regime, scens in REGIMES.items():
            for rho, sc in zip(LOADS, scens):
                w = winner_of(winners, sc, key)
                n_all = w["n"] if w is not None else 0  # seeds run for all four policies
                row = []
                for p in S.POLICIES:
                    txt = fmt_cell(cell_of(cells, sc, key, p), unit, n_all)
                    if w is not None and p == w["best"] and txt != "—":
                        txt = f"**{txt}**"
                    row.append(txt)
                lines.append(f"| {regime} | {rho} | " + " | ".join(row) + " |")
        lines.append("")
    def exposure(regime):  # outages per run and share of the generated data that became backfill
        rows = [v for k, v in runs.items() if k[0] in REGIMES[regime] and k[1] == "fifo"]
        back = sum(r["genBack"] for r in rows) / sum(r["genBack"] + r["genNew"] for r in rows)
        return sum(r["outages"] for r in rows) / len(rows), back

    (o_sc, b_sc), (o_st, b_st) = exposure("scattered"), exposure("storm")
    lines += ["## 3. What a storm costs each policy at each load", "",
              "Ratio storm / scattered of the same policy at the same load (geometric mean of the per-seed",
              "ratios, 95% CI); `—` where a value is zero or undefined in some seed. The two regimes differ",
              (f"in two ways at once: storms drop edges together, and the storms-only regime also has fewer "
               f"outages ({o_st:.1f} per run against {o_sc:.1f}), so less data becomes backfill "
               f"({100 * b_st:.0f}% of the generated data against {100 * b_sc:.0f}%). A ratio mixes both effects."),
              ""]
    for key in HEADLINE:
        label = S.METRIC[key][1]
        lines += [f"### {label}", "",
                  "| ρ | " + " | ".join(S.NICE[p] for p in S.POLICIES) + " |",
                  "|---|" + "---|" * len(S.POLICIES)]
        for rho in LOADS:
            row = []
            for p in S.POLICIES:
                e = next((e for e in effects if e["rho"] == rho and e["metric"] == key and e["policy"] == p), None)
                if e is None or math.isnan(e["storm_over_scattered"]):
                    row.append("—")
                else:
                    row.append(f"×{e['storm_over_scattered']:.2f} [{e['ratio_lo']:.2f}; {e['ratio_hi']:.2f}]")
            lines.append(f"| {rho} | " + " | ".join(row) + " |")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def figures(runs, cells, figdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figdir.mkdir(parents=True, exist_ok=True)
    keys = ["newDelayMean", "backDelayMean", "backlogPeak", "backDelivered"]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.2))
    for ax, key in zip(axes.flat, keys):
        label, unit = S.METRIC[key][1], S.METRIC[key][2]
        for p in S.POLICIES:
            for regime, style in (("scattered", "--"), ("storm", "-")):
                xs, ys, lo, hi = [], [], [], []
                for rho, sc in zip(LOADS, REGIMES[regime]):
                    c = cell_of(cells, sc, key, p)
                    if c is None or math.isnan(c["mean"]):
                        continue
                    xs.append(rho)
                    ys.append(c["mean"])
                    lo.append(c["mean"] - c["ci_lo"])
                    hi.append(c["ci_hi"] - c["mean"])
                ax.errorbar(xs, ys, yerr=[lo, hi], color=S.COLOR[p], ls=style, marker="o" if regime == "storm" else "s",
                            ms=3.5, lw=1.2, capsize=2, label=f"{S.NICE[p]} ({regime})")
        if key != "backDelivered":
            ax.set_yscale("log")
            S.plain_log_axis(ax, "y")
        ax.set_xticks(LOADS)
        ax.set_xlabel("load rho")
        ax.set_ylabel(f"{label} ({unit})")
        ax.grid(alpha=0.3)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=7.5)
    fig.suptitle("Storm (solid) vs scattered (dashed) outages across the load levels, 20 seeds, 95% CI", fontsize=10)
    fig.tight_layout(rect=(0, 0.08, 1, 0.97))
    fig.savefig(figdir / "crossing_rho.png", dpi=150)
    plt.close(fig)

    # drain dynamics of one replication (seed 0) under storms at high load
    tick_dir = ROOT / "results" / "crossing"
    panels = [("storm_rho0.9", "storm, rho = 0.9"), ("storm_rho1.1", "storm, rho = 1.1 (overload)")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    for ax, (sc, title) in zip(axes, panels):
        for p in S.POLICIES:
            f = tick_dir / sc / f"run_{sc}_s0_{p}_tick.csv"
            if not f.exists():
                continue
            t, back = [], []
            with open(f, newline="") as fh:
                for row in csv.DictReader(fh):
                    t.append(float(row["t"]))
                    back.append(int(row["backlogBackTot"]))
            ax.plot(t, back, color=S.COLOR[p], lw=1.0, label=S.NICE[p])
        ax.set_title(title + ", seed 0", fontsize=10)
        ax.set_xlabel("simulated time (s)")
        ax.set_ylabel("accumulated backlog (units)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(figdir / "crossing_ticks.png", dpi=150)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--no-figures", action="store_true")
    args = ap.parse_args(argv)
    warnings.filterwarnings("ignore", category=UserWarning, module="scipy")
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="scipy")

    roots = [ROOT / "results" / d for d in ("runs", "replications", "crossing")]
    wanted = {sc for scens in REGIMES.values() for sc in scens}
    runs = {k: v for k, v in S.load_runs([r for r in roots if r.exists()]).items() if k[0] in wanted}
    missing = sorted(wanted - {k[0] for k in runs})
    if missing:
        print("missing scenarios: " + ", ".join(missing) + " (run: run.ps1 grid -Scenario crossing -Seeds 20 "
              "-NoTicks -OutDir results/crossing)")
        return 1

    cells, pairs, winners = analyse(runs, args.alpha)
    effects = storm_effect(runs, args.alpha)
    out = ROOT / "analysis" / "crossing"
    S.write_csv(out / "cells.csv", cells)
    S.write_csv(out / "pairwise.csv", pairs)
    S.write_csv(out / "winners.csv", winners)
    S.write_csv(out / "storm_effect.csv", effects)
    markdown(runs, cells, winners, effects, args.alpha, ROOT / "analysis" / "CROSSING.md")
    if not args.no_figures:
        figures(runs, cells, ROOT / "analysis" / "figures")

    print(f"runs analysed: {len(runs)} in {len(wanted)} cells -> analysis/crossing/, analysis/CROSSING.md")
    for key in HEADLINE:
        print(f"  {S.METRIC[key][1]}:")
        for regime, scens in REGIMES.items():
            print(f"    {regime:<10s}" + "".join(f"  rho {r}: {winner_text(winner_of(winners, sc, key)):<34s}"
                                           for r, sc in zip(LOADS, scens)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
