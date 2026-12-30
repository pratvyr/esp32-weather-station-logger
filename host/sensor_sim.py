"""A fake BME280 so the host side can be developed without hardware.

Random-walk around a starting point, seeded so runs are reproducible.
This is NOT a weather model -- it just produces plausible, slowly
drifting numbers in the same format the firmware emits.
"""

import random

from .protocol import Reading, format_reading


class SimulatedSensor:
    def __init__(self, seed=42, temp_c=31.0, humidity_pct=55.0,
                 pressure_hpa=1006.0, battery_v=4.05, interval_ms=2000):
        self._rng = random.Random(seed)
        self.temp_c = temp_c
        self.humidity_pct = humidity_pct
        self.pressure_hpa = pressure_hpa
        self.battery_v = battery_v
        self.interval_ms = interval_ms
        self.seq = 0

    def next_reading(self) -> Reading:
        rng = self._rng
        # Small steps; humidity moves opposite-ish to temperature.
        self.temp_c += rng.uniform(-0.15, 0.18)
        self.humidity_pct += rng.uniform(-0.8, 0.7) - (self.temp_c - 31.0) * 0.02
        self.pressure_hpa += rng.uniform(-0.25, 0.25)
        self.battery_v = max(3.3, self.battery_v - rng.uniform(0.0, 0.002))
        self.humidity_pct = min(98.0, max(5.0, self.humidity_pct))
        self.seq += 1
        return Reading(
            seq=self.seq,
            uptime_ms=self.seq * self.interval_ms,
            temp_c=round(self.temp_c, 2),
            humidity_pct=round(self.humidity_pct, 1),
            pressure_hpa=round(self.pressure_hpa, 1),
            battery_v=round(self.battery_v, 2),
        )

    def lines(self, count):
        """Yield protocol lines exactly as the firmware would print."""
        for _ in range(count):
            yield format_reading(self.next_reading())
