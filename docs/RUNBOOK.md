# Incident response

The thresholds below are wall-clock demo durations. Simulated time governs training independently. Inspect **http://localhost:9090/alerts**. Alertmanager and external paging are outside this local deployment.

|Alert|First checks|Action|
|---|---|---|
|ServiceUnreachable · critical after 30 s|Run docker compose ps and docker compose logs --tail 60 api prepare. Check /ready and the registry volume.|Resolve data validation, missing model files or resource pressure before restarting. Restart the replay at zero.|
|FeedbackStalled · critical after a 30 s flat window and 30 s persistence|Check outstanding IDs and the first client error. Inspect tick order and delay.|Never invent labels or resend all joins. For interrupted sessions restart API and replay.|
|PersistentInputShift · warning after 15 s|Find feature and version. Compare ranges, units and the reference against incoming values.|Fix upstream corruption first. If accuracy holds, record the shift and continue observing. Avoid automatic retraining from PSI alone.|
|AccuracyLow · warning after 5 s|Check join completeness, version changes, class mix and recent gate decisions.|Inspect the previous champion and challenge score. A model regression calls for rollback. Legitimate change can warrant a gated candidate.|

In a disposable study registry, restore a known good version with MlflowClient.set_registered_model_alias(name, "champion", version) after verifying the experiment and reference. The running API reads the alias on internal promotion only. External alias edits do not hot-reload it. A fresh live session deliberately restores initial conditions. For a live regression stop replay, retain logs, correct the release decision in code and rerun from the start. A production operator would need a separate authenticated rollback and resume path.
