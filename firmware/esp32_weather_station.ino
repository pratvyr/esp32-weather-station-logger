/*
 * ESP32 + BME280 weather station logger (firmware side)
 *
 * Reads temperature / humidity / pressure over I2C and prints one
 * checksummed line per reading on Serial, in the WX protocol that
 * host/protocol.py parses:
 *
 *   WX,<seq>,<uptime_ms>,<temp_c>,<humidity_pct>,<pressure_hpa>,<battery_v>*<XX>
 *
 * Wiring (typical ESP32 dev board):
 *   BME280 VIN -> 3V3, GND -> GND, SDA -> GPIO21, SCL -> GPIO22
 *   Battery sense: voltage divider into GPIO34 (optional)
 *
 * Needs the Adafruit BME280 + Adafruit Unified Sensor libraries.
 *
 * NOTE: written and reviewed on the host side only -- NOT yet flashed
 * or validated on real hardware. Treat pin choices and the battery
 * divider ratio as things to confirm on the bench.
 */

#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>

static Adafruit_BME280 bme;

static const uint32_t SAMPLE_INTERVAL_MS = 2000;
static const int BATTERY_PIN = 34;
// Divider: 100k / 100k, so ADC sees half the battery voltage.
static const float BATTERY_DIVIDER = 2.0f;
static const float ADC_REF_V = 3.3f;

static uint32_t seq = 0;
static uint32_t lastSampleMs = 0;

static uint8_t xorChecksum(const char *text) {
  uint8_t value = 0;
  while (*text) {
    value ^= (uint8_t)(*text++);
  }
  return value;
}

static float readBatteryVolts() {
  int raw = analogRead(BATTERY_PIN);          // 12-bit, 0..4095
  float pinVolts = (raw / 4095.0f) * ADC_REF_V;
  return pinVolts * BATTERY_DIVIDER;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  // 0x76 is the common address; some modules strap it to 0x77.
  if (!bme.begin(0x76)) {
    Serial.println("ERR,bme280 not found - check wiring/address");
    while (true) {
      delay(1000);
    }
  }
  // Indoor monitoring preset: 1x oversampling, filter off, standby 0.5ms.
  bme.setSampling(Adafruit_BME280::MODE_NORMAL,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::FILTER_OFF,
                  Adafruit_BME280::STANDBY_MS_0_5);
}

void loop() {
  uint32_t now = millis();
  if (now - lastSampleMs < SAMPLE_INTERVAL_MS) {
    return;
  }
  lastSampleMs = now;
  seq++;

  float tempC = bme.readTemperature();
  float humidity = bme.readHumidity();
  float pressureHpa = bme.readPressure() / 100.0f;
  float batteryV = readBatteryVolts();

  char payload[96];
  snprintf(payload, sizeof(payload), "WX,%lu,%lu,%.2f,%.1f,%.1f,%.2f",
           (unsigned long)seq, (unsigned long)now,
           tempC, humidity, pressureHpa, batteryV);
  Serial.printf("%s*%02X\n", payload, xorChecksum(payload));
}
