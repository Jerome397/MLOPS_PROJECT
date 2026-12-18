"""Diagnostic search, uncertainty and plots from the saved production trace."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from .core import POLICIES, WEEK, drift, reference
from .data import START, stream


def analyze(base=Path("results")):
    x, y = stream()
    results = {}
    print("Persistence accuracy", np.mean(y[START:] == y[START - 1 : -1]))
    figdir = base / "figures"
    figdir.mkdir(exist_ok=True)
    traces = {k: pd.read_csv(base / k / "trace.csv.gz") for k in POLICIES}
    for k, df in traces.items():
        assert np.array_equal(df.truth, y[START:])
        events = json.loads((base / k / "events.json").read_text())
        if k == "triggered":
            print(
                "median recovery",
                np.median([e["recovery"] for e in events if e.get("recovery")]),
            )
        for e in events:
            if e["promoted"]:
                results[k, e["after"]] = reference(
                    x[e["validation_start"] : e["available_through"] + 1]
                )
    weeks = len(df) // WEEK
    rng = np.random.default_rng(42)
    idx = rng.integers(0, weeks, (5000, weeks))
    for a, b in [
        ("weekly", "triggered"),
        ("weekly", "static"),
        ("triggered", "static"),
    ]:
        diff = traces[a].hit.astype(float) - traces[b].hit.astype(float)
        print(
            a,
            b,
            np.percentile(
                diff.values[: weeks * WEEK].reshape(-1, WEEK).mean(1)[idx].mean(1),
                [2.5, 97.5],
            ),
        )
    records = []
    for k, df in traces.items():
        for end in range(WEEK, len(df) + 1, 48):
            window = df.iloc[end - WEEK : end]
            if window.version.nunique() != 1:
                continue
            v = window.version.iloc[0]
            psis = drift(results[k, v], x[START + end - WEEK : START + end])
            records.append(
                dict(
                    policy=k,
                    version=v,
                    end=end,
                    accuracy=window.hit.mean(),
                    maximum=max(psis.values()),
                    **psis,
                )
            )
    w = pd.DataFrame(records)
    w.to_csv(base / "daily.csv", index=False)
    cases = []
    for (_, v), g in w.groupby(["policy", "version"]):
        for i in range(len(g)):
            if g.iloc[i].maximum >= 0.1:
                continue
            for j in range(i + 1, min(i + 8, len(g))):
                if g.iloc[j].maximum >= 0.1 or g.iloc[j].end - g.iloc[i].end != 48 * (
                    j - i
                ):
                    break
                cases.append(
                    (g.iloc[i].accuracy - g.iloc[j].accuracy, g.iloc[i : j + 1])
                )
    drop, case = max(cases, key=lambda t: t[0])
    print(len(cases), drop, case.to_string(index=False))
    case.to_csv(base / "case.csv", index=False)
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#c3ced7",
            "text.color": "#153348",
        }
    )
    colors = ["#77899d", "#007c76", "#d96128"]
    fig, ax = plt.subplots(figsize=(10, 3.1), layout="constrained")
    for k, c in zip(POLICIES, colors):
        t = traces[k]
        ax.plot(
            t.tick / 336,
            100 * t.hit.rolling(4 * 336).mean(),
            lw=1.5,
            color=c,
            label=k.title(),
        )
    ax.legend(ncol=3, frameon=False)
    ax.grid(axis="y", alpha=0.2)
    ax.set(xlabel="Production week", ylabel="Trailing four weeks correct (%)")
    fig.savefig(figdir / "policies.png", dpi=190)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.1), layout="constrained")
    ax = axes[0]
    ax.plot(case.end, case.accuracy * 100, marker="o", color=colors[2])
    ax.set(
        ylabel="Correct (%)",
        xlabel="End tick (exclusive)",
        title="Trailing week accuracy",
    )
    ax.ticklabel_format(useOffset=False)
    ax = axes[1]
    for name in case.columns[5:]:
        ax.plot(case.end, case[name], marker=".", label=name)
    ax.axhline(0.1, color="#bb4455", ls="--")
    ax.set(
        xlabel="End tick (exclusive)",
        title="Input PSI against validation",
        ylim=(-0.005, 0.115),
    )
    ax.ticklabel_format(useOffset=False)
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    fig.savefig(figdir / "case.png", dpi=190)


if __name__ == "__main__":
    analyze()
