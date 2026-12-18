# Model card • NSW class forecast

**Owner and audience.** ESIB M2 student project. Intended for a supervised demonstration of delayed feedback, drift monitoring and release economics. No real market orders or autonomous decisions.

**Inputs and outputs.** Five inputs represent known settlement calendar fields and changes in previously measured NSW prices and demand. The classifier emits the score for the next published UP class, plus a class at cutoff 0.5. Scores have no separate calibration guarantee. See [datasheet](DATASET.md) for assumptions.

**Evaluation.** Fit rows 48–1343, validate on 1344–1679 and test in chronological order on the remaining 43,632 settlements. Static accuracy is 84.53%, weekly 85.26% and triggered 85.10%. Weekly improves UP recall from 77.73% to 81.20% but reduces precision. A one-period persistence rule reaches 85.29%. [Full comparison](EXPERIMENTS.md).

**Risks.** Labels are autocorrelated. The historical market, vendor normalization, proxy target and feedback completeness may differ from deployment. Daily and seasonal slices can perform worse than averages. No person-level fairness assessment is possible with these fields. Equal error costs hide asymmetric economic consequences. PSI can miss conditional changes.

**Oversight.** Review operators should inspect data contracts, delayed joins and per-version evidence after an alert. Preserve prior versions. Stop the replay on missing outcomes or suspected leakage. Before real deployment obtain current licensed data, verify publication timestamps, evaluate cost-sensitive thresholds and calibration on untouched periods, test rollback and require release approval.
