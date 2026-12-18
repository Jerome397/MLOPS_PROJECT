# Seven-minute presentation and live handoff

## Speaker 1 • 0:00–2:00 • The forecast

**1. What is the target?** Show page 1 of the report.

“Imagine the market closes a half-hour period. We have its price and demand. Can we predict whether the next settlement will be above its 24-hour moving average? This distinction matters. The price could decline slightly and still count as UP. Using the next price as an input would give away the answer.”

**2. How do we replay time?** Show the architecture diagram.

“We verified all 48 slots per day. The normalized date sometimes runs backward, so we preserve row order. Five weeks establish a common starting model and validation reference. After that, every policy sees the same 43,632 forecasts. Each has its own registry and outcome history. Watch how a prediction becomes a training observation.”

## Speaker 2 • 2:00–4:30 • Live monitoring

**3. The journey of one label.** Run the short demo. Open /model-info and the operations dashboard.

“FastAPI scores the request, stamps it with a version and assigns a unique ID. One tick later the replay client returns the truth. Only the corresponding pending ID can be consumed. The system can remain available and fast while the market moves away from our model.”

**4. When input monitoring misses losses.** Switch to the model dashboard and report page 2.

“Prometheus samples every second. Rolling accuracy waits for a full week of joined outcomes. In the historical trace this champion went from 296 correct predictions to 271. Its largest measured input PSI stayed under 0.1 at every daily check. Different outcomes for similar inputs would explain that, but changing feature interactions and random variation could also explain it. We need feedback to see the mistakes.”

“Forecast 693 completed the first bad window. A one-period delay revealed it at 694. With a week of delay it took until 1,029. Now look at why the champion version stayed flat.”

## Speaker 3 • 4:30–7:00 • The decision

**5. Why did the first candidate fail?** Open MLflow’s triggered experiment and the gate tag for tick 694.

“The new model scored 78.57% on the most recent labeled week. The incumbent had 79.76%. We require a two-point gain. A trigger starts training, but a separate gate controls deployment. The first real promotion came at 5,531. The recorded dashboard on page 3 shows that change.”

**6. What is one fewer error worth?** Return to the policy table.

“Weekly made 6,431 mistakes. Triggered made 6,500 and saved 105 fits. Static made 6,750. Under a training budget we prefer triggered. The paired weekly uncertainty range includes zero for the top two, so we would avoid calling this universal.”

**7. What would we do next?**

“Repeating the latest class reached 85.29%. That is a strong challenge to the business case. Before spending money on deployment we would validate on a newer market, verify when measurements arrive and price each kind of mistake. The durable lesson is to measure outcomes, keep release decisions auditable and pay attention to the cost of every attempt.”
