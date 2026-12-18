"""Single-writer chronological stream. Restart creates a fresh replay session."""

import asyncio
import json
import os
import uuid
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import psutil
from anyio.to_thread import run_sync
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel, ConfigDict, Field

from .core import POLICIES, WEEK, Config, Engine, drift
from .data import START, stream
from .registry import Registry

Policy = Literal["static", "weekly", "triggered"]


class Features(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    day: int = Field(ge=1, le=7)
    period: float = Field(ge=0, le=1)
    price_gap: float = Field(ge=-1, le=1)
    price_change: float = Field(ge=-1, le=1)
    demand_change: float = Field(ge=-1, le=1)


class Request(BaseModel):
    policy: Policy
    tick: int = Field(ge=0)
    features: Features


class Feedback(BaseModel):
    policy: Policy
    request_id: uuid.UUID
    tick: int = Field(ge=1)
    truth: Literal["UP", "DOWN"]


gauges = {
    k: Gauge("elec_" + k, k, ["policy"])
    for k in [
        "rolling",
        "accuracy",
        "up_share",
        "confidence",
        "version",
        "pending",
        "delay",
        "threshold",
        "price_gap_mean",
    ]
}
counters = {
    k: Counter("elec_" + k, k, ["policy"])
    for k in ["predictions", "joined", "attempts", "promotions"]
}
psi = Gauge("elec_psi", "Validation versus recent settlements", ["policy", "feature"])
latency = Histogram(
    "elec_inference_seconds",
    "Scoring only",
    ["policy"],
    buckets=(0.0001, 0.00025, 0.0005, 0.001, 0.002, 0.005, 0.01, 0.05, 0.2, 1),
)
errors = Counter("elec_errors", "Unsuccessful HTTP requests")
cpu = Gauge("elec_cpu_percent", "CPU utilization visible to process")
rss = Gauge("elec_rss_bytes", "Resident API memory")
proc = psutil.Process()
states = {}


def log(s, kind, **fields):
    s.log.write(
        json.dumps(
            dict(
                kind=kind,
                timestamp=datetime.now(UTC).isoformat(),
                policy=s.policy,
                **fields,
            )
        )
        + "\n"
    )


@asynccontextmanager
async def lifespan(app):
    app.state.writer = asyncio.Lock()
    cfg = Config.env()
    x, y = stream()
    folder = Path(os.getenv("ROOT", "runtime")) / "logs" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    try:
        for k in POLICIES:
            s = Engine(k, x[:START], y[:START], cfg, Registry("live-" + k))
            s.pending = {}
            s.draining = False
            s.recent = deque(maxlen=WEEK)
            s.log = (folder / (k + ".jsonl")).open("w", buffering=1)
            states[k] = s
            log(s, "fit", **s.events[-1])
            for c in counters.values():
                c.labels(k)
            gauges["threshold"].labels(k).set(cfg.threshold)
            gauges["version"].labels(k).set(s.version)
        yield
    finally:
        for s in states.values():
            s.log.close()
        states.clear()


app = FastAPI(lifespan=lifespan, title="Elec2 • settlement replay")


@app.middleware("http")
async def observe(request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        errors.inc()
        raise
    if response.status_code >= 400:
        errors.inc()
    return response


@app.get("/health")
async def health():
    return {"alive": True}


@app.get("/ready")
async def ready():
    if len(states) != 3:
        raise HTTPException(503, "loading")
    return {"ready": True}


@app.get("/model-info")
async def info():
    return {
        k: {
            "version": s.version,
            "registry": s.registry.name,
            "config": vars(s.cfg),
            "next_tick": s.total,
            "pending": len(s.pending),
            "joined": s.joined,
            "accuracy": s.hits / max(1, s.joined),
            "attempts": len(s.events) - 1,
        }
        for k, s in states.items()
    }


@app.get("/metrics")
async def metrics():
    cpu.set(proc.cpu_percent())
    rss.set(proc.memory_info().rss)
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.post("/predict")
async def predict(r: Request):
    async with app.state.writer:
        s = states[r.policy]
        if (
            s.draining
            or r.tick != s.total
            or s.joined < max(0, r.tick - s.cfg.delay + 1)
        ):
            raise HTTPException(409, "Next tick or outstanding feedback required")
        # Keep the ordered writer while allowing scrapes and health checks during fitting.
        if s.due() and await run_sync(s.before):
            e = s.events[-1]
            log(s, "fit", **e)
            counters["attempts"].labels(s.policy).inc()
            if e["promoted"]:
                counters["promotions"].labels(s.policy).inc()
        x = list(r.features.model_dump().values())
        with latency.labels(s.policy).time():
            p = float(s.model.predict_proba([x])[0, 1])
        rid = uuid.uuid4()
        pred = int(p >= 0.5)
        s.pending[rid] = (r.tick, x, pred, s.version)
        s.total += 1
        s.recent.append((x, pred))
        out = {
            "request_id": str(rid),
            "tick": r.tick,
            "model_version": s.version,
            "prediction": "UP" if pred else "DOWN",
            "probability": p,
        }
        log(s, "prediction", features=r.features.model_dump(), **out)
        counters["predictions"].labels(s.policy).inc()
        for key, value in {
            "version": s.version,
            "confidence": max(p, 1 - p),
            "pending": len(s.pending),
            "up_share": sum(z for _, z in s.recent) / len(s.recent),
        }.items():
            gauges[key].labels(s.policy).set(value)
        if len(s.recent) == WEEK and (
            s.total % 12 == 0 or s.events[-1]["tick"] == r.tick
        ):
            recent = [row for row, _ in s.recent]
            for name, v in drift(s.ref, recent).items():
                psi.labels(s.policy, name).set(v)
            gauges["price_gap_mean"].labels(s.policy).set(
                sum(a[2] for a in recent) / WEEK
            )
        return out


@app.post("/feedback")
async def feedback(r: Feedback):
    async with app.state.writer:
        s = states[r.policy]
        if r.request_id not in s.pending:
            raise HTTPException(409, "Unknown or consumed request")
        tick, x, pred, version = s.pending[r.request_id]
        if tick != s.joined or r.tick != tick + s.cfg.delay or r.tick < s.total:
            raise HTTPException(409, "Feedback must arrive in order at the due tick")
        # Advancing past the prediction clock is only valid when flushing the tail.
        # Seal this policy so a future label cannot enter a resumed replay.
        if r.tick > s.total:
            s.draining = True
        del s.pending[r.request_id]
        s.feedback(x, int(r.truth == "UP"), pred)
        log(
            s,
            "feedback",
            request_id=str(r.request_id),
            tick=r.tick,
            truth=r.truth,
            model_version=version,
            correct=s.correct[-1],
        )
        counters["joined"].labels(s.policy).inc()
        for key, value in {
            "accuracy": s.hits / s.joined,
            "pending": len(s.pending),
            "delay": r.tick - tick,
        }.items():
            gauges[key].labels(s.policy).set(value)
        if len(s.correct) == s.cfg.roll:
            gauges["rolling"].labels(s.policy).set(s.rolling)
        return {"joined": s.joined, "rolling": s.rolling}
