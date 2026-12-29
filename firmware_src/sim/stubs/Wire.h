// I2C stand-in: the switches and screens always answer; the PCF8574 (0x20)
// answers only when sim::keys_present, and reads sim::keys_down (0 = pressed).
#pragma once
#include "Arduino.h"
class TwoWire {
 public:
  bool begin(int = -1, int = -1, uint32_t = 0) { return true; }
  void setClock(uint32_t) {}
  void beginTransmission(uint8_t a) { addr_ = a; }
  size_t write(uint8_t) { return 1; }
  uint8_t endTransmission(bool = true) { return (addr_ == 0x20 && !sim::keys_present) ? 2 : 0; }
  uint8_t requestFrom(uint8_t a, uint8_t n) { return (a == 0x20 && sim::keys_present) ? n : 0; }
  int read() { return (~sim::keys_down) & 0xFF; }
 private:
  uint8_t addr_ = 0;
};
extern TwoWire Wire;
