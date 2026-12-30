import unittest

from host.calculations import (
    absolute_humidity_g_m3, comfort_label, dew_point_c, heat_index_c,
)


class TestCalculations(unittest.TestCase):
    def test_dew_point_at_saturation_equals_temperature(self):
        self.assertAlmostEqual(dew_point_c(30.0, 100.0), 30.0, places=1)

    def test_dew_point_known_value(self):
        # 30C / 50% RH -> dew point about 18.4C (standard tables).
        self.assertAlmostEqual(dew_point_c(30.0, 50.0), 18.4, delta=0.3)

    def test_dew_point_rejects_zero_humidity(self):
        with self.assertRaises(ValueError):
            dew_point_c(30.0, 0.0)

    def test_heat_index_below_threshold_is_air_temp(self):
        self.assertEqual(heat_index_c(25.0, 80.0), 25.0)

    def test_heat_index_hot_humid_exceeds_air_temp(self):
        # 35C / 70% RH feels well above 45C by the NWS chart.
        self.assertGreater(heat_index_c(35.0, 70.0), 45.0)

    def test_absolute_humidity_positive_and_rises_with_humidity(self):
        low = absolute_humidity_g_m3(30.0, 30.0)
        high = absolute_humidity_g_m3(30.0, 90.0)
        self.assertGreater(low, 0)
        self.assertGreater(high, low)

    def test_comfort_labels(self):
        self.assertEqual(comfort_label(10.0, 50.0), "cold")
        self.assertEqual(comfort_label(24.0, 50.0), "comfortable")
        self.assertEqual(comfort_label(38.0, 75.0), "dangerous heat")


if __name__ == "__main__":
    unittest.main()
