# Defense rehearsal

## Before the room opens

From the repository root, run the commands below in PowerShell. Allow time for the first image and dataset downloads. Keep Docker Desktop running in Linux container mode. Keep the computer awake.

```powershell
$env:GIT_SHA = git rev-parse HEAD
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/ready
Invoke-RestMethod http://127.0.0.1:8000/model-info
```

Confirm three policies at tick zero. Startup creates a fresh training archive for each and the MLflow UI starts after readiness. Open these tabs.

1. [FastAPI](http://127.0.0.1:8000/docs) and [state](http://127.0.0.1:8000/model-info). Point to the typed feature and feedback bodies. Avoid manual writes during automated traffic.
2. [MLflow](http://127.0.0.1:5000). Choose Models, elec2-live-triggered. Show the starting champion and reference artifact.
3. [Service health](http://127.0.0.1:3000/d/ops/elec2). Explain CPU and memory gauges, score histogram, counters and the healthy scrape line.
4. [Model dashboard](http://127.0.0.1:3000/d/live/elec2). Select the last five minutes and two-second refresh. Zoom out to see the first three rows together.
5. [Cost](http://127.0.0.1:3000/d/cost/elec2). Compare gain per fit after draining the label queue.
6. [Prometheus](http://127.0.0.1:9090). Query elec_rolling, elec_psi and elec_joined_total. The first two appear after the first complete week.

## During the demo

```powershell
docker compose run --rm --no-deps replay --limit 1100 --pace 0.03
docker compose exec api python -m grid.audit
```

Show the service dashboard first. Explain that 30 minutes of market time pass per tick, with 30 ms of extra wall time plus request processing. Switch to rolling accuracy and UP share. After 336 forecasts the PSI bins can be compared against a whole week. At 694 the first triggered fit fails. The event bars show refits, while the champion version stays level. Show the MLflow gate tag and note that the latest challenger may already have changed. The accuracy floor and the persistent Prometheus alert have different purposes.

For a longer rehearsal start over and demonstrate both promotions. Use a fifteen-minute chart range on slower machines.

```powershell
docker compose restart api
docker compose up -d --wait --no-deps api
docker compose run --rm --no-deps replay --limit 6000 --pace 0.008
docker compose exec api python -m grid.audit
docker compose exec api python -c "from pathlib import Path; f=max(Path('runtime/logs').glob('*/triggered.jsonl'),key=lambda p:p.stat().st_mtime); print(*f.read_text().splitlines()[1:3],sep=chr(10))"
```

Match the two UUIDs. Verify 6,000 joins per policy with zero pending labels. The first weekly release is at tick 3,024 and the first triggered release at 5,531. Version IDs increase across sessions. After the presentation run `docker compose down`.

## Recovery and fallback

A nonzero next_tick means a session already consumed traffic. Restart the API before retrying. If the client reports 409 do not skip records. Restart from zero and review the log. For blank panels check the time picker, wait for 336 joined labels, inspect [targets](http://127.0.0.1:9090/targets) and use [the runbook](RUNBOOK.md). If Docker or the network fails, open [the archived model dashboard](../results/figures/grafana-live.png), [service health](../results/figures/grafana-ops.png), [the actual interval](../results/case.csv) and [the PDF](../report/M2.pdf). Say explicitly that these are recorded. The capture covers 6,000 forecasts per policy. The report statistics cover 43,632 each.

