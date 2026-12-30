# Report — ESP32 Weather Station Logger

Date: 2026-12-30
Author: Prat (2nd-year BTech ECE, DTU)

## Objective

Build both halves of a small weather station — ESP32 firmware reading
a BME280 over I2C, and host software that logs and interprets the
readings — with a defined protocol between them instead of ad-hoc
serial prints.

## How it works

- The firmware samples temperature, humidity and pressure every 2 s,
  reads battery voltage through a divider on GPIO34, and prints one
  `WX,...*XX` line per reading with an XOR checksum.
- `host/protocol.py` parses and validates those lines: checksum,
  field count, numeric types, and plausible sensor ranges. Bad lines
  are collected as errors, not fatal.
- `host/calculations.py` derives dew point (Magnus approximation),
  heat index (Rothfusz regression, air temperature below 27 C),
  absolute humidity, and a rough comfort label.
- `host/trends.py` fits a least-squares slope per field and raises
  alerts for high heat index, low battery, pressure drop, and
  sequence gaps (dropped serial lines).
- `host/sensor_sim.py` is a seeded random-walk fake sensor emitting
  the exact protocol, so everything above is testable without
  hardware. Exports go to CSV or JSON with derived columns added.

## Tests actually run

`python -m unittest discover -s tests` — **27 tests, all passing**
(Python 3.12). Coverage: protocol round-trip, checksum tampering,
out-of-range and non-numeric rejection, stream error collection;
dew point at saturation and against a known table value (30 C/50% ->
~18.4 C), heat index behaviour, comfort labels; trend direction,
each alert type, CSV/JSON export, simulator determinism and that 50
simulated lines parse cleanly.

CLI verified by hand: `simulate --count 30` and
`parse examples/sample_readings.txt --export` both produce the output
shown in the README.

## Honest limitations

- **Firmware is not hardware-validated.** It has not been flashed;
  BME280 address (0x76 vs 0x77), wiring, and the battery divider
  ratio are assumptions to confirm on the bench.
- The simulator is a random walk, not a weather model. Trend slopes
  are extrapolated per hour, so over a 60-second simulated window the
  rising/falling labels are noisy — they make more sense over hours
  of real logging.
- No live serial reader yet (that needs `pyserial`, deliberately kept
  out to stay stdlib-only); input is simulated lines or a text file.
- Heat index and comfort labels are approximations, not medical
  guidance.

## Next steps

1. Flash the sketch, validate readings against a reference sensor.
2. Add a `pyserial` live mode behind an optional dependency.
3. Log to SD card on-device so data survives host disconnects.
4. Plot a day of real data and sanity-check the trend thresholds.
