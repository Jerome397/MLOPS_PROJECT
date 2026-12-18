"""Verify an HTTP replay against the saved study, including every delayed join."""

import argparse
import json
from pathlib import Path

import pandas as pd

from .core import POLICIES


def audit(folder: Path, base: Path):
    for policy in POLICIES:
        trace = pd.read_csv(base / policy / "trace.csv.gz")
        expected = json.loads((base / policy / "events.json").read_text())
        pending = {}
        seen = set()
        fits = n = hits = 0
        with (folder / f"{policy}.jsonl").open() as f:
            for line in f:
                row = json.loads(line)
                tick = row["tick"]
                if row["kind"] == "fit":
                    assert (
                        tick == expected[fits]["tick"]
                        and row["promoted"] == expected[fits]["promoted"]
                    )
                    active = row["after"]
                    fits += 1
                    continue
                rid = row["request_id"]
                if row["kind"] == "prediction":
                    assert (
                        tick == n and rid not in seen and active == row["model_version"]
                    )
                    assert abs(row["probability"] - trace.prob.iat[n]) < 1e-8
                    seen.add(rid)
                    pending[rid] = (n, active)
                    n += 1
                else:
                    i, version = pending.pop(rid)
                    assert tick == i + 1 and row["model_version"] == version
                    assert int(row["truth"] == "UP") == trace.truth.iat[i]
                    assert row["correct"] == trace.hit.iat[i]
                    hits += row["correct"]
        assert not pending and n and fits == sum(e["tick"] < n for e in expected)
        print(policy, n, hits, fits - 1, "verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--logs", type=Path, default=Path("runtime/logs"))
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args()
    audit(max(args.logs.iterdir(), key=lambda p: p.stat().st_mtime), args.results)
