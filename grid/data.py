"""OpenML 151. Row t is the target settlement, its features are known at t-1."""

import urllib.request
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

SHA = "2d86fbc74c69a5c04bcde0119bce280dd6d8efa0115987edc75b77ccf024d7f2"
URL = "https://api.openml.org/data/v1/download/2419/electricity.arff"
NAMES = ["day", "period", "price_gap", "price_change", "demand_change"]
START = 1680
RAW = Path("data/electricity.arff")


def validate(d):
    if d.shape != (45312, 9) or d.isna().any().any() or set(d[8]) != {"UP", "DOWN"}:
        raise ValueError("Invalid Elec2 schema or labels")
    i = np.arange(len(d))
    if not np.allclose(d[2], i % 48 / 47, rtol=0, atol=1e-6) or not np.array_equal(
        d[1], (i // 48 + 1) % 7 + 1
    ):
        raise ValueError("Settlement sequence broken")
    if not d[[0, 2, 3, 4, 5, 6, 7]].apply(lambda s: s.between(0, 1)).all().all():
        raise ValueError("Features outside normalized range")


def transform(d):
    price = d[3].shift()
    return np.column_stack(
        [
            d[1],
            d[2],
            price - price.rolling(48).mean(),
            price.diff(),
            d[4].shift().diff(),
        ]
    ), (d[8] == "UP").astype(int).to_numpy()


def prepare():
    RAW.parent.mkdir(exist_ok=True)
    raw = (
        RAW.read_bytes()
        if RAW.exists()
        else urllib.request.urlopen(URL, timeout=120).read()
    )
    if sha256(raw).hexdigest() != SHA:
        raise ValueError("OpenML checksum mismatch")
    RAW.write_bytes(raw)
    d = pd.read_csv(RAW, skiprows=13, header=None)
    validate(d)
    x, y = transform(d)
    np.savez("data/stream.npz", x=x, y=y)
    print(
        d.describe(),
        d[8].value_counts(),
        "date reversals",
        (d.iloc[::48, 0].diff() < 0).sum(),
    )
    for start, end in [(48, 1344), (1344, START), (START, len(x))]:
        print(start, end, y[start:end].mean())


def stream():
    with np.load("data/stream.npz") as d:
        return d["x"], d["y"]


if __name__ == "__main__":
    prepare()
