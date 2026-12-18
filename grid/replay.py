"""One request per settlement per policy. Flush labels without extra forecasts."""

import argparse
import time
from collections import deque

import httpx

from .data import NAMES, START, stream


def send(client, limit=1100, pace=0.03):
    x, y = stream()
    status = client.get("/model-info").raise_for_status().json()
    if any(s["next_tick"] for s in status.values()):
        raise RuntimeError("Restart API for a new independent session")
    delay = status["weekly"]["config"]["delay"]
    n = min(len(y) - START, limit or len(y))
    queue = deque()
    for t in range(n + delay):
        while queue and queue[0][0] + delay == t:
            i, k, rid = queue.popleft()
            client.post(
                "/feedback",
                json={
                    "policy": k,
                    "request_id": rid,
                    "tick": t,
                    "truth": "UP" if y[START + i] else "DOWN",
                },
            ).raise_for_status()
        if t < n:
            features = dict(zip(NAMES, x[START + t].tolist()))
            features["day"] = int(features["day"])
            for k in status:
                r = client.post(
                    "/predict", json={"policy": k, "tick": t, "features": features}
                ).raise_for_status()
                queue.append((t, k, r.json()["request_id"]))
            if pace:
                time.sleep(pace)
    result = client.get("/model-info").raise_for_status().json()
    assert not queue and all(
        v["joined"] == n and not v["pending"] for v in result.values()
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--limit", type=int, default=1100, help="0 for full data")
    parser.add_argument("--pace", type=float, default=0.03)
    args = parser.parse_args()
    with httpx.Client(base_url=args.url, timeout=120, trust_env=False) as client:
        print(send(client, args.limit, args.pace))
