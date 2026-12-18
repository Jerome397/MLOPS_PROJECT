# Three-person briefing

**The question.** Can we keep a half-hour electricity classifier accurate when outcomes arrive late and every refit has a cost?

**Speaker 1 · data and architecture.** OpenML 151 has 45,312 rows. The label compares NSW price to the preceding day's moving average. Forecast the next class using known calendar information and lagged price and demand signals. The first five weeks provide fitting and validation. All 43,632 later forecasts are evaluated in order. No sorting by the unreliable date field. A week equals 336 settlements.

**Speaker 2 · monitoring and feedback.** FastAPI produces an ID and a versioned log. At t+1 the simulator delivers truth once. Prometheus scrapes every second. Grafana separates operational health from prediction quality. Input PSI compares a validation reference with recent values. Show the two adjacent weeks with 296 versus 271 hits, all daily PSI readings below 0.1. This is consistent with a changed relationship and cannot prove the cause. At d=1,4,48,336 the first decisions are 694,697,741,1029.

**Speaker 3 · release economics.** Static 84.53%. Weekly 85.26%, 129 attempts and 7 promotions. Triggered 85.10%, 24 attempts and 5 promotions. The comparison trades 69 errors against 105 extra fits. The confidence range for the difference includes zero. Persistence reaches 85.29%. Do not claim general superiority. Emphasize that late labels enable both detection and a defensible release decision.

**Demo cue.** At tick 694 the trigger attempts a fit and retains the model. A real promotion occurs at 5,531. Use the archived Grafana capture if a short demonstration ends earlier. Distinguish wall time, simulated ticks, model versions and fit counts.
