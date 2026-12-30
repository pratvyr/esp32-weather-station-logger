import json
import os
import tempfile
import unittest

from host.exporters import to_csv, to_json, write_export
from host.protocol import Reading
from host.sensor_sim import SimulatedSensor
from host.trends import alerts, summarise


def make(seq, temp=30.0, hum=50.0, press=1005.0, batt=4.0):
    return Reading(seq=seq, uptime_ms=seq * 3_600_000, temp_c=temp,
                   humidity_pct=hum, pressure_hpa=press, battery_v=batt)


class TestTrends(unittest.TestCase):
    def test_rising_temperature_trend(self):
        readings = [make(i, temp=28.0 + i) for i in range(1, 6)]
        self.assertEqual(summarise(readings)["temp_c"]["trend"], "rising")

    def test_steady_pressure_trend(self):
        readings = [make(i, press=1005.0) for i in range(1, 6)]
        self.assertEqual(summarise(readings)["pressure_hpa"]["trend"], "steady")

    def test_summarise_empty_raises(self):
        with self.assertRaises(ValueError):
            summarise([])

    def test_alerts_battery_and_pressure_drop(self):
        readings = [make(1, press=1010.0), make(2, press=1005.0, batt=3.4)]
        found = alerts(readings)
        self.assertTrue(any("battery" in a for a in found))
        self.assertTrue(any("pressure dropped" in a for a in found))

    def test_alerts_sequence_gap(self):
        readings = [make(1), make(3)]
        self.assertTrue(any("missing" in a for a in alerts(readings)))

    def test_no_alerts_when_all_fine(self):
        readings = [make(1), make(2)]
        self.assertEqual(alerts(readings), [])


class TestExportAndSim(unittest.TestCase):
    def test_csv_has_header_and_rows(self):
        text = to_csv([make(1), make(2)])
        lines = text.strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("dew_point_c", lines[0])

    def test_json_round_trip(self):
        rows = json.loads(to_json([make(1)]))
        self.assertEqual(rows[0]["seq"], 1)
        self.assertIn("heat_index_c", rows[0])

    def test_write_export_rejects_unknown_extension(self):
        with self.assertRaises(ValueError):
            write_export([make(1)], "out.txt")

    def test_write_export_csv_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.csv")
            write_export([make(1)], path)
            with open(path, encoding="utf-8") as handle:
                self.assertIn("seq", handle.readline())

    def test_simulator_is_deterministic_with_seed(self):
        first = list(SimulatedSensor(seed=7).lines(5))
        second = list(SimulatedSensor(seed=7).lines(5))
        self.assertEqual(first, second)

    def test_simulator_lines_parse_cleanly(self):
        from host.protocol import parse_stream
        readings, errors = parse_stream(SimulatedSensor(seed=1).lines(50))
        self.assertEqual(len(readings), 50)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
