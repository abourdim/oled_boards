// SSD1306 stand-in: draws into RAM like the real driver (same rotation rules);
// display() hands the picture to the simulator instead of the I2C bus.
#pragma once
#include <Adafruit_GFX.h>
#include <Wire.h>
#define SSD1306_SWITCHCAPVCC 0x02
#define SSD1306_BLACK 0
#define SSD1306_WHITE 1
#define SSD1306_INVERSE 2
class Adafruit_SSD1306 : public Adafruit_GFX {
 public:
  Adafruit_SSD1306(uint8_t w, uint8_t h, TwoWire * = &Wire, int8_t = -1, uint32_t = 400000, uint32_t = 100000)
      : Adafruit_GFX(w, h), id_(sim::n_screens++) { memset(buf_, 0, sizeof buf_); }
  bool begin(uint8_t = SSD1306_SWITCHCAPVCC, uint8_t = 0, bool = true, bool = true) { return true; }
  void clearDisplay() { memset(buf_, 0, sizeof buf_); }
  void invertDisplay(bool i) { sim::screens[id_].inverted = i; }
  void display() { memcpy(sim::screens[id_].px, buf_, sizeof buf_); }
  uint8_t *getBuffer() { return buf_; }
  void drawPixel(int16_t x, int16_t y, uint16_t color) override {
    if (x < 0 || x >= width() || y < 0 || y >= height()) return;
    switch (getRotation()) {
      case 1: std::swap(x, y); x = WIDTH - x - 1; break;
      case 2: x = WIDTH - x - 1; y = HEIGHT - y - 1; break;
      case 3: std::swap(x, y); y = HEIGHT - y - 1; break;
    }
    uint8_t &b = buf_[y * 16 + x / 8], m = 0x80 >> (x & 7);   // row-major, MSB first
    if (color == SSD1306_WHITE) b |= m;
    else if (color == SSD1306_BLACK) b &= ~m;
    else b ^= m;
  }
 private:
  int id_;
  uint8_t buf_[128 * 64 / 8];
};
