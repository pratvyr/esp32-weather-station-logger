"""Derived weather quantities from raw temp/humidity/pressure.

Formulas are the standard textbook ones:
- Dew point: Magnus approximation (a=17.27, b=237.7 C).
- Heat index: Rothfusz regression used by the US NWS, valid roughly
  above 27 C; below that it just returns the air temperature.
- Absolute humidity from the ideal-gas relation for water vapour.
"""

import math


def dew_point_c(temp_c: float, humidity_pct: float) -> float:
    if not 0 < humidity_pct <= 100:
        raise ValueError("humidity_pct must be in (0, 100]")
    a, b = 17.27, 237.7
    alpha = (a * temp_c) / (b + temp_c) + math.log(humidity_pct / 100.0)
    return (b * alpha) / (a - alpha)


def heat_index_c(temp_c: float, humidity_pct: float) -> float:
    if not 0 <= humidity_pct <= 100:
        raise ValueError("humidity_pct must be in [0, 100]")
    if temp_c < 27.0:
        return temp_c
    t = temp_c * 9.0 / 5.0 + 32.0  # regression is in Fahrenheit
    r = humidity_pct
    hi = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * r
        - 0.22475541 * t * r
        - 0.00683783 * t * t
        - 0.05481717 * r * r
        + 0.00122874 * t * t * r
        + 0.00085282 * t * r * r
        - 0.00000199 * t * t * r * r
    )
    return (hi - 32.0) * 5.0 / 9.0


def absolute_humidity_g_m3(temp_c: float, humidity_pct: float) -> float:
    if not 0 <= humidity_pct <= 100:
        raise ValueError("humidity_pct must be in [0, 100]")
    # Saturation vapour pressure (hPa), Magnus form.
    svp = 6.112 * math.exp((17.67 * temp_c) / (temp_c + 243.5))
    vapour_pressure = svp * humidity_pct / 100.0
    return 216.7 * vapour_pressure / (temp_c + 273.15)


def comfort_label(temp_c: float, humidity_pct: float) -> str:
    """Rough Delhi-room comfort call. Subjective, but useful for alerts."""
    hi = heat_index_c(temp_c, humidity_pct)
    if temp_c < 18:
        return "cold"
    if hi < 27:
        return "comfortable"
    if hi < 32:
        return "warm"
    if hi < 41:
        return "hot - take care"
    return "dangerous heat"
