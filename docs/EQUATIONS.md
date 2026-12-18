# Quantities used in the experiment

Let t count production forecasts starting at zero. One tick is 30 simulated minutes. The initial archive contains 1,680 rows. A forecast at t receives feedback at t+d. Before prediction t there are max(0,t−d+1) production labels available. For example, at t=694 with d=1, outcomes 0 through 693 are available. The final included dataset row is 2,373. The most recent 336 available outcomes form validation. Older rows up to the training cap form the fit set.

## Prediction and monitoring

The classifier adds shallow trees in log-odds space, F(x)=F₀+0.1 Σ hⱼ(x), with 40 trees. Convert using p=1/(1+exp(−F)). Predict UP at p≥0.5. Confidence is max(p,1−p). Predicted UP share is the mean of the most recent 336 binary predictions, using a partial window at startup.

For the last W joined labels, rolling accuracy is Σ 1[ŷᵢ=yᵢ]/W. The production decision waits for a complete window. At 268 hits from 336 the result is 79.76%, below 80%. At 269 it is 80.06%. A trigger requires sufficient labels, an expired cooldown and a value strictly below threshold. Weekly fits are eligible at positive multiples of 336. Promotion requires candidate accuracy minus champion accuracy ≥0.02 on the same gate week.

For each input independently, cut the reference at its 20th, 40th, 60th and 80th percentiles and remove duplicate cuts. Use seven weekday categories. Outer bins extend indefinitely, and exact boundaries enter the upper bin. With B bins, count nᵢ and total N, use (nᵢ+0.5)/(N+0.5B) for both validation proportions eᵢ and current proportions aᵢ.

**PSI = Σ (aᵢ−eᵢ) ln(aᵢ/eᵢ)**

The natural log captures relative change. Its sign agrees with that of the difference, preventing cancellation. Smoothing avoids infinity at zero. For proportions (0.5,0.5) and (0.6,0.4), the two terms add to about 0.0405. Chapter 8 slide 14 suggests below 0.1 stable, 0.1–0.25 watch and above 0.25 investigate. These are heuristics sensitive to bins, rare events and sample size. PSI says little about interactions and nothing directly about labels.

P(X,Y)=P(Y|X)P(X). A covariate shift changes the input distribution P(X), a prior shift changes P(Y), and concept drift changes the conditional law P(Y|X). The changes can coexist. If the same inputs receive different labels, a fixed classifier can emit the identical predictions with a lower hit rate.

## Scoring and cost

Take UP as positive. TP and TN count correct UP and DOWN. FP and FN count false UP and missed UP. With total n, accuracy=(TP+TN)/n, precision=TP/(TP+FP), recall=TP/(TP+FN), specificity=TN/(TN+FP), balanced accuracy=(recall+specificity)/2 and F1=2TP/(2TP+FP+FN). ROC-AUC is the fraction of positive-negative pairs ranked correctly by score, counting ties as half. With TP=8, FP=2, TN=9 and FN=1, accuracy is 85%, precision 80% and recall 88.9%.

Cost = errors × cost per error + attempts × cost per fit. Benefit per refit = (static errors − policy errors)/attempts, undefined for static. Recovery is the first positive tick offset with rolling accuracy ≥ floor after a below-floor attempt. An unresolved crossing has no finite measured recovery. The bootstrap resamples matched weekly hit-rate differences with replacement and takes percentiles of their means. Resampling occurs only in retrospective uncertainty analysis.
