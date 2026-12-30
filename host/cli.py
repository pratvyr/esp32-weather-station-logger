"""Command line entry point.

Examples:
    python -m host.cli simulate --count 30
    python -m host.cli simulate --count 30 --export out.csv
    python -m host.cli parse examples/sample_readings.txt
"""

import argparse
import sys

from .calculations import comfort_label, dew_point_c, heat_index_c
from .exporters import write_export
from .protocol import parse_stream
from .sensor_sim import SimulatedSensor
from .trends import alerts, summarise


def _report(readings, errors):
    for lineno, message in errors:
        print(f"  ! line {lineno} skipped: {message}", file=sys.stderr)
    if not readings:
        print("No valid readings.")
        return 1
    latest = readings[-1]
    print(f"Readings: {len(readings)}")
    print(
        f"Latest: {latest.temp_c:.1f}C, {latest.humidity_pct:.0f}% RH, "
        f"{latest.pressure_hpa:.1f} hPa, battery {latest.battery_v:.2f}V"
    )
    print(
        f"Dew point {dew_point_c(latest.temp_c, latest.humidity_pct):.1f}C, "
        f"feels like {heat_index_c(latest.temp_c, latest.humidity_pct):.1f}C "
        f"({comfort_label(latest.temp_c, latest.humidity_pct)})"
    )
    summary = summarise(readings)
    for field, stats in summary.items():
        if isinstance(stats, dict):
            print(
                f"  {field}: avg {stats['avg']} "
                f"(min {stats['min']}, max {stats['max']}, {stats['trend']})"
            )
    for alert in alerts(readings):
        print(f"ALERT: {alert}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="weather-logger")
    sub = parser.add_subparsers(dest="command", required=True)

    sim = sub.add_parser("simulate", help="run against the simulated sensor")
    sim.add_argument("--count", type=int, default=30)
    sim.add_argument("--seed", type=int, default=42)
    sim.add_argument("--export", help="write .csv or .json export to this path")
    sim.add_argument("--raw", action="store_true",
                     help="also print the raw protocol lines")

    parse = sub.add_parser("parse", help="parse a file of WX protocol lines")
    parse.add_argument("path")
    parse.add_argument("--export", help="write .csv or .json export to this path")

    args = parser.parse_args(argv)

    if args.command == "simulate":
        if args.count <= 0:
            parser.error("--count must be positive")
        sensor = SimulatedSensor(seed=args.seed)
        lines = list(sensor.lines(args.count))
        if args.raw:
            print("\n".join(lines))
        readings, errors = parse_stream(lines)
    else:
        try:
            with open(args.path, encoding="utf-8") as handle:
                readings, errors = parse_stream(handle)
        except OSError as exc:
            print(f"cannot read {args.path}: {exc}", file=sys.stderr)
            return 2

    status = _report(readings, errors)
    if status == 0 and getattr(args, "export", None):
        try:
            write_export(readings, args.export)
        except (ValueError, OSError) as exc:
            print(f"export failed: {exc}", file=sys.stderr)
            return 2
        print(f"Exported {len(readings)} readings to {args.export}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
