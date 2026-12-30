"""Serial line protocol between the ESP32 firmware and this host code.

One reading per line:

    WX,<seq>,<uptime_ms>,<temp_c>,<humidity_pct>,<pressure_hpa>,<battery_v>*<XX>

<XX> is a two-digit hex XOR checksum of everything before the '*'.
I added the checksum after getting garbled lines over a long USB cable
in an earlier project -- cheap insurance, easy to check on both sides.
"""

from dataclasses import dataclass


class ProtocolError(ValueError):
    """Raised when a line does not follow the WX protocol."""


@dataclass(frozen=True)
class Reading:
    seq: int
    uptime_ms: int
    temp_c: float
    humidity_pct: float
    pressure_hpa: float
    battery_v: float

    def to_dict(self):
        return {
            "seq": self.seq,
            "uptime_ms": self.uptime_ms,
            "temp_c": self.temp_c,
            "humidity_pct": self.humidity_pct,
            "pressure_hpa": self.pressure_hpa,
            "battery_v": self.battery_v,
        }


def checksum(payload: str) -> str:
    value = 0
    for ch in payload:
        value ^= ord(ch)
    return f"{value:02X}"


def format_reading(reading: Reading) -> str:
    payload = (
        f"WX,{reading.seq},{reading.uptime_ms},{reading.temp_c:.2f},"
        f"{reading.humidity_pct:.1f},{reading.pressure_hpa:.1f},"
        f"{reading.battery_v:.2f}"
    )
    return f"{payload}*{checksum(payload)}"


# Plausible ranges for a BME280 on a desk in Delhi. Anything outside is
# almost certainly a wiring/sensor glitch, not weather.
_RANGES = {
    "temp_c": (-40.0, 85.0),
    "humidity_pct": (0.0, 100.0),
    "pressure_hpa": (300.0, 1100.0),
    "battery_v": (2.5, 5.5),
}


def parse_line(line: str) -> Reading:
    line = line.strip()
    if not line:
        raise ProtocolError("empty line")
    if "*" not in line:
        raise ProtocolError(f"missing checksum separator: {line!r}")
    payload, _, given = line.rpartition("*")
    expected = checksum(payload)
    if given.upper() != expected:
        raise ProtocolError(
            f"checksum mismatch: got {given!r}, expected {expected!r}"
        )
    parts = payload.split(",")
    if len(parts) != 7 or parts[0] != "WX":
        raise ProtocolError(f"expected 7 WX fields, got {len(parts)}: {line!r}")
    try:
        reading = Reading(
            seq=int(parts[1]),
            uptime_ms=int(parts[2]),
            temp_c=float(parts[3]),
            humidity_pct=float(parts[4]),
            pressure_hpa=float(parts[5]),
            battery_v=float(parts[6]),
        )
    except ValueError as exc:
        raise ProtocolError(f"non-numeric field in {line!r}") from exc
    if reading.seq < 0 or reading.uptime_ms < 0:
        raise ProtocolError("seq and uptime_ms must be non-negative")
    for field, (low, high) in _RANGES.items():
        value = getattr(reading, field)
        if not low <= value <= high:
            raise ProtocolError(f"{field}={value} outside [{low}, {high}]")
    return reading


def parse_stream(lines):
    """Parse many lines, returning (readings, errors) instead of dying
    on the first bad line -- serial streams always have a few."""
    readings, errors = [], []
    for lineno, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            readings.append(parse_line(line))
        except ProtocolError as exc:
            errors.append((lineno, str(exc)))
    return readings, errors
