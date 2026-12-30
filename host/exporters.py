"""CSV/JSON export, with derived quantities added per reading."""

import csv
import io
import json

from .calculations import absolute_humidity_g_m3, dew_point_c, heat_index_c

_FIELDS = [
    "seq", "uptime_ms", "temp_c", "humidity_pct", "pressure_hpa",
    "battery_v", "dew_point_c", "heat_index_c", "absolute_humidity_g_m3",
]


def enrich(reading):
    row = reading.to_dict()
    row["dew_point_c"] = round(dew_point_c(reading.temp_c, reading.humidity_pct), 2)
    row["heat_index_c"] = round(heat_index_c(reading.temp_c, reading.humidity_pct), 2)
    row["absolute_humidity_g_m3"] = round(
        absolute_humidity_g_m3(reading.temp_c, reading.humidity_pct), 2
    )
    return row


def to_csv(readings) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_FIELDS)
    writer.writeheader()
    for reading in readings:
        writer.writerow(enrich(reading))
    return buffer.getvalue()


def to_json(readings) -> str:
    return json.dumps([enrich(r) for r in readings], indent=2)


def write_export(readings, path):
    """Format is picked from the file extension (.csv or .json)."""
    path = str(path)
    if path.endswith(".csv"):
        text = to_csv(readings)
    elif path.endswith(".json"):
        text = to_json(readings)
    else:
        raise ValueError(f"unsupported export extension: {path} (use .csv or .json)")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return path
