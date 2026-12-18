# Elec2 · Concept drift and late labels

**ESIB M2 | Fall 2026 | CPU only**

Can a model react to a changing electricity market when outcomes arrive late? We forecast the next Australian NSW settlement's published class relative to its 24-hour moving average. We measure the effect of retraining on the same 43,632 forecasts per policy.

|Policy|Accuracy|Errors|Refits|Promotions|
|---|---:|---:|---:|---:|
|Static|84.53%|6,750|0|0|
|Weekly|85.26%|6,431|129|7|
|Triggered|85.10%|6,500|24|5|

Weekly wins on observed accuracy. Triggered saves 105 fits at the cost of 69 more errors. Repeating the previous class scores 85.29%, so market persistence deserves attention. Read the [short report](report/M2.pdf), [full analysis](docs/EXPERIMENTS.md) and [defense guide](docs/DEFENSE_GUIDE.md).

![Real Grafana replay](results/figures/grafana-live.png)

## Run locally

Use Docker Desktop in Linux container mode with Compose v2, Git and internet for the first build. No login, GPU or paid service is required. Commands below use PowerShell from a fresh checkout.

```powershell
git clone https://github.com/Jerome397/MLOPS_PROJECT.git
cd MLOPS_PROJECT
$env:GIT_SHA = git rev-parse HEAD
docker compose up -d --build
docker compose ps
docker compose run --rm --no-deps replay --limit 1100 --pace 0.03
docker compose exec api python -m grid.audit
```

Prepare downloads and validates OpenML 151. API startup fits, registers and reloads three independent initial champions. Wait for healthy API status before replay. Grafana can take another minute on first boot. The demo includes a trigger and gate rejection. Use 6,000 rows for promotions. One tick always represents 30 simulated minutes. Pace adds seconds of sleep per tick.

|Service|Address|
|---|---|
|FastAPI|[Docs](http://127.0.0.1:8000/docs) · [Readiness](http://127.0.0.1:8000/ready) · [State](http://127.0.0.1:8000/model-info) · [Metrics](http://127.0.0.1:8000/metrics)|
|MLflow|[Runs and models](http://127.0.0.1:5000)|
|Prometheus|[Queries](http://127.0.0.1:9090) · [Alerts](http://127.0.0.1:9090/alerts)|
|Grafana|[Model](http://127.0.0.1:3000/d/live/elec2) · [Operations](http://127.0.0.1:3000/d/ops/elec2) · [Cost](http://127.0.0.1:3000/d/cost/elec2)|

### Reproduce the study

```powershell
docker compose run --rm --no-deps study --track
docker compose run --rm --no-deps study --extra
docker compose run --rm --no-deps --entrypoint python study -m grid.evidence
docker compose run --rm --no-deps --entrypoint python study -m grid.economics
```

Run after startup. These commands regenerate results in place. Primary study uses MLflow, sensitivity runs use isolated local models. All study settings are frozen in grid/core.py and grid/study.py. Version IDs, run IDs, wall times and platform-specific numeric rounding may vary. Archived results use ordinal version IDs. Use git diff to inspect changes. The economics command writes economics.csv and the cost curve. The evidence command prints paired weekly intervals and persistence and creates case.csv, daily.csv and the two analysis figures.

### Full request-by-request replay

```powershell
docker compose restart api
docker compose up -d --wait --no-deps api
docker compose run --rm --no-deps replay --limit 0 --pace 0
docker compose exec api python -m grid.audit
docker compose down
```

The full loop sends 261,792 POSTs. It can take many minutes. Reset the API before every new traffic session. Stopping with down keeps named volumes. For custom HTTP settings copy .env.example to .env, edit its values, and recreate the API with docker compose up -d --force-recreate --no-deps api. The audit expects default one-period labels and primary policy settings. Do not expose this trusted local registry publicly.

### Native Python and tests

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-runtime.txt pytest==8.4.2 ruff==0.14.5
python -m grid.data
python -m pytest -q
ruff check grid monitoring tests
python -m grid.study --out runtime/local
```

A short writable TEMP path helps on Windows. DVC is optional. With DVC installed, run dvc repro to verify or reproduce the preparation stage. Use python monitoring/generate.py to rebuild dashboard JSON. For automated screenshots install Playwright for Node and Edge, then run node monitoring/capture.cjs after a replay. Set BROWSER_CHANNEL to chrome if needed.

## Project map

- [Architecture and API examples](docs/ARCHITECTURE.md) · [Design decisions](docs/TECHNICAL_DECISIONS.md) · [Incident response](docs/RUNBOOK.md)
- [Dataset](docs/DATASET.md) · [Equations](docs/EQUATIONS.md) · [Model card](docs/MODEL_CARD.md)
- [Course alignment](docs/COURSE_ALIGNMENT.md) · [Development log](docs/DEVELOPMENT_LOG.md) · [Team summary](docs/PROJECT_SUMMARY.md)
- [Live demo](docs/DEMO_GUIDE.md) · [Three-speaker script](docs/PRESENTATION.md) · [Editable report](report/M2.html)
- [Primary and sensitivity results](results/) · [Tests](tests/) · [Continuous integration](.github/workflows/ci.yml)



### Match an independent registry run to the saved traces

[registry.csv](results/registry.csv) records the original 156 MLflow model versions. To compare a fresh tracked run without overwriting the saved study, set GIT_SHA as above and run the following after Compose startup.

```powershell
docker compose run --rm --no-deps study --track --out runtime/replica
docker compose run --rm --no-deps --entrypoint python study -m grid.manifest runtime/replica $env:GIT_SHA --out runtime/replica-index.csv
```

The check remaps local version numbers by promotion tick, compares forecast scores and outcome histories, and fails on inconsistent gate decisions.
