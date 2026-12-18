# Design decisions

|Choice|Reason|Trade-off|
|---|---|---|
|Forecast the next published class using lagged inputs|Contemporaneous price participates in the label and would give an unrealistic advantage.|The research question concerns a moving-average class. Consecutive price direction needs a different target.|
|Use original order and simulated slots|The source date field reverses. Day and period advance normally.|No exact calendar incident attribution.|
|Shallow gradient boosting|Fast repeated CPU fits fit the assigned model family. Fixed settings limit selection bias.|Persistence remains highly competitive.|
|Rolling window and weekly cooldown|Contains a complete weekday cycle and bounds repeated work.|Short incidents may be missed. A rejected fit still costs a week of cooldown.|
|Recent training with a later holdout|Respects concept changes and makes the release comparison chronological.|A week of fresh labels is held out of learning. Seasonality may require longer history.|
|Separate refit and promotion|Both alternatives use the same gate and bear rejected fit costs.|Conservative releases can retain stale models. Future work could use paired uncertainty and shadow evaluation.|
|One ordered worker with in-process state|Strictly orders joins and model swaps. Shared code prevents experiment/serving divergence.|Horizontal replicas would split the ledger and synchronous training increases tail latency.|
|SQLite plus local artifacts|No paid registry or remote dependency. The UI and worker use a shared Docker path.|Use a database server and shared immutable storage for concurrent writers.|
|Event-time traces plus wall-clock monitoring|The backtest preserves every decision and Prometheus shows actual operational behavior.|A scrape can miss short changes. Use logs and traces for exact counts.|
|Separate policy metrics and bounded labels|Three policies and five features keep time-series counts manageable.|Individual requests require log lookup.|
|Local DVC stage|Checksum and lockfile make changes visible without publishing raw data.|A cold clone needs OpenML access or a verified cached file.|
