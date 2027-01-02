// OledBoards: many 0.96" 128x64 SSD1306 screens (all at 0x3C) on ONE I2C bus,
// through NXP PCA9546A I2C switches (0x70, 0x72). Shared by every demo.
//
// Open a channel by writing one byte to the switch: ch0 = 0x01 ... ch3 = 0x08,
// none = 0x00. Only one screen may be connected at a time, so select() closes
// the other switch first.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#ifndef PIN_SDA
#define PIN_SDA 8           // richa ESP32-C3 boards: SDA GPIO8, SCL GPIO9
#endif
#ifndef PIN_SCL
#define PIN_SCL 9
#endif
#ifndef I2C_HZ
#define I2C_HZ 400000       // the PCA9546A and the SSD1306 are rated for 400 kHz
#endif

struct Screen {
  uint8_t mux;              // switch address, 0x70 or 0x72
  uint8_t ch;               // channel 0..3
  bool flip;                // mounted upside down (big display, bottom row)
  const char *name;
};

class OledBoard {
 public:
  OledBoard(const Screen *list, uint8_t n) : list_(list), n_(n) {}

  // Starts the bus and every screen. Prints a report on the serial monitor.
  // Returns how many screens answered.
  uint8_t begin();

  Adafruit_SSD1306 &operator[](uint8_t i) { return *oled_[i]; }
  uint8_t count() const { return n_; }
  bool ok(uint8_t i) const { return ok_[i]; }

  void select(uint8_t i);           // connect screen i (and only it)
  void show(uint8_t i);             // send screen i's picture
  void showAll();
  void clearAll();

  // Copy a 128x64 window of a big canvas (top-left x0, y0) into screen i.
  void blit(GFXcanvas1 &c, uint8_t i, int16_t x0, int16_t y0);

  // Keys on a PCF8574 at 0x20 (P0..P3 to GND). Bit i = key i.
  bool hasKeys();
  uint8_t keys();                   // held now
  uint8_t pressed();                // pressed since the last call

  // Bus statistics: screens sent per second (updated every second).
  float fps() const { return fps_; }

 private:
  const Screen *list_;
  uint8_t n_;
  Adafruit_SSD1306 *oled_[8] = {};
  bool ok_[8] = {};
  int8_t open_ = -1;                // screen whose channel is open
  uint8_t lastKeys_ = 0;
  uint32_t frames_ = 0, fpsT_ = 0;
  float fps_ = 0;
  void muxWrite(uint8_t addr, uint8_t v);
};

// ---- small helpers used by the demos -------------------------------------
inline float ease(float cur, float target, float k) { return cur + (target - cur) * k; }
inline float frand(float a, float b) { return a + (b - a) * (random(10001) / 10000.0f); }

// Print text centred on x.
void textCenter(Adafruit_GFX &g, const char *s, int16_t cx, int16_t y, uint8_t size = 1);

// A big chunky 7-segment digit (0-9), w x h, segment thickness t.
void bigDigit(Adafruit_GFX &g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t t, int d,
              uint16_t color = SSD1306_WHITE);

// Little pictures.
void drawHeart(Adafruit_GFX &g, int16_t cx, int16_t cy, int16_t r, uint16_t c = SSD1306_WHITE);
void drawStar(Adafruit_GFX &g, int16_t cx, int16_t cy, int16_t r, float turn, uint16_t c = SSD1306_WHITE);
