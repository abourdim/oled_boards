// OledBase: the ESP32-C3 + LiPo base board.
//
//   OledBase base;
//   void setup() { base.begin(); ... }        // keeps the 5 V boost on
//
// The IP5306-I2C sits on its own two pins (GPIO6 / GPIO7), not on the screens'
// bus: without a battery it has no supply and would hold a shared bus down.
// It is slow and rarely used, so its bus is driven by hand here and the
// ESP32-C3's only I2C port stays free for the screens.
#pragma once
#include <Arduino.h>

class OledBase {
 public:
  static const uint8_t PIN_BATTERY = 0, PIN_KEY_A = 1, PIN_KEY_B = 3, PIN_PORT_3V3 = 4,
                       PIN_PORT_5V = 10, PIN_PM_SDA = 6, PIN_PM_SCL = 7, IP5306 = 0x75;

  // chargeAmps: at most this much from the charger, 0.05 to 2.1 A. Take half
  // your battery's capacity: 1.0 for 2000 mAh. Until this runs, and when the
  // board is charging switched off, the chip uses its own 2 A.
  bool begin(float chargeAmps = 1.0f) {
    pinMode(PIN_KEY_A, INPUT_PULLUP);
    pinMode(PIN_KEY_B, INPUT_PULLUP);
    release(PIN_PM_SDA);
    release(PIN_PM_SCL);
    int ctl = read(0x00);
    found_ = ctl >= 0;
    if (!found_) return false;
    write(0x00, ctl | 0x02);                     // bit 1: 5 V stays on at light load
    int dig = read(0x24);
    if (dig >= 0) {
      int steps = constrain((int)((chargeAmps - 0.05f) * 10 + 0.5f), 0, 20);
      write(0x24, (dig & 0xE0) | steps);         // 0.05 A + 0.1 A per step
    }
    return true;
  }
  bool found() const { return found_; }          // false: no battery, or the plain IP5306

  float volts() {                                // the divider halves the voltage
    uint32_t mv = 0;
    for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_BATTERY);
    return mv / 8 * 2 / 1000.0f;
  }
  int percent() {                                // rough: a LiPo's curve is flat
    static const float V[] = {3.30f, 3.60f, 3.70f, 3.75f, 3.79f, 3.83f, 3.87f, 3.92f, 3.97f, 4.05f, 4.18f};
    float v = volts();
    if (v <= V[0]) return 0;
    for (int i = 1; i <= 10; i++)
      if (v < V[i]) return (i - 1) * 10 + (int)(10 * (v - V[i - 1]) / (V[i] - V[i - 1]));
    return 100;
  }
  bool charging() { int r = read(0x70); return r >= 0 && (r & 0x08); }
  bool full() { int r = read(0x71); return r >= 0 && (r & 0x08); }
  bool keyA() { return digitalRead(PIN_KEY_A) == LOW; }
  bool keyB() { return digitalRead(PIN_KEY_B) == LOW; }

  int read(uint8_t reg) {                        // -1 = no answer
    start();
    bool ok = send(IP5306 << 1) && send(reg);
    start();
    ok = ok && send(IP5306 << 1 | 1);
    uint8_t v = 0;
    for (int i = 0; ok && i < 8; i++) v = v << 1 | clock(true);
    if (ok) clock(true);                         // one byte is enough: NACK
    stop();
    return ok ? v : -1;
  }
  bool write(uint8_t reg, uint8_t v) {
    start();
    bool ok = send(IP5306 << 1) && send(reg) && send(v);
    stop();
    return ok;
  }

 private:
  bool found_ = false;
  // open drain: low = drive, high = let the pull-up work
  void low(uint8_t p) { digitalWrite(p, LOW); pinMode(p, OUTPUT); }
  void release(uint8_t p) { pinMode(p, INPUT); }
  void pause() { delayMicroseconds(5); }         // under 100 kHz
  bool clock(bool bit) {
    bit ? release(PIN_PM_SDA) : low(PIN_PM_SDA);
    pause();
    release(PIN_PM_SCL);
    pause();
    bool in = digitalRead(PIN_PM_SDA);
    low(PIN_PM_SCL);
    return in;
  }
  void start() {
    release(PIN_PM_SDA); pause();
    release(PIN_PM_SCL); pause();
    low(PIN_PM_SDA); pause();
    low(PIN_PM_SCL);
  }
  void stop() {
    low(PIN_PM_SDA); pause();
    release(PIN_PM_SCL); pause();
    release(PIN_PM_SDA); pause();
  }
  bool send(uint8_t b) {                         // true = acknowledged
    for (int i = 7; i >= 0; i--) clock(b >> i & 1);
    return !clock(true);
  }
};
