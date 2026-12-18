"""Shared decision process. The only path to training history is feedback."""

import os
import time
from collections import deque
from dataclasses import asdict, dataclass

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

from .data import NAMES, START

PARAM = {"random_state": 42, "n_estimators": 40, "max_depth": 2, "learning_rate": 0.1}
POLICIES = ("static", "weekly", "triggered")
WEEK = 336


@dataclass(frozen=True)
class Config:
    roll: int = 336
    delay: int = 1
    threshold: float = 0.80
    interval: int = 336
    cooldown: int = 336
    min_labels: int = 336
    train: int = 1344

    def __post_init__(self):
        if min(asdict(self).values()) <= 0 or self.threshold > 1:
            raise ValueError("Expected positive settings and threshold <= 1")

    @classmethod
    def env(cls):
        return cls(
            **{k: type(v)(os.getenv(k.upper(), v)) for k, v in asdict(cls()).items()}
        )


def reference(x):
    result = {}
    for name, col in zip(NAMES, np.asarray(x).T):
        cuts = (
            np.arange(1.5, 7)
            if name == "day"
            else np.unique(np.quantile(col, [0.2, 0.4, 0.6, 0.8]))
        )
        result[name] = [cuts.tolist(), counts(col, cuts).tolist()]
    return result


def counts(col, cuts):
    return np.bincount(
        np.searchsorted(cuts, col, side="right"), minlength=len(cuts) + 1
    )


def psi(expected, actual):
    e, a = [(np.asarray(v) + 0.5) / (sum(v) + 0.5 * len(v)) for v in (expected, actual)]
    return float(((a - e) * np.log(a / e)).sum())


def drift(ref, x):
    return {
        name: psi(e, counts(col, cuts))
        for (name, (cuts, e)), col in zip(((n, ref[n]) for n in NAMES), np.asarray(x).T)
    }


def gate(old, new):
    return new >= old + 0.02


DEFAULT = Config()


class Engine:
    def __init__(self, policy, x, y, cfg=DEFAULT, registry=None):
        if policy not in POLICIES or len(y) != START or len(x) != START:
            raise ValueError("Expected exactly the initial five weeks")
        self.policy, self.cfg, self.registry = policy, cfg, registry
        self.history = deque(zip(x[48:], y[48:]), maxlen=cfg.train + WEEK)
        self.correct = deque(maxlen=cfg.roll)
        self.total = self.joined = self.hits = 0
        self.events = []
        self.last = -cfg.cooldown
        self.version = 0
        self.fit("initial")

    def feedback(self, x, y, pred):
        ok = int(y == pred)
        self.history.append((x, y))
        self.correct.append(ok)
        self.hits += ok
        self.joined += 1

    @property
    def rolling(self):
        return sum(self.correct) / max(1, len(self.correct))

    def due(self):
        c = self.cfg
        if not self.total or self.joined < c.min_labels:
            return False
        if self.policy == "weekly":
            return self.total % c.interval == 0
        return (
            self.policy == "triggered"
            and len(self.correct) == c.roll
            and self.total - self.last >= c.cooldown
            and self.rolling < c.threshold
        )

    def before(self):
        if self.due():
            self.fit(self.policy)
            self.last = self.total
            return True
        return False

    def fit(self, reason):
        x, y = map(np.asarray, zip(*self.history))
        vx, vy = x[-WEEK:], y[-WEEK:]
        start = time.perf_counter()
        model = GradientBoostingClassifier(**PARAM).fit(x[:-WEEK], y[:-WEEK])
        seconds = time.perf_counter() - start
        ref = reference(vx)
        new = float(model.score(vx, vy))
        old = float(self.model.score(vx, vy)) if self.version else None
        accept = old is None or gate(old, new)
        stop = START + self.joined
        event = {
            "reason": reason,
            "tick": self.total,
            "train_start": stop - len(x),
            "validation_start": stop - WEEK,
            "available_through": stop - 1,
            "seconds": seconds,
            "old": old,
            "new": new,
            "promoted": accept,
            "before": self.version,
            "rolling": self.rolling,
            "after": self.version,
        }
        if self.registry:
            model, ref, version = self.registry.record(model, ref, event, self.cfg)
        else:
            version = len(self.events) + 1
        if accept:
            self.model, self.ref, self.version = model, ref, version
            event["after"] = version
        self.events.append(event)
