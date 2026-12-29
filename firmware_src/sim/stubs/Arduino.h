// Arduino stand-in for the PC simulator.
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdarg>
#include <algorithm>
#include "sim.h"
#include "Print.h"
#define ARDUINO 100
class __FlashStringHelper;
#define F(s) (reinterpret_cast<const __FlashStringHelper *>(s))
#define strlen_P strlen
#define radians(deg) ((deg) * PI / 180.0)
class String {
 public:
  String(const char *s = "") : s_(s) {}
  const char *c_str() const { return s_; }
  unsigned length() const { return strlen(s_); }
 private:
  const char *s_;
};
using std::min;
using std::max;
typedef uint8_t byte;
typedef bool boolean;
#ifndef PI
#define PI 3.1415926535897932384626433832795
#endif
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
#define PROGMEM
inline unsigned long millis() { return sim::now_us / 1000; }
inline unsigned long micros() { return (unsigned long)sim::now_us; }
inline void delay(unsigned long ms) { sim::now_us += ms * 1000ULL; }
long random(long n);
long random(long a, long b);
void randomSeed(unsigned long s);
uint32_t esp_random();
float temperatureRead();
struct EspClass { uint32_t getFreeHeap(); };
extern EspClass ESP;
class HardwareSerial : public Print {
 public:
  void begin(unsigned long) {}
  size_t write(uint8_t c) override;
 private:
  char line_[256];
  int n_ = 0;
};
extern HardwareSerial Serial;
