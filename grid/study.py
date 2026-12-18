"""Deterministic event-time backtest. Vectorize scores only, invalidate at each promotion."""

import argparse
import json
from collections import deque
from pathlib import Path

import pandas as pd
from sklearn import metrics as m

from .core import POLICIES, WEEK, Config, Engine, drift
from .data import START, stream


def evaluate(y, p):
    z = p >= 0.5
    return {
        "accuracy": m.accuracy_score(y, z),
        "balanced": m.balanced_accuracy_score(y, z),
        "precision": m.precision_score(y, z),
        "recall": m.recall_score(y, z),
        "f1": m.f1_score(y, z),
        "auc": m.roc_auc_score(y, p),
        "errors": int(sum(y != z)),
        "matrix": m.confusion_matrix(y, z).tolist(),
    }


def run(policy, cfg, path, track=False, limit=None):
    x, y = stream()
    reg = None
    if track:
        from .registry import Registry

        reg = Registry("study-" + policy)
    engine = Engine(policy, x[:START], y[:START], cfg, reg)
    pending = deque()
    rows = []
    weeks = []
    boundary = START
    version = None
    end = min(len(x), START + limit) if limit else len(x)
    for t in range(START, end + cfg.delay):
        if pending and pending[0][0] + cfg.delay == t:
            i, pred = pending.popleft()
            engine.feedback(x[i], y[i], pred)
        if t >= end:
            continue
        engine.before()
        if version != engine.version or t >= boundary:
            boundary = min(t + WEEK, end)
            scores = engine.model.predict_proba(x[t:boundary])[:, 1]
            offset = t
            version = engine.version
        p = scores[t - offset]
        pending.append((t, int(p >= 0.5)))
        engine.total += 1
        rows.append(
            (
                t - START,
                p,
                version,
                engine.rolling if engine.joined >= cfg.roll else None,
            )
        )
        if engine.total % WEEK == 0:
            weeks.append(
                dict(
                    week=engine.total // WEEK,
                    version=version,
                    **drift(engine.ref, x[t + 1 - WEEK : t + 1]),
                )
            )
    assert engine.joined == end - START
    df = pd.DataFrame(rows, columns=["tick", "prob", "version", "rolling"])
    df["truth"] = y[START:end]
    df["hit"] = (df.prob >= 0.5) == df.truth
    result = evaluate(df.truth, df.prob)
    assert int(df.hit.sum()) == engine.hits
    events = engine.events[1:]
    for e in events:
        t = e["tick"]
        e["pre_week"] = df.hit.iloc[t - WEEK : t].mean()
        e["post_week"] = df.hit.iloc[t : t + WEEK].mean()
        recovery = df.index[(df.tick > t) & (df["rolling"] >= cfg.threshold)]
        e["recovery"] = (
            int(recovery[0] - t)
            if len(recovery) and e["rolling"] < cfg.threshold
            else None
        )
    result.update(
        attempts=len(events),
        promotions=sum(e["promoted"] for e in events),
        seconds=sum(e["seconds"] for e in events),
        below=int((df["rolling"] < cfg.threshold).sum()),
        first=events[0]["tick"] if events else None,
    )
    path.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        path / "trace.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}
    )
    w = pd.DataFrame(weeks)
    if weeks:
        w["accuracy"] = df.groupby(df.tick // WEEK).hit.mean().values[: len(w)]
        w.to_csv(path / "weeks.csv", index=False)
    (path / "events.json").write_text(json.dumps(engine.events, indent=2))
    (path / "summary.json").write_text(
        json.dumps(dict(config=vars(cfg), **result), indent=2)
    )
    if reg:
        reg.summary(result, path)
    print(path, result, flush=True)
    return result


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--track", action="store_true")
    a.add_argument("--extra", action="store_true")
    a.add_argument("--out", default="results")
    args = a.parse_args()
    jobs = {p: (p, Config()) for p in POLICIES}
    if args.extra and args.track:
        a.error("Use isolated secondary simulations without --track")
    if args.extra:
        jobs = {f"delay{d}": ("triggered", Config(delay=d)) for d in [4, 48, 336]}
        jobs.update({f"roll{r}": ("triggered", Config(roll=r)) for r in [96, 672]})
    for name, (policy, cfg) in jobs.items():
        run(policy, cfg, Path(args.out) / name, args.track)
