# Accuracy, latency and cost

## Protocol

The main question is whether reacting to delayed errors preserves most of the weekly gain at lower training cost. After five historical weeks, forecast once, store the score, join the label when due, and count each observation once. At tick t the simulator delivers t−d before making forecast t. It drains the last d labels without requesting more predictions. Every run begins with the same already closed historical archive. Delay interventions apply only to production. They isolate feedback lag, assuming lagged market measurements still arrive on schedule.

Scikit-learn gradient boosting uses 40 depth-two trees, learning rate 0.1, seed 42 and a 0.5 UP cutoff. Shallow trees control CPU cost and excessive partitioning of a small training set. Initial validation accuracy was 287/336 (85.42%). Set the operational floor at 80%, about five points below that benchmark. This is an operating tolerance, not a fitted optimum. Four recent fit weeks balance recency and repeated weekly cycles. Reserve the last available 336 labels for a chronological gate. Static never fits again. Scheduled fits at positive multiples of 336 ticks. Triggered fits below the floor after 336 joined outcomes and a full rolling window, then waits at least 336 ticks, including after rejection. All candidates need at least two percentage points of validation gain (seven additional hits). This pragmatic margin filters tiny changes. It does not establish significance. The incumbent has never trained on these newer gate labels under the primary schedule. Repeated evaluation and selection on difficult windows can bias gains upward.

The accelerated study evaluates cached blocks of scores for an unchanged model, discards the remaining scores on promotion and consumes outcomes singly. That optimization cannot influence training. The HTTP simulator makes individual calls. A parity test compares both paths. In results, trace.csv.gz contains tick, score, version, pre-forecast rolling accuracy, truth and correctness. Events contain training boundaries, gate scores and before/after weeks. Only the retrospective analysis reads future outcomes. Weeks.csv summarizes complete blocks against the reference active at their end. For mixed-version weeks use daily.csv, which excludes mixed windows. Registry IDs may change on rerun.

## Primary results

|Policy|Accuracy|Balanced|Precision UP|Recall UP|F1 UP|AUC|Errors|Fits / promoted|Below floor, ticks|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Static|84.53%|83.65%|84.65%|77.73%|81.04%|.9005|6,750|0 / 0|4,569|
|Weekly|85.26%|84.73%|83.67%|81.20%|82.42%|.9033|6,431|129 / 7|2,824|
|Triggered|85.10%|84.59%|83.40%|81.13%|82.25%|.9051|6,500|24 / 5|3,135|

Matrices in TN, FP, FN, TP order are (22455,2616,4134,14427), (22130,2941,3490,15071), (22074,2997,3503,15058). Weekly prevents 319 errors over static, or 2.47 per attempt. Triggered prevents 250, or 10.42 per attempt. Initial untracked CPU runs spent 7.64 and 1.41 seconds inside fit respectively, excluding scoring, serialization, registry and networking. Timings vary. The 122 and 19 rejected candidates measure work that did not lead to release. They cannot be classified as false alarms without a counterfactual. The initial fit is excluded from costs.

A useful additional check is persistence. With delay one, repeat the previous published label, including the last historical label for tick zero. This scored **85.29%**, eleven fewer errors than weekly. The required three-policy comparison favors weekly on accuracy. It does not establish a business case for boosting. Persistence would also depend on timely labels.

![Four-week smoothing for readability](../results/figures/policies.png)

A paired bootstrap resampled 129 complete weekly differences 5,000 times with seed 42. The central 95% range in percentage points was [−0.04, 0.36] for weekly minus triggered, [0.51, 0.98] for weekly minus static and [0.33, 0.83] for triggered minus static. The last 288 rows are included in overall performance and excluded from this equal-block analysis. Serial dependence between weeks and policy adaptation weaken the independence assumption. Treat intervals as descriptive.

## Three questions

1. **Can accuracy fall under low PSI?** In the triggered trace the same champion scored 296/336 then 271/336 over adjacent weeks ending just before ticks 14,592 and 14,928. The maximum PSI across every feature at the eight daily snapshots was 0.08632. We selected the largest fall among 171 qualifying endpoint pairs up to a week apart with all intervening daily maxima below 0.1. This retrospective example is consistent with changing conditional outcomes. Marginal bins miss within-bin and joint changes. Sampling noise, changing class prevalence or a data issue could also explain it. The dip remains slightly above the trigger floor.
2. **What does delay cost?** The first below-floor outcome window ends at forecast 693. The first eligible decision is 693 + delay. At delay one the first candidate scores 78.57% against 79.76%, so the model stays. Accuracy first returns to the floor 16 ticks later without promotion. Median first return across triggered attempts was 26.5 ticks. The first promotion occurs at tick 5,531, followed by a return after 173 ticks. Recovery means the first crossing, possibly transient. Regression to the mean makes before/after changes noncausal.
3. **Which wins?** Weekly gets 69 additional correct calls for 105 extra fits versus triggered. With a common unit cost per mistake, weekly is cheaper only if a fit costs less than 69/105 mistakes. Triggered uses 81.4% fewer attempts and is the preferred budget compromise among the three.

![Same champion and reference](../results/figures/case.png)

## One change at a time

|Delay|Window|First fit tick|Attempts|Promotions|Accuracy|
|---:|---:|---:|---:|---:|---:|
|1|336|694|24|5|85.103%|
|4|336|697|24|5|85.105%|
|48|336|741|24|5|85.096%|
|336|336|1029|24|5|85.064%|
|1|96|351|76|7|85.068%|
|1|672|929|13|4|84.830%|

The small window reacted earlier but rejected 69 fits. The large one waited longer and lost accuracy. Keeping the 336-label minimum fixed avoids giving the small window a different warm-up rule. First crossing is observable, true physical drift onset is unknown. The delay experiment identifies exact first-response lag and modest aggregate effects, without assuming accuracy falls monotonically.

## When is retraining worthwhile?

![Training cost and expected loss](../results/figures/cost.png)

The horizontal scale in the right panel is a hypothetical cost ratio. An attempt costing one error means adding one unit to the number of mistakes for every fit. Among the three assigned policies, weekly minimizes this loss up to 69/105 ≈ 0.657. Triggered is cheapest from there to 250/24 ≈ 10.417. Beyond that, even static costs less. The weekly line leaves the displayed range as its cost rises. These break-even values assume equal error costs, constant training costs and no deployment costs. Persistence would dominate this calculation if it were eligible and labels always arrived one period later.

The following analysis compares the forecast week before and after each **promotion**. Across seven weekly releases, median accuracy was 81.55% before and 85.71% after. Two following weeks were worse. Across five triggered releases, median accuracy went from 79.76% to 81.85%. None of those following weeks were worse. A trigger deliberately selects low-performing intervals. Comparing with their later performance cannot isolate the effect of retraining. In the one-week delay variant two triggered releases were followed by a lower score.

The first triggered releases occur at ticks 5,531, 5,534, 5,578 and 5,866 for delays of 1, 4, 48 and 336. Median return times after attempts are 26.5, 25.5, 26.5 and 36.5 ticks. For the 96- and 672-outcome windows they are 15 and 35 ticks. Recovery measurements may include other interventions. No primary below-floor attempt was right-censored. See [economics.csv](../results/economics.csv), generated by grid/economics.py.

The cost dashboard calculates additional correct calls per attempt from sampled cumulative accuracy. During traffic one policy can be one observation ahead. Compare final values after all queues empty. The offline table has exact event counts.

## Full HTTP replay evidence

The complete compatibility-stack HTTP replay generated 130,896 predictions and as many feedback calls. Each individual score, outcome, request join and gate tick passed the audit against the archived study. All three queues emptied. The monitoring interval was 22:27:23–22:41:48 local wall time on 18 December 2026. The API had already hosted a rehearsal, so its live version numbers differ from the study ordinals.

|Policy|Joined|Correct|Refits|Final live version|
|---|---:|---:|---:|---:|
|Static|43,632|36,882|0|2|
|Weekly|43,632|37,201|129|143|
|Triggered|43,632|37,132|24|32|

![Full replay cost and recovery](../results/figures/full-cost.png)

[Full model dashboard](../results/figures/full-live.png) · [Service and resource dashboard](../results/figures/full-ops.png)

The original full run recorded 71 failed scrape attempts among 841 samples of the Prometheus up metric. Visible gaps are missing monitoring samples. The event ledger remained complete. Synchronous fits and other simultaneous laptop workloads can delay scrapes. The audit checks ordered requests independently of sampling. Use event traces when locating a specific forecast or measuring first response.
