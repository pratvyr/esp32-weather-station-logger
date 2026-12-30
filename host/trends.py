"""Trend detection and simple threshold alerts over a window of readings."""

from .calculations import heat_index_c


def _slope_per_hour(readings, field):
    """Least-squares slope of `field` against uptime, per hour."""
    if len(readings) < 2:
        return 0.0
    xs = [r.uptime_ms / 3_600_000.0 for r in readings]
    ys = [getattr(r, field) for r in readings]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom


def trend_label(slope, rising_above, falling_below=None):
    if falling_below is None:
        falling_below = -rising_above
    if slope > rising_above:
        return "rising"
    if slope < falling_below:
        return "falling"
    return "steady"


def summarise(readings):
    if not readings:
        raise ValueError("no readings to summarise")
    temps = [r.temp_c for r in readings]
    hums = [r.humidity_pct for r in readings]
    press = [r.pressure_hpa for r in readings]
    return {
        "count": len(readings),
        "temp_c": {"min": min(temps), "max": max(temps),
                   "avg": round(sum(temps) / len(temps), 2),
                   "trend": trend_label(_slope_per_hour(readings, "temp_c"), 0.5)},
        "humidity_pct": {"min": min(hums), "max": max(hums),
                         "avg": round(sum(hums) / len(hums), 1),
                         "trend": trend_label(_slope_per_hour(readings, "humidity_pct"), 3.0)},
        "pressure_hpa": {"min": min(press), "max": max(press),
                         "avg": round(sum(press) / len(press), 1),
                         "trend": trend_label(_slope_per_hour(readings, "pressure_hpa"), 1.0)},
    }


def alerts(readings, heat_index_limit=41.0, battery_low=3.5,
           pressure_drop_hpa=3.0):
    """Return a list of human-readable alert strings (possibly empty)."""
    found = []
    if not readings:
        return found
    latest = readings[-1]
    hi = heat_index_c(latest.temp_c, latest.humidity_pct)
    if hi >= heat_index_limit:
        found.append(
            f"heat index {hi:.1f}C is at/above {heat_index_limit:.0f}C - stay hydrated"
        )
    if latest.battery_v <= battery_low:
        found.append(f"battery low: {latest.battery_v:.2f}V")
    if len(readings) >= 2:
        drop = readings[0].pressure_hpa - latest.pressure_hpa
        if drop >= pressure_drop_hpa:
            found.append(
                f"pressure dropped {drop:.1f} hPa over the window - weather may turn"
            )
    # Sequence gaps mean dropped serial lines.
    seqs = [r.seq for r in readings]
    missing = (seqs[-1] - seqs[0] + 1) - len(set(seqs))
    if missing > 0:
        found.append(f"{missing} reading(s) missing from sequence")
    return found
