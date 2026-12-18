# From the ESIB lectures to M2

Slide numbers are one-based positions in the PowerPoints from courses.zip. The 12 decks have 21, 11, 13, 33, 26, 27, 27, 33, 26, 28, 31 and 29 slides respectively (305 total). Source material stays outside the public repository. The common M1–M4 requirements and M2 section of mlops_projects_2026.pdf determine the implementation. Each row gives an oral defense point.

|Chapter and slides|Concept and implementation|Evidence and production significance|
|---|---|---|
|1 · 12–13, 17, 20|Version code with Git, the data stage with DVC and models with MLflow. See dvc.yaml, grid/data.py and grid/registry.py.|Compare dvc.lock and the MLflow SHA tags. A run must identify which bytes and code produced it.|
|2 · 6–9, 11|Dockerfile packages the Python process. compose.yaml provides service DNS, isolated ports and persistent volumes.|Run docker compose config and ps. Prometheus calls api by service name. Restarting the API keeps its registry.|
|3 · 2–3, 8–11|Online requests and offline evaluation share grid/core.py. Registry artifacts are separate from code.|The API parity test makes discrepancies visible. One ordered writer owns local state. Stateless replicas require external state first.|
|4 · 4–11, 23|Use model health signals and a promotion guardrail in grid/core.py. A bad candidate can stay out of service.|See triggered/events.json at tick 694. A canary would additionally limit exposure. Traffic here is paired historical replay, without randomized users.|
|5 · 6–9, 21–22|Compose and monitoring/provisioning declare desired services and dashboards.|Reapply Compose and inspect the dashboard UIDs. Configuration is repeatable. New experimental runs deliberately create new history.|
|6 · 12, 14, 17–18, 20, 22|Use /health, /ready, an API health check and registry pull in grid/api.py.|GET /ready verifies all states loaded. Kubernetes remains a migration option, described below.|
|7 · 5, 9–13|A data contract precedes fitting. Model tests check deterministic forecasts, joins, attempts and release decisions.|tests/test_grid.py mutates future values. A data bug should fail before a model ships.|
|7 · 15–18, 21–24|.github/workflows/ci.yml checks code. grid/registry.py promotes a trained artifact by alias on the separate continuous training path.|Compare @challenger and @champion after a failed gate. CI is configured. Publishing production images, automated CD and staged rollout are future work.|
|8 · 6–8|Infrastructure, HTTP, model and outcome layers are exposed in grid/api.py and the two Grafana dashboards.|Compare API availability with rolling accuracy. Correct HTTP responses can carry wrong predictions.|
|8 · 9–12|Distinguish distribution changes from degradation using results/case.csv.|Explain why falling accuracy is insufficient to identify a unique cause.|
|8 · 14–18|grid/core.py uses validation quantiles, smoothed PSI and a recent window. grid/api.py reports UP share.|Compare reference.json and daily.csv. A frozen reference lets us identify changes relative to a particular champion.|
|8 · 19, 21|grid/replay.py and /feedback join by UUID. Version stays in the prediction record even across promotion.|Check the JSONL pair in the integration test. The decision window follows the policy across versions. Filter logs by serving version for diagnosis.|
|8 · 22–26|Counters, gauges and histograms feed pull-based monitoring. monitoring/generate.py builds PromQL queries.|Inspect a rate and a latency quantile on the operations dashboard. Avoid unbounded ID labels.|
|8 · 27, 30–31|monitoring/rules.yml defines severity and persistence. docs/RUNBOOK.md separates bad data, degraded releases and genuine change.|Rejection at tick 694 illustrates why an alarm should launch investigation. Compare 129 versus 24 attempts.|
|9 · 7, 9, 20–21, 24|Audit the dominant lag feature through temporal mutation and a persistence benchmark. See grid/evidence.py and tests.|The high persistence score warns that skill may come from serial dependence. No causal explanation, SHAP or permutation study is claimed.|
|10 · 6, 24–27|docs/MODEL_CARD.md and DATASET.md document the proxy label, assumptions and intended oversight.|Read the risk section before applying this historical model to a trading decision. Group fairness metrics lack a population definition here.|
|11 · 8, 16, 30|The structured interface principle applies to Pydantic schemas and ordered replay.|Malformed requests fail validation. Deterministic state transitions suffice. Agent and retrieval techniques are out of scope.|
|12 · 19–21, 24–25|Evaluate complete trajectories, restrict the release action and keep CI permissions small.|See the replay integration test and read-only workflow token. Agent-specific controls are outside this supervised task.|

## Migration discussion only

For multi-host deployment, move the prediction ledger to a transactional database with a unique request key, persist offsets and model selection, partition events by policy, put immutable artifacts in object storage and use a shared registry server. Serve replicas behind a Service with readiness checks. A training Job consumes a sealed feedback snapshot. A CronJob can schedule genuine calendar weeks, but accelerated replay must continue using event ticks. Promote via a small canary and retain an alias rollback path. Compose avoids the operational burden for this single-laptop experiment.
