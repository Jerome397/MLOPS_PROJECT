# Oral defense • explain the system without the code

Imagine a dealer at the end of a half-hour. She knows the recent price history and the upcoming calendar slot. The system predicts where the next NSW settlement will stand relative to the moving average. A later message confirms the outcome. Serving can appear healthy while those predictions become less useful. We therefore monitor both input changes and confirmed mistakes.

Walk left to right through [the diagram](ARCHITECTURE.md). OpenML supplies an ordered stream, DVC records the input and preparation stage, scikit-learn fits a small tree ensemble, MLflow versions the model and FastAPI serves it. Docker Compose gives each component a reproducible address. Prometheus periodically reads counters and gauges. Grafana makes the time relationships visible. GitHub Actions checks the code while the separate retraining loop checks candidate models.

The main numbers to remember are **43,632 forecasts, 129 versus 24 attempts, 7 versus 5 promotions, and 69 additional errors avoided by weekly**. See [the experimental record](EXPERIMENTS.md) for uncertainty and [equations](EQUATIONS.md) for worked calculations.

## Data and causal order

1. **Is UP a price increase since the last observation?** UP refers to a 24-hour moving average. A price can fall and remain above that average.
2. **What exactly is predicted?** The next published class, using the next calendar slot and measurements through the preceding close.
3. **Why exclude current NSW price?** It participates in the outcome and would be unavailable at forecast time.
4. **Why use price_gap?** It describes how far the last observed price sits from its trailing mean. It captures persistence with no access to the new settlement.
5. **Why skip the first 48 rows?** We need 48 prior half-hours to construct a complete day of history.
6. **Why avoid sorting by date?** Normalized day values reverse five times. Original order matches period and weekday progression.
7. **How do we know each week has 336 observations?** We verified all 944 cycles of 48 slots and weekday progression. Seven times 48 gives 336.
8. **Can we reconstruct every date?** The documented date span and record count differ by one day. We report ticks and avoid calendar attribution.
9. **Why avoid a random split?** A random split lets later regimes inform the past and breaks delayed availability.
10. **Could leakage remain?** Vendor normalization and missing-value replacement predate our pipeline. The underlying fitting scope is unknown.
11. **What happens if demand is published late?** Our assumption fails. Lag the demand feature by its true release latency and repeat the entire study.
12. **What evidence tests causality?** Mutating prices and demand starting at t leaves every feature through t unchanged. The training cutoff test checks the last available label.

## Models and evidence

13. **What is boosting?** Successive shallow trees correct the loss gradient of the existing ensemble. Their contributions add to log odds.
14. **Why 40 shallow trees?** They keep repeated fits inexpensive and limit complexity on four weeks. No claim of optimal tuning is made.
15. **Why is simple accuracy reasonable?** Mistakes are counted equally in the assignment. Balanced accuracy and UP recall expose class-specific trade-offs.
16. **What is the weak point of accuracy?** Always predicting DOWN already gets about 57.46%. Asymmetric costs could reverse rankings.
17. **Why compare persistence?** Repeating the previous label reaches 85.29% when feedback arrives one tick later. Serial dependence explains much apparent skill.
18. **What makes the comparison fair?** The archive, features, seed, gate, delay, traffic and evaluation are identical. Only fit eligibility changes.
19. **Why can study.py score a block?** Each row’s features use only earlier measurements. Cached predictions cannot trigger decisions until consumed. Promotion invalidates unused scores.
20. **How many labels are available at tick 694?** With d=1, 694 production labels plus the historical archive. The latest labeled row is 2,373.
21. **Why hold out the newest week?** It tests both models on recent data excluded from the candidate fit. This costs freshness.
22. **Why two percentage points?** Seven additional correct labels out of 336 are needed. This is an operational margin, without a formal significance guarantee.
23. **Can the gate overfit?** Yes. Repeated decisions on adjacent windows and conditional selection after poor performance create bias. Future prequential results are the independent practical check.
24. **Why might performance recover without retraining?** Old errors exit the rolling window. The first candidate was rejected yet the rolling metric recovered after 16 ticks.
25. **What does recovery mean?** The first later reading at or above 80%. A stricter study would require sustained recovery.
26. **Is the winner significant?** The paired weekly bootstrap range includes zero for weekly versus triggered. Claims are limited to this replay.
27. **Why resample weeks rather than rows?** Adjacent observations are dependent. Whole weeks retain some of that structure. Dependencies across weeks remain.
28. **What would you deploy?** Among required policies, triggered under a fit budget. For actual deployment first validate against persistence, define loss and obtain newer data.

## Drift and monitoring

29. **What is covariate drift?** P(X) changes, for example more extreme demand movements.
30. **What is prior shift?** P(Y) changes, such as a higher UP share. Measure true class mix after joining.
31. **What is concept drift?** P(Y|X) changes. A familiar price gap could now imply different odds of UP.
32. **Can high drift coexist with good performance?** Yes. The static model scored 87.5% in production week 41 despite maximum PSI above 0.25.
33. **Can low drift coexist with worse performance?** The triggered champion fell from 296 to 271 correct calls in adjacent weeks despite low marginal PSI.
34. **Did we prove concept drift?** No. Changed correlations, coarse bins, finite samples and selection of a large decline are plausible alternatives.
35. **Why compute PSI per feature?** It localizes shifts. Averaging could hide a single important change.
36. **What does the log do?** In Σ(a−e)ln(a/e), it measures relative change and makes the product nonnegative. Adding 0.5 to each count avoids log zero.
37. **Why freeze the reference?** A continuously moving reference can normalize a gradual failure. New champions carry their own validation bins.
38. **What is the delay penalty?** The error at 693 enters the decision window at 693+d. One week of delay pushes the first decision from 694 to 1,029.
39. **Why avoid a tiny window?** The 96-label version attempted 76 fits. Short windows respond to noise. The 672-label version attempted 13 and first acted at 929.
40. **Which metrics need labels?** Accuracy, recall and recovery. PSI, scores and predicted UP share are available immediately.
41. **Why avoid request IDs in Prometheus?** Unique values create a series per request. Logs provide exact identity while metrics stay bounded.
42. **What are the four layers?** Process resource use, service behavior, model signals and actual outcomes. Chapter 8 slide 6 separates them.
43. **What is p95?** The histogram estimates the time under which 95% of scores complete. It excludes network and refit time.
44. **Why is a Grafana line different from the trace?** Prometheus samples wall clock at one second. Several simulated settlements can occur between samples.

## Release engineering

45. **How do duplicate labels behave?** A successful join consumes its pending ID. Unknown and repeated IDs return 409 without counting twice.
46. **What prevents feedback contamination?** Each policy has its own pending map, training deque, registry, logs and metric labels.
47. **How do aliases work?** Challenger points to the latest candidate. A passed gate moves champion and reloads the registered version with its reference.
48. **What happens on process failure?** Registry artifacts and logs survive. Restart creates a new session and requires replay from zero.
49. **Why one worker?** Multiple workers would fragment in-memory state. Externalize joins and offsets before adding replicas.
50. **Why keep CI and continuous training separate?** A data change can require a new model without a new application build. A code fix can ship without changing training data.
51. **What makes a rejection useful?** It avoids releasing an inferior candidate. Count the work because CPU and review costs were still incurred.
52. **What would change for a real market?** Validate publication times, monitor missing feedback and calibration, test costs on a recent holdout, implement authenticated release and rollback, and require human oversight.
