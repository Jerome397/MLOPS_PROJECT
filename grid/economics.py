"""Retrospective training-cost analysis. Never imported by the policy engine."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .core import POLICIES


def summarize(root: Path) -> pd.DataFrame:
    rows = []
    for name in [*POLICIES, "delay4", "delay48", "delay336", "roll96", "roll672"]:
        folder = root / name
        result = json.loads((folder / "summary.json").read_text())
        decisions = json.loads((folder / "events.json").read_text())[1:]
        assert result["attempts"] == len(decisions)
        if name == "static":
            baseline = result["errors"]
        promoted = [e for e in decisions if e["promoted"]]
        below = [e for e in decisions if e["rolling"] < result["config"]["threshold"]]
        recovered = [e["recovery"] for e in below if e["recovery"] is not None]
        rows.append(
            {
                "strategy": name,
                "accuracy": result["accuracy"],
                "errors": result["errors"],
                "refits": len(decisions),
                "rejected": len(decisions) - len(promoted),
                "gain_per_fit": (baseline - result["errors"]) / len(decisions)
                if decisions
                else None,
                "first_attempt": result["first"],
                "first_release": promoted[0]["tick"] if promoted else None,
                "below_floor_attempts": len(below),
                "unresolved": len(below) - len(recovered),
                "median_return_ticks": np.median(recovered) if recovered else None,
                "median_pre": np.median([e["pre_week"] for e in promoted])
                if promoted
                else None,
                "median_post": np.median([e["post_week"] for e in promoted])
                if promoted
                else None,
                "lower_after_release": sum(
                    e["post_week"] < e["pre_week"] for e in promoted
                ),
            }
        )
    return pd.DataFrame(rows)


def plot(frame: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained")
    costs = np.linspace(0, 14, 250)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.18)
    for row, color in zip(
        frame.iloc[:3].itertuples(), ["#657996", "#007c76", "#c55022"]
    ):
        axes[0].scatter(row.refits, 100 * row.accuracy, c=color, s=62)
        axes[0].annotate(
            row.strategy.title(),
            (row.refits, 100 * row.accuracy),
            xytext=(-8 if row.refits > 100 else 8, 3),
            textcoords="offset points",
            ha="right" if row.refits > 100 else "left",
        )
        axes[1].plot(
            costs,
            row.errors + costs * row.refits,
            color=color,
            label=row.strategy.title(),
        )
    axes[0].set(xlabel="Retraining attempts", ylabel="Accuracy (%)", ylim=(84.4, 85.4))
    axes[1].set(
        xlabel="Cost per fit in units of one mistake",
        ylabel="Total cost",
        ylim=(6370, 6960),
    )
    axes[1].legend(frameon=False, loc="lower right")
    fig.savefig(path, dpi=190)
    plt.close(fig)


if __name__ == "__main__":
    base = Path("results")
    summary = summarize(base)
    summary.to_csv(base / "economics.csv", index=False, float_format="%.6f")
    plot(summary, base / "figures" / "cost.png")
