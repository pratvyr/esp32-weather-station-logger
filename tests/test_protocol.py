import unittest

from host.protocol import (
    ProtocolError, Reading, checksum, format_reading, parse_line, parse_stream,
)


class TestProtocol(unittest.TestCase):
    def test_round_trip(self):
        original = Reading(seq=7, uptime_ms=14000, temp_c=31.25,
                           humidity_pct=54.0, pressure_hpa=1006.3, battery_v=4.01)
        self.assertEqual(parse_line(format_reading(original)), original)

    def test_checksum_is_two_hex_digits(self):
        self.assertRegex(checksum("WX,1,2,3"), r"^[0-9A-F]{2}$")

    def test_bad_checksum_rejected(self):
        line = format_reading(Reading(1, 2000, 30.0, 50.0, 1000.0, 4.0))
        tampered = line[:-2] + ("00" if not line.endswith("00") else "FF")
        with self.assertRaises(ProtocolError):
            parse_line(tampered)

    def test_missing_checksum_rejected(self):
        with self.assertRaises(ProtocolError):
            parse_line("WX,1,2000,30.0,50.0,1000.0,4.0")

    def test_wrong_field_count_rejected(self):
        payload = "WX,1,2000,30.0"
        with self.assertRaises(ProtocolError):
            parse_line(f"{payload}*{checksum(payload)}")

    def test_out_of_range_humidity_rejected(self):
        payload = "WX,1,2000,30.0,140.0,1000.0,4.0"
        with self.assertRaises(ProtocolError):
            parse_line(f"{payload}*{checksum(payload)}")

    def test_non_numeric_rejected(self):
        payload = "WX,1,2000,hot,50.0,1000.0,4.0"
        with self.assertRaises(ProtocolError):
            parse_line(f"{payload}*{checksum(payload)}")

    def test_stream_collects_errors_and_keeps_good_lines(self):
        good = format_reading(Reading(1, 2000, 30.0, 50.0, 1000.0, 4.0))
        readings, errors = parse_stream([good, "garbage", "", good])
        self.assertEqual(len(readings), 2)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0][0], 2)


if __name__ == "__main__":
    unittest.main()
