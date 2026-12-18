# Development record • 18 December 2026

All times in the experiment are simulated settlement ticks unless explicitly described as wall time. This is a milestone record, not a transcript. The source slides, university PDF, local caches and registry database are excluded from Git.

|Checkpoint|Action and evidence|
|---|---|
|b8be7d5|Checked git status, branches and remote metadata. The public repository had size zero and no advertised refs. The connector lacked push permission. Authenticated desktop Git accepted a dry run to main. Located both university files in Downloads, extracted the common monitoring and M2 sections, and mapped 305 slides across 12 decks.|
|e3e7b5d|Retrieved OpenML JSON and the ARFF by HTTPS. Matched source MD5, recorded SHA-256 and ran python -m grid.data. Found unreliable normalized dates but a continuous weekday/period sequence.|
|8185bcb|Implemented lag features, shallow boosting, validation references, policy eligibility and promotion gate. Initial validation yielded 287 correct of 336.|
|41d6488|Added MLflow tracking, aliases and the prequential study. A pandas name collision between the rolling column and DataFrame.rolling initially broke recovery analysis. Changed to bracket indexing and reran python -m grid.study and python -m grid.study --extra.|
|ee416db|Added prediction and feedback contracts, simulator, UTC JSON lines and metrics in FastAPI. Each policy owns its ledger.|
|be2b9e5 and 8305dd4|Ran dvc init and dvc repro. Refreshed the lock after source formatting. Cloned the published repository separately and repeated the download and DVC stage. The processed MD5 matched ad4ad0734be6908de1a8797f8f6b4cf0. Git on Windows reported a line-ending refresh for dvc.lock with no content diff.|
|cc5e0c8|Ran python -m grid.evidence. Compared matched weeks and found the same-version low-PSI example. Verified 171 qualifying pairs.|
|827e3b9 and 396ad53|Added pytest, GitHub Actions, Dockerfile, Compose and dashboard provisioning. docker compose config passed. Prometheus promtool validated four rules.|
|9b5f852|A cached MLflow 3 runtime used a different serialization default. Made cloudpickle explicit for locally trained artifacts and recorded actual package versions. Long sandbox paths caused WinError 206 in the first registry test. Reran with a short writable TEMP path. Added a test sealing the stream after delayed tail delivery. Ruff and nine tests passed.|
|e3aebb1 and ccb0508|Saved primary and sensitivity traces, two Grafana captures and supporting documentation. The 6,000-tick rehearsal verified 18,000 joined predictions, 17 weekly and 7 triggered attempts against grid.audit.|
|f7bbca1|The first Linux CI run failed at MLflow registry initialization. SQLAlchemy 2.1.10 had removed FallbackAsyncAdaptedQueuePool. Pinned SQLAlchemy 2.0.43 in requirements-runtime.txt and reran. [GitHub Actions run 50382399360](https://github.com/Jerome397/MLOPS_PROJECT/actions/runs/50382399360) passed. The pinned Windows suite also passed all nine tests, with dependency warnings.|
|06251c1 and eb908a5|Added a third, cost-focused dashboard and python -m grid.economics. Rendered report/M2.html through Edge and inspected all three PDF pages with Poppler. Added the three-person script and demo runbook.|

## Validation environments

The original CPU study used scikit-learn 1.7.2, NumPy 2.3.4 and pandas 2.3.3. Results under each policy directory use local ordinal model versions. While the pinned Docker image downloaded, a separate compatibility stack used a locally cached MLflow 3.16.1 and scikit-learn 1.9.1 image. It produced the same hit and version vectors in all three complete studies. The Grafana rehearsal images were captured from this stack. A local registry version depends on session history. Compare gate ticks and decisions across runs.

The release stack uses Python 3.13, MLflow 2.22.2 and the repository pins. A second Compose project with alternate loopback ports avoided interfering with the ongoing replay. It served the 1,100-tick demo, joined all 3,300 outcomes and passed the log audit. All policies had 891 correct forecasts. Weekly attempted three fits and triggered two. The complete pinned tracked study agreed with the archived primary results. Native Windows and CI checks use the same direct dependencies. The MLflow container has no Git executable, so the Compose GIT_SHA argument provides source identity. The image can emit a Git discovery warning without affecting the logged parameter.

## Release evidence

The pinned release image populated the default Compose volume with 156 study model versions (three initial fits and 153 refits). The source SHA for the run was eb908a5e8a71c10f50f8879fd4639b6d2eafacc8. The registry recorded that value in its run parameters. Both candidate and champion IDs can be looked up in [the run index](../results/registry.csv). The local MLflow UI uses the same volume. Fresh installations assign their own run IDs. The pinned tracked run spent 8.00 seconds fitting weekly candidates and 1.71 seconds fitting triggered candidates. All classification and promotion results matched the archived study. The native audit used python -m grid.manifest with the tracked output directory and run SHA. It checks forecast and rolling score parity to absolute tolerance 1e-8, joined outcomes, time boundaries and versions.

The full test history includes an expected warning from the slim container when MLflow cannot discover a Git executable. The Windows test suite emits upstream deprecation warnings. GitHub Actions run [50383489282](https://github.com/Jerome397/MLOPS_PROJECT/actions/runs/50383489282) verified the report release commit.

## Complete traffic and monitoring follow-up

The compatibility stack replayed all 43,632 forecasts for each policy through HTTP and drained every outcome. The grid.audit command matched all 130,896 predictions to the saved probability traces and checked the timing and identity of each feedback pair. Correct counts were 36,882 static, 37,201 weekly and 37,132 triggered. The full model, cost and operations captures preserve the actual wall-clock series including gaps. Under simultaneous builds and training, 71 of 841 recorded up samples were zero. This is an operational limitation even though no predictions were lost.

Commit c2e0657 moves eligible refits to a worker thread while keeping chronological writes serialized. A separate regression test deliberately pauses the fit, checks that metrics remain available and verifies the lock is released after a fit exception. The full traffic capture predates this scheduling change. It should not be used as a benchmark of the revised service. The pinned release image also passed an uncached HTTPS dataset download into a temporary Linux directory.
