"""Local trusted MLflow store, shared with the UI at the same absolute path."""

import json
import os
import subprocess
import tempfile
from importlib.metadata import version as package_version
from pathlib import Path

import mlflow
import mlflow.sklearn
from mlflow import MlflowClient

from .core import PARAM
from .data import SHA


def revision():
    if os.getenv("GIT_SHA"):
        return os.environ["GIT_SHA"]
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class Registry:
    def __init__(self, name):
        root = Path(os.getenv("ROOT", "runtime")).resolve()
        root.mkdir(parents=True, exist_ok=True)
        mlflow.set_tracking_uri("sqlite:///" + (root / "registry.db").as_posix())
        self.client = c = MlflowClient()
        self.name = "elec2-" + name
        exp = c.get_experiment_by_name(self.name)
        self.exp = (
            exp.experiment_id
            if exp
            else c.create_experiment(
                self.name, (root / "artifacts" / self.name).as_uri()
            )
        )
        if not any(
            m.name == self.name
            for m in c.search_registered_models(filter_string=f"name = '{self.name}'")
        ):
            c.create_registered_model(self.name)
        self.sha = revision()

    def load(self, alias="champion"):
        v = self.client.get_model_version_by_alias(self.name, alias)
        uri = f"models:/{self.name}/{v.version}"
        model = mlflow.sklearn.load_model(uri)
        return model, model.psi_reference, int(v.version)

    def record(self, model, ref, event, cfg):
        c = self.client
        model.psi_reference = ref
        with mlflow.start_run(
            experiment_id=self.exp, run_name=f"{event['reason']}-{event['tick']}"
        ) as run:
            rid = run.info.run_id
            mlflow.log_params(
                dict(
                    **PARAM,
                    **vars(cfg),
                    dataset="151-v1",
                    sha256=SHA,
                    git=self.sha,
                    **{
                        k: event[k]
                        for k in [
                            "reason",
                            "tick",
                            "train_start",
                            "validation_start",
                            "available_through",
                            "before",
                        ]
                    },
                )
            )
            mlflow.log_metrics(
                {
                    k: event[k]
                    for k in ["seconds", "old", "new", "rolling"]
                    if event[k] is not None
                }
            )
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "model"
                mlflow.sklearn.save_model(
                    model,
                    str(path),
                    serialization_format="cloudpickle",
                    pip_requirements=[
                        f"{package}=={package_version(package)}"
                        for package in (
                            "scikit-learn",
                            "numpy",
                            "mlflow",
                            "cloudpickle",
                        )
                    ],
                )
                (path / "reference.json").write_text(json.dumps(ref))
                mlflow.log_artifacts(str(path), "model")
            v = c.create_model_version(self.name, mlflow.get_artifact_uri("model"), rid)
            c.set_registered_model_alias(self.name, "challenger", v.version)
            event.update(run_id=rid, candidate=int(v.version))
            if event["promoted"]:
                self.load("challenger")
                c.set_registered_model_alias(self.name, "champion", v.version)
                try:
                    model, ref, version = self.load()
                    if version != int(v.version):
                        raise RuntimeError("Alias race")
                except Exception:
                    if event["before"]:
                        c.set_registered_model_alias(
                            self.name, "champion", str(event["before"])
                        )
                    raise
                event["after"] = version
            c.set_model_version_tag(self.name, v.version, "gate", json.dumps(event))
            mlflow.log_dict(event, "decision.json")
            return model, ref, int(v.version)

    def summary(self, result, path):
        with mlflow.start_run(experiment_id=self.exp, run_name="production replay"):
            mlflow.log_params(
                {
                    "sha256": SHA,
                    "git": self.sha,
                    "production_start": 1680,
                    "production_end": 45311,
                }
            )
            mlflow.log_metrics(
                {k: v for k, v in result.items() if isinstance(v, (float, int))}
            )
            mlflow.log_artifacts(str(path))
            import pandas as pd
            from matplotlib import pyplot as plt

            trace = pd.read_csv(path / "trace.csv.gz")
            fig, ax = plt.subplots(figsize=(9, 3), layout="constrained")
            ax.plot(trace.tick, trace["rolling"], color="#007c76", linewidth=0.8)
            ax.set(xlabel="Production tick", ylabel="Joined rolling accuracy")
            mlflow.log_figure(fig, "rolling.png")
            plt.close(fig)
