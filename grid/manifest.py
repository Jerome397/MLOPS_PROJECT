"""Match an MLflow-backed replay to an archived study by tick and predictions."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .core import POLICIES


def compare(archive: Path, tracked: Path, sha: str) -> pd.DataFrame:
    rows = []
    for policy in POLICIES:
        original, replica = archive / policy, tracked / policy
        a, b = [pd.read_csv(folder / "trace.csv.gz") for folder in (original, replica)]
        for field in ("tick", "truth", "hit"):
            np.testing.assert_array_equal(a[field], b[field])
        for field in ("prob", "rolling"):
            np.testing.assert_allclose(
                a[field], b[field], rtol=0, atol=1e-8, equal_nan=True
            )
        events, versions = [
            json.loads((folder / "events.json").read_text())
            for folder in (original, replica)
        ]
        mapping = {}
        for reference, event in zip(events, versions, strict=True):
            for key in (
                "tick",
                "reason",
                "promoted",
                "train_start",
                "validation_start",
                "available_through",
                "old",
                "new",
            ):
                if reference[key] != event[key]:
                    raise ValueError(
                        f"Mismatch for {policy} at {event['tick']} in {key}"
                    )
            if event["promoted"]:
                mapping[reference["after"]] = event["after"]
            rows.append(
                {
                    "git_sha": sha,
                    "registered_model": "elec2-study-" + policy,
                    "tick": event["tick"],
                    "run_id": event["run_id"],
                    "version": event["candidate"],
                    "promoted": event["promoted"],
                    "champion_after": event["after"],
                    "fit_seconds": event["seconds"],
                }
            )
        np.testing.assert_array_equal(a.version.map(mapping), b.version)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tracked", type=Path)
    parser.add_argument("sha")
    parser.add_argument("--archive", type=Path, default=Path("results"))
    parser.add_argument("--out", type=Path, default=Path("results/registry.csv"))
    args = parser.parse_args()
    index = compare(args.archive, args.tracked, args.sha)
    index.to_csv(args.out, index=False)
    print(f"Verified {len(index)} versions across {len(POLICIES)} policies")
