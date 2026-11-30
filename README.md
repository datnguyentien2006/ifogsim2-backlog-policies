# Backfill scheduling simulation — edge → receiving center (Topic 2)

A complete, reproducible comparison of **four data-backfill scheduling policies** on a
fog/edge topology built with **iFogSim2**: several edge servers with realistic link outages
feed one receiving center; when a link is down, generated data waits as *backfill* and must
be scheduled back without starving *fresh* data.

## The four policies (identical inputs, fair fight)

| key | policy | in one sentence |
|-----|--------|-----------------|
| `fifo` | FIFO | strict generation order — fresh data queues behind the accumulated backlog |
| `rr` | Round-robin | budget split in turn over connected edges with data |
| `ratelimit` | Rate-limit | backfill goes at a **fixed rate R** no matter the backlog; remainder → fresh data |
| `newfirst` | New-data-first | fresh data first; backlog gets only a small fixed quota q |

All four receive **the same everything** per run: queues, arrival streams (per-sensor seeded
Poisson), outage timelines (separate stream), token budget, seed. The scheduler only
executes a policy's decisions — it never overrides them.

The outage model gives **each edge its own link-loss parameters** (project requirement):
drop probability and outage duration ramp linearly around the fleet means
(`dropRatePerEdge`, `downMean`) — edge 0 is the least reliable link, edge N−1 the most
reliable (`outageRateSpread = 0.5`, `outageDownSpread = 0.3`; set both to 0 for the legacy
uniform model). `storm` (COHORT) outages are fleet-wide events and ignore the spread; the default
storm regime is **storms-only** (`cohortStormsOnly = true`): a reconnected edge stays up until a
later storm picks it, so the regime is exactly "many edges reconnect together". Setting
`cohortStormsOnly = false` mixes the storm with scattered drops — a reconnected member waits
`cohortScatterDelay` seconds (default 90 s) and then resumes its own per-edge SCATTERED clock; the
web mirror exposes both sub-modes (see docs/MODEL.md §5).
Both spells follow a configurable distribution (`upSpellDist`, `downSpellDist`: exponential,
lognormal, uniform or deterministic; defaults exponential / lognormal, see docs/MODEL.md §5).

## Repository layout

```
iFogSim2-vendor/     pristine upstream Cloudslab/iFogSim2 (unchanged)
sim/                 our framework (Java, plain javac build — no Maven)
    build.ps1 / run.ps1    build + run/grid driver (Windows PowerShell)
    src/backfill/          model, devices, controllers, policies, metrics, runners
    build/                 compiled vendor + our classes (git-ignorable)
web/                 visual demo + in-browser batch compare (pure JS, no dependencies)
    index.html / style.css / engine.js / app.js
    test/engine_test.js    headless parity + conservation test (node web/test/engine_test.js)
    WEB.md lives in docs/ — full guide: knobs, canvas, charts, batch mode, parity contract
analysis/            Python scripts that aggregate results into tables/figures; stats.py = statistical analysis
results/runs/        CSVs: <scenario>/run_<scenario>_s<seed>_<policy>{_run,_tick}.csv (seeds 0-4)
results/replications/  extra replications for the statistics (seeds 5-19, run CSVs only)
docs/                MODEL.md (the model spec), ADD_POLICY.md, SELFTEST.md, REPORT.md,
                     STATISTICS.md + REPORT_VI.md (statistical method and report, Vietnamese)
tools/jdk-21...      local JDK 21 (upstream iFogSim2 needs SequencedCollection API)
```

## Quick start

Harness prerequisites: **JDK 21** on your machine (the upstream
iFogSim2 needs the `SequencedCollection` API). The `tools/` directory holds a local copy of
Eclipse Temurin 21 (excluded from git via `.gitignore` as it is ~500 MB — install your own
or reuse this one).

Windows (PowerShell):

```powershell
# one run (compiles the vendor once if needed, then the framework)
.\sim\run.ps1 run -Policy fifo -Scenario base -Seed 0        # -> results\runs\base\*.csv

# full experiment grid (10 scenarios x 4 policies x seeds), ~6-11 s per run
.\sim\run.ps1 grid -Seeds 5

# framework self-test (equal inputs, conservation, capacity bound)
.\sim\run.ps1 test
```

Linux/macOS (bash mirrors of the same commands):

```bash
./sim/run.sh run  -P fifo -S base -s 0     # one run
./sim/run.sh grid -s 5                     # full grid
./sim/run.sh test                          # self-test
```

Web demo and tests:

```text
# web visual demo: just open web\index.html in a browser
# web headless test:  node web\test\engine_test.js
```

Scenario slices of the experiment grid (all one-factor-at-a-time from `base`):

* `base` (N=6, ρ=0.7, EVEN, SCATTERED), `N4/N10/N16`, `ρ ∈ {0.4, 0.9, 1.1}`,
  `imbalance_zipf`, `imbalance_dominant`, `storm` (= COHORT outage regime).
* `results/runs/<scenario>/...` — summaries in `*_run.csv`, 0.1 s time series in `*_tick.csv`.
* Storm × load crossing, outside the grid: `storm_rho0.4`, `storm_rho0.9`, `storm_rho1.1`
  (`ScenarioGrid.crossing()`, the `storm` regime at the other loads of the ρ sweep), 20 seeds each in
  `results/crossing/` (run CSVs; seed 0 also keeps its tick CSV). Tables: `analysis/CROSSING.md`.

Report with measured conclusions: `docs/REPORT.md`.

Statistical report (Vietnamese): `docs/REPORT_VI.md` re-analyses the grid with **20 replications
per cell** (seeds 0-19): confidence intervals, paired comparisons under common random numbers,
Friedman and Holm-adjusted pairwise tests. Method: `docs/STATISTICS.md`; generated tables:
`analysis/STATS.md`; figures: `analysis/figures/stats_*.png`.

```powershell
pip install -r analysis/requirements.txt
python analysis/stats.py                    # tables, CSVs and figures from results/runs + results/replications
python analysis/crossing.py                 # storm x load crossing -> analysis/CROSSING.md, analysis/crossing/*
.\sim\run.ps1 grid -FirstSeed 5 -Seeds 15 -Jobs 2 -NoTicks -OutDir results/replications   # regenerate the replications
.\sim\run.ps1 grid -Scenario crossing -Seeds 1 -OutDir results/crossing                       # crossing, seed 0 (with ticks)
.\sim\run.ps1 grid -Scenario crossing -FirstSeed 1 -Seeds 19 -Jobs 2 -NoTicks -OutDir results/crossing
.\sim\demo.ps1                              # demo: print the verdicts from the committed results
.\sim\demo.ps1 -Mode quick -Scenario storm  # demo: run 4 policies x 10 seeds live, then analyse
```

See `docs/MODEL.md` for the exact model semantics, `docs/WEB.md` for the visual demo
and `docs/ADD_POLICY.md` to add a policy. An external bug-report review (15 findings) was
independently verified and actioned — see `docs/BUG-REPORT-RESPONSE.md`.
