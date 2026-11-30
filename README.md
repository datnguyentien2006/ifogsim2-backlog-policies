# Backfill scheduling simulation — edge → receiving center (Topic 2, HK261)

A complete, reproducible comparison of **four data-backfill scheduling policies** on a
fog/edge topology built with **iFogSim2**: several edge servers with realistic link outages
feed one receiving center; when a link is down, generated data waits as *backfill* and must
be scheduled back without starving *fresh* data.

> **Full technical specification & report:** see [`docs/TECHNICAL_SPEC.md`](docs/TECHNICAL_SPEC.md)
> (covers the simulation model, policy extension guide, `SelfTest`, web demonstrator,
> statistical methodology, full 20-replication + `storm × ρ` results, and demo walkthrough).

## The four policies (identical inputs, fair fight)

| key | policy | in one sentence |
|---|---|---|
| `fifo` | FIFO | strict generation order — fresh data queues behind the accumulated backlog |
| `rr` | Round-robin | budget split in turn over connected edges with data; unused quota is redistributed |
| `ratelimit` | Rate-limit | backfill goes at a **fixed rate `R = 0.5·C`** regardless of backlog size; remainder → fresh data |
| `newfirst` | New-data-first | fresh data first; backlog gets only a small fixed quota `q = 0.05·C` |

All four receive **the same everything** per run: queues, arrival streams (per-sensor seeded
Poisson), outage timelines (separate stream), token budget (`120` tokens/tick at `C = 1200 u/s`,
`ΔT = 0.1 s`), and seed. The scheduler executes a policy's decisions verbatim.

## Repository layout

```text
iFogSim2-vendor/        pristine upstream Cloudslab/iFogSim2 (unchanged)
sim/                    Java simulation framework (plain javac build — no Maven)
  build.ps1 / build.sh  compile vendor (cached) + framework into sim/build/
  run.ps1 / run.sh      run single scenario, experiment grid, or SelfTest
  demo.ps1 / demo.sh    print verdicts from committed runs, run quick live demo, or open web/
  src/backfill/         model, devices, controllers, policies, metrics, runners
web/                    visual demo + in-browser batch compare (pure JS, no dependencies)
  index.html / style.css / engine.js / app.js
  test/engine_test.js / test/variants_test.js
analysis/               Python scripts and script-generated output tables/figures
  stats.py              20-replication statistical analysis -> analysis/stats/*, STATS.md, figures/
  crossing.py           storm × load crossing -> analysis/crossing/*, CROSSING.md, figures/
  analyze.py            5-seed summary tables -> analysis/tables.md, figures/
results/
  runs/                 200 runs (10 scenarios × 4 policies × seeds 0–4, run + tick CSVs)
  replications/         600 extra runs (seeds 5–19, run CSVs only)
  crossing/             240 storm × load runs (storm_rho0.4/0.9/1.1 × 4 policies × 20 seeds)
  summary_runs.csv      consolidated 800-run summary CSV
docs/
  TECHNICAL_SPEC.md     unified Vietnamese technical specification, methodology, results & demo guide
```

## Quick start

**Prerequisites:** **JDK 21+** (upstream `iFogSim2` uses `SequencedCollection` / `List.getLast()`;
scripts detect `tools/jdk-21.0.12.1+1` if present, otherwise `JAVA_HOME` or `PATH`).
Python 3 + [`analysis/requirements.txt`](analysis/requirements.txt) is needed for statistical
scripts, and Node.js is optional for headless web parity tests.

Windows (PowerShell):

```powershell
# compile and run a single scenario
.\sim\run.ps1 run -Policy fifo -Scenario base -Seed 0

# framework self-test (equal inputs, conservation, capacity bound, determinism)
.\sim\run.ps1 test

# full 5-seed experiment grid (10 scenarios × 4 policies × 5 seeds = 200 runs)
.\sim\run.ps1 grid -Seeds 5

# statistical analysis & demo
pip install -r analysis/requirements.txt
python analysis/stats.py --no-figures
python analysis/crossing.py
python analysis/analyze.py
.\sim\demo.ps1
```

Linux / macOS (bash mirrors):

```bash
./sim/run.sh run -P fifo -S base -s 0
./sim/run.sh test
./sim/run.sh grid -s 5
./sim/demo.sh
```

Web visual demo and headless parity tests:

```powershell
# visual demo: open web\index.html directly in any browser (or .\sim\demo.ps1 -Mode web)
# headless tests (copy outside any parent directory whose package.json sets "type": "module"):
$t = Join-Path $env:TEMP "web_test_copy"; Copy-Item -Recurse web $t
node "$t\test\engine_test.js"; node "$t\test\variants_test.js"
Remove-Item -Recurse -Force $t
```

## Generated tables & further reading

* [`docs/TECHNICAL_SPEC.md`](docs/TECHNICAL_SPEC.md) — complete specification, policy extension
  guide, experimental results (800 grid runs + 240 crossing runs), and presentation demo script.
* [`analysis/STATS.md`](analysis/STATS.md) — full 20-replication tables, CIs, pairwise tests,
  sweeps, and replication adequacy.
* [`analysis/CROSSING.md`](analysis/CROSSING.md) — full `storm × ρ` crossing tables.
* [`analysis/tables.md`](analysis/tables.md) — 5-seed mean summary tables from `results/runs/`.
