"""Regenerate Grafana JSON without a running server."""

import json
from pathlib import Path

source = {"type": "prometheus", "uid": "settlements"}
colors = {
    "static": "#8D9EC2",
    "weekly": "#51D6C0",
    "triggered": "#FFB357",
    "floor": "#F2495C",
}


def dashboard(uid, title, rows):
    panels = []
    y = 0
    for row in rows:
        width = 24 // len(row)
        for i, (name, query, unit) in enumerate(row):
            bar = "increase(" in query
            targets = []
            for j, q in enumerate(query.split("|")):
                label = "{{policy}}" if "elec_" in q else name
                if "psi" in q:
                    label = "{{feature}}"
                if "threshold" in q:
                    label = "floor"
                if (
                    "{{" not in label
                    or "policy" not in q
                    and not any(
                        s in q
                        for s in [
                            "elec_rolling",
                            "elec_version",
                            "elec_up",
                            "elec_accuracy",
                            "elec_pending",
                            "elec_delay",
                            "elec_confidence",
                            "elec_attempts",
                            "elec_promotions",
                            "elec_joined",
                            "elec_predictions",
                        ]
                    )
                ):
                    label = "floor" if "threshold" in q else name
                targets.append(
                    dict(
                        expr=q, legendFormat=label, refId=chr(65 + j), datasource=source
                    )
                )
            defaults = dict(
                unit=unit,
                custom=dict(
                    drawStyle="bars" if bar else "line",
                    lineWidth=2,
                    fillOpacity=70 if bar else 9,
                    spanNulls=False,
                    showPoints="never",
                ),
            )
            overrides = [
                dict(
                    matcher=dict(id="byName", options=k),
                    properties=[
                        dict(id="color", value=dict(mode="fixed", fixedColor=v))
                    ],
                )
                for k, v in colors.items()
            ]
            panels.append(
                dict(
                    id=len(panels) + 1,
                    title=name,
                    type="timeseries",
                    datasource=source,
                    targets=targets,
                    gridPos=dict(x=i * width, y=y, w=width, h=8),
                    fieldConfig=dict(defaults=defaults, overrides=overrides),
                    options=dict(
                        legend=dict(
                            showLegend=True,
                            displayMode="list",
                            placement="bottom",
                            calcs=["lastNotNull"],
                        ),
                        tooltip=dict(mode="multi", sort="desc"),
                    ),
                )
            )
        y += 8
    data = dict(
        uid=uid,
        title=title,
        schemaVersion=39,
        version=1,
        refresh="2s",
        timezone="browser",
        time={"from": "now-3m", "to": "now"},
        panels=panels,
        tags=["Elec2"],
        links=[
            dict(type="dashboards", tags=["Elec2"], includeVars=True, keepTime=True)
        ],
    )
    Path(__file__).with_name("dashboards").mkdir(exist_ok=True)
    (Path(__file__).with_name("dashboards") / (uid + ".json")).write_text(
        json.dumps(data, indent=2), encoding="utf8"
    )


dashboard(
    "live",
    "Elec2  /  Model performance and retraining",
    [
        [
            (
                "Rolling accuracy  ·  joined labels",
                "elec_rolling|max(elec_threshold)",
                "percentunit",
            ),
            ("Cumulative accuracy", "elec_accuracy", "percentunit"),
        ],
        [
            (
                "Refits in the last 5 seconds",
                "increase(elec_attempts_total[5s])",
                "short",
            ),
            ("Registered champion version", "elec_version", "short"),
        ],
        [
            ("PSI  ·  triggered policy", 'elec_psi{policy="triggered"}', "short"),
            ("Predicted UP  ·  last week", "elec_up_share", "percentunit"),
        ],
        [
            ("Cost  ·  retraining attempts", "elec_attempts_total", "short"),
            ("Promotions", "elec_promotions_total", "short"),
            ("Awaiting truth", "elec_pending", "short"),
        ],
        [
            ("PSI  ·  weekly", 'elec_psi{policy="weekly"}', "short"),
            ("PSI  ·  static", 'elec_psi{policy="static"}', "short"),
        ],
    ],
)
dashboard(
    "ops",
    "Elec2  /  Traffic and service health",
    [
        [
            ("API scrape health", 'up{job="electricity"}', "short"),
            ("Process CPU", "elec_cpu_percent", "percent"),
            ("Resident memory", "elec_rss_bytes", "bytes"),
        ],
        [
            (
                "Forecasts per second",
                "sum by(policy)(rate(elec_predictions_total[10s]))",
                "ops",
            ),
            ("HTTP failures per second", "rate(elec_errors_total[15s])", "ops"),
            (
                "p95 scoring",
                "histogram_quantile(0.95,sum by(le,policy)(rate(elec_inference_seconds_bucket[15s])))",
                "s",
            ),
        ],
        [
            ("Received outcomes", "elec_joined_total", "short"),
            ("Delay in settlements", "elec_delay", "short"),
            ("Confidence", "elec_confidence", "percentunit"),
        ],
    ],
)
