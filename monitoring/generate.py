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
                if q == "max(elec_threshold)":
                    label = "floor"
                if q in {
                    "elec_cpu_percent",
                    "elec_rss_bytes",
                    "rate(elec_errors_total[15s])",
                }:
                    label = name
                targets.append(
                    {
                        "expr": q,
                        "legendFormat": label,
                        "refId": chr(65 + j),
                        "datasource": source,
                    }
                )
            defaults = {
                "unit": unit,
                "custom": {
                    "drawStyle": "bars" if bar else "line",
                    "lineWidth": 2,
                    "fillOpacity": 70 if bar else 9,
                    "spanNulls": False,
                    "showPoints": "never",
                },
            }
            overrides = [
                {
                    "matcher": {"id": "byName", "options": k},
                    "properties": [
                        {"id": "color", "value": {"mode": "fixed", "fixedColor": v}}
                    ],
                }
                for k, v in colors.items()
            ]
            panels.append(
                {
                    "id": len(panels) + 1,
                    "title": name,
                    "type": "timeseries",
                    "datasource": source,
                    "targets": targets,
                    "gridPos": {"x": i * width, "y": y, "w": width, "h": 8},
                    "fieldConfig": {"defaults": defaults, "overrides": overrides},
                    "options": {
                        "legend": {
                            "showLegend": True,
                            "displayMode": "list",
                            "placement": "bottom",
                            "calcs": ["lastNotNull"],
                        },
                        "tooltip": {"mode": "multi", "sort": "desc"},
                    },
                }
            )
        y += 8
    data = {
        "uid": uid,
        "title": title,
        "schemaVersion": 39,
        "version": 1,
        "refresh": "2s",
        "timezone": "browser",
        "time": {"from": "now-3m", "to": "now"},
        "panels": panels,
        "tags": ["Elec2"],
        "links": [
            {
                "type": "dashboards",
                "tags": ["Elec2"],
                "includeVars": True,
                "keepTime": True,
            }
        ],
    }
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

# The replay policies can be one request apart at scrape time.
# Final values are comparable after the simulator drains all three queues.
gain = '(elec_accuracy - scalar(elec_accuracy{policy="static"}))'
dashboard(
    "cost",
    "Elec2  /  Accuracy and training cost",
    [
        [
            ("Accuracy gain over static", gain, "percentunit"),
            (
                "Additional correct calls per retraining attempt",
                f"{gain} * elec_joined_total / (elec_attempts_total > 0)",
                "short",
            ),
        ],
        [
            ("Retraining attempts", "elec_attempts_total", "short"),
            (
                "Candidates rejected",
                "elec_attempts_total - elec_promotions_total",
                "short",
            ),
            ("Promotions", "elec_promotions_total", "short"),
        ],
        [
            (
                "Recovery  ·  rolling accuracy minus floor",
                "elec_rolling - elec_threshold",
                "percentunit",
            ),
            (
                "Errors to date",
                "round((1 - elec_accuracy) * elec_joined_total)",
                "short",
            ),
        ],
    ],
)
