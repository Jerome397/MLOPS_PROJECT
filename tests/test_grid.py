import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from grid.api import app, states
from grid.core import Config, Engine, drift, gate, psi, reference
from grid.data import RAW, START, stream, transform, validate
from grid.replay import send
from grid.study import run


def test_psi():
    assert psi([1, 0], [1, 0]) == 0
    assert psi([50, 50], [0, 100]) > 0
    assert np.isfinite(psi([0, 3], [1, 2]))
    assert psi([5, 1], [3, 2]) == pytest.approx(psi([3, 2], [5, 1]))
    x, _ = stream()
    assert max(drift(reference(x[48:400]), x[48:400]).values()) == 0


def test_schema_and_future_mutation():
    d = pd.read_csv(RAW, skiprows=13, header=None)
    validate(d)
    x, _ = transform(d)
    d.loc[START:, 3:4] = 0
    np.testing.assert_equal(transform(d)[0][: START + 1], x[: START + 1])
    d.loc[50, 2] = 0
    with pytest.raises(ValueError):
        validate(d)


def make(policy="triggered"):
    x, y = stream()
    return Engine(
        policy,
        x[:START],
        y[:START],
        Config(roll=2, min_labels=2, cooldown=5, interval=2),
    )


@pytest.mark.parametrize(
    "policy,due", [("static", False), ("triggered", True), ("weekly", True)]
)
def test_schedule(policy, due):
    s = make(policy)
    x, _ = stream()
    for i in range(2):
        assert not s.due()
        s.total += 1
        s.feedback(x[START + i], 1, i)
    assert s.rolling == 0.5 and s.due() == due
    if due:
        s.before()
        assert s.events[-1]["available_through"] == START + 1
        s.total += 1
        assert not s.due()
    s.feedback(x[START + 2], 1, 1)
    assert s.rolling == 1


def test_gate_and_reproducibility():
    assert gate(0.7, 0.73) and not gate(0.8, 0.81)
    x, _ = stream()
    np.testing.assert_equal(
        make().model.predict(x[START:]), make().model.predict(x[START:])
    )


def test_no_lookahead(tmp_path):
    run("weekly", Config(delay=4, min_labels=10), tmp_path, limit=400)
    event = json.loads((tmp_path / "events.json").read_text())[1]
    assert event["available_through"] == START + 336 - 4


def test_live_registry_replay(monkeypatch, tmp_path):
    monkeypatch.setenv("ROOT", str(tmp_path))
    monkeypatch.setenv("DELAY", "1")
    with TestClient(app) as c:
        assert c.get("/ready").is_success and c.get("/health").is_success
        assert c.post("/predict", json={}).status_code == 422
        result = send(c, 705, 0)
        assert (
            result["weekly"]["attempts"] == 2 and result["triggered"]["attempts"] == 1
        )
        for k, s in states.items():
            expected = run(k, s.cfg, tmp_path / k, limit=705)
            assert expected["accuracy"] == result[k]["accuracy"]
            assert s.registry.load()[2] == s.version
        assert "elec_psi" in c.get("/metrics").text
        lines = [
            json.loads(line)
            for line in Path(states["static"].log.name).read_text().splitlines()
        ]
        assert lines[1]["request_id"] == lines[2]["request_id"]
        assert lines[2]["tick"] == lines[1]["tick"] + 1
        body = {
            "policy": "static",
            "tick": 1,
            "truth": "UP",
            "request_id": lines[1]["request_id"],
        }
        assert c.post("/feedback", json=body).status_code == 409
        assert states["static"].joined == 705
        monkeypatch.setattr("grid.core.gate", lambda a, b: True)
        s = states["weekly"]
        before = s.version
        s.fit("manual-test")
        assert s.registry.load()[2] == s.version > before


def test_tail_cannot_leak_into_resumed_predictions(monkeypatch, tmp_path):
    monkeypatch.setenv("ROOT", str(tmp_path))
    monkeypatch.setenv("DELAY", "4")
    with TestClient(app) as c:
        x, _ = stream()
        from grid.data import NAMES

        features = dict(zip(NAMES, x[START].tolist()))
        features["day"] = int(features["day"])
        req = {"policy": "weekly", "tick": 0, "features": features}
        assert (
            c.post(
                "/predict", json={**req, "features": {**features, "day": 9}}
            ).status_code
            == 422
        )
        rid = c.post("/predict", json=req).json()["request_id"]
        fb = {"policy": "weekly", "request_id": rid, "truth": "UP", "tick": 1}
        assert c.post("/feedback", json=fb).status_code == 409
        assert c.post("/feedback", json={**fb, "tick": 4}).is_success
        assert c.post("/predict", json={**req, "tick": 1}).status_code == 409


def test_metrics_while_refitting(monkeypatch):
    """Delay a fit deliberately and require the event loop to keep serving."""
    import asyncio
    import threading
    from types import SimpleNamespace

    from grid.api import metrics, predict

    release = threading.Event()

    class FitCompleted(Exception):
        pass

    def slow_fit():
        entered.set()
        if not release.wait(4):
            raise TimeoutError("The event loop stalled during fitting")
        raise FitCompleted

    entered = threading.Event()
    fake = SimpleNamespace(
        draining=False,
        total=1,
        joined=1,
        cfg=Config(),
        due=lambda: True,
        before=slow_fit,
    )
    monkeypatch.setitem(states, "static", fake)

    async def check():
        app.state.writer = asyncio.Lock()
        task = asyncio.create_task(predict(SimpleNamespace(policy="static", tick=1)))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            assert (await metrics()).status_code == 200
            assert not task.done() and app.state.writer.locked()
        finally:
            release.set()
            with pytest.raises(FitCompleted):
                await task
        assert not app.state.writer.locked()

    asyncio.run(check())
