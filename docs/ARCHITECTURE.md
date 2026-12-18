# Architecture and state ownership

```mermaid
flowchart LR
  O[OpenML ARFF] --> D[Checksum and DVC stage]
  D --> F[Feature stream]
  F --> R[Replay client]
  F --> B[Offline study]
  R -->|POST predict| A[FastAPI single writer]
  A -->|ID and score| R
  R -->|POST feedback after d ticks| A
  A --> L[JSONL by session and policy]
  A --> E[Policy engine]
  B --> E
  E --> T[Fit and validation gate]
  T --> M[(MLflow SQLite and artifacts)]
  M -->|resolve champion| E
  M --> U[MLflow UI]
  A -->|metrics scrape| P[Prometheus]
  P --> G[Grafana]
```

The prepare container validates and builds a host-mounted data cache. A single Uvicorn worker creates three separate engines from the same closed history. Every new API session trains and registers fresh initial models. This deliberate reset prevents a prior final champion from leaking into another simulation. The MLflow UI reads the same state volume at the same absolute path. Production, study and policy names are distinct. Run a single study per registry namespace at once.

At each tick the client delivers due outcomes and then sends the same five features to each policy. The API validates fields, checks tick order, optionally evaluates a refit, scores, assigns a UUID and logs wall time in UTC alongside simulated tick and version. A pending map holds original features, class and version. Duplicate or mismatched joins return 409. Only accepted joins enter the training deque. After the last prediction the simulator drains pending labels. Advancing beyond the forecast clock seals the stream against resuming on earlier forecasts.

An eligible fit snapshots the last available training and validation rows. The newest week remains outside fitting. Both models score the identical validation set. Every tracked candidate gets a run, artifact, reference, version and challenger alias. If the gate passes, the loader verifies the candidate, moves champion, resolves its immutable version, reloads it and swaps model and reference together. A failed post-promotion load attempts to restore the old alias. This is a single-writer demonstration. Registry changes and memory updates are not a distributed transaction.

One asynchronous lock serializes policy writes. Eligible fits run on a worker thread while the event loop handles metrics and probes. Forecasts and joins wait for a completed fit. The p95 histogram measures model scoring only. Profile full request latency separately before production scaling. Prediction and feedback state is in process memory. JSONL is audit evidence, without automatic crash recovery. Restart from tick zero after interruption. No authentication is built in. Keep service ports on loopback and never import untrusted pickle artifacts.

## API examples

Use a fresh session separate from the automated demo. These examples illustrate the contract and consume tick zero for the static policy.

```powershell
$base = 'http://localhost:8000'
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/ready"
Invoke-RestMethod "$base/model-info"
Invoke-RestMethod "$base/metrics"
$body = @{policy='static'; tick=0; features=@{day=2; period=0.0; price_gap=0.01; price_change=-0.001; demand_change=0.01}}
$p = Invoke-RestMethod "$base/predict" -Method Post -ContentType application/json -Body ($body | ConvertTo-Json)
$fb = @{policy='static';tick=1;request_id=$p.request_id;truth='UP'}
Invoke-RestMethod "$base/feedback" -Method Post -ContentType application/json -Body ($fb | ConvertTo-Json)
```

/health returns process liveness, /ready requires three initialized engines, /model-info reports policy configuration and counters, and /metrics exposes Prometheus text. POST /predict returns prediction, UP probability, request ID, version and tick. POST /feedback returns joined count and partial or full rolling accuracy. The metric and trigger wait for a full window. See /docs for the complete OpenAPI schema.
