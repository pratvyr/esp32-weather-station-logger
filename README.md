# ESP32 Weather Station Logger

A small weather station split in two halves: an ESP32 + BME280 sketch
that prints readings over serial, and Python host code that parses
them, works out dew point / heat index, watches trends, raises simple
alerts, and exports CSV/JSON.

I'm a 2nd-year ECE student at DTU and wanted a project where the
firmware and the host side actually have to agree on something — so
they share a tiny checksummed line protocol:

```
WX,<seq>,<uptime_ms>,<temp_c>,<humidity_pct>,<pressure_hpa>,<battery_v>*<XX>
```

`<XX>` is an XOR checksum of everything before the `*`. Garbled serial
lines get rejected instead of quietly corrupting the log.

**Honest status:** the host side is tested and runs today against a
simulated sensor. The firmware in `firmware/` is written but **not yet
flashed or validated on real hardware** — pin choices and the battery
divider ratio still need bench confirmation.

## Layout

- `firmware/esp32_weather_station.ino` — ESP32 sketch (Adafruit BME280
  library, I2C on GPIO21/22, battery sense on GPIO34)
- `host/protocol.py` — parser/validator for the WX line protocol
- `host/calculations.py` — dew point (Magnus), heat index (Rothfusz),
  absolute humidity, comfort label
- `host/sensor_sim.py` — seeded fake sensor so the host code can be
  developed without hardware
- `host/trends.py` — per-field trend + threshold alerts
- `host/exporters.py` — CSV/JSON export with derived quantities
- `host/cli.py` — command line entry point
- `examples/sample_readings.txt` — 20 simulated protocol lines

## Run it

Python 3.10+, standard library only.

```bash
python -m host.cli simulate --count 30
python -m host.cli simulate --count 30 --raw --export out.csv
python -m host.cli parse examples/sample_readings.txt --export out.json
python -m unittest discover -s tests
```

Sample output from an actual run (simulated sensor, seed 42):

```
$ python -m host.cli simulate --count 30
Readings: 30
Latest: 31.8C, 52% RH, 1005.8 hPa, battery 4.02V
Dew point 20.7C, feels like 34.5C (hot - take care)
  temp_c: avg 31.55 (min 30.92, max 32.09, rising)
  humidity_pct: avg 52.9 (min 51.3, max 54.4, falling)
  pressure_hpa: avg 1005.8 (min 1005.3, max 1006.2, falling)
```

And the raw lines look like:

```
WX,1,2000,31.06,54.2,1005.9,4.05*07
WX,2,4000,31.15,54.4,1006.1,4.05*0D
WX,3,6000,31.14,53.7,1005.9,4.05*00
```

## Next steps

Flash the sketch on a real ESP32 + BME280, compare against a known
thermometer, then add SD-card logging on the firmware side and a live
serial reader (`pyserial`) on the host side.
