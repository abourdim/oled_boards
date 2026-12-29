#include "OledBoards.h"

static const uint8_t PCF8574 = 0x20;
static const uint8_t SWITCHES[] = {0x70, 0x72};

void OledBoard::muxWrite(uint8_t addr, uint8_t v) {
  Wire.beginTransmission(addr);
  Wire.write(v);
  Wire.endTransmission();
}

void OledBoard::select(uint8_t i) {
  if (open_ == i) return;
  const Screen &s = list_[i];
  if (open_ >= 0 && list_[open_].mux != s.mux)
    muxWrite(list_[open_].mux, 0x00);   // close the other switch first
  muxWrite(s.mux, 1 << s.ch);
  open_ = i;
}

uint8_t OledBoard::begin() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_HZ);
  for (uint8_t a : SWITCHES) muxWrite(a, 0x00);
  uint8_t found = 0;
  Serial.printf("\n=== %u screens, I2C SDA=GPIO%d SCL=GPIO%d at %lu Hz ===\n", n_, PIN_SDA, PIN_SCL,
                (unsigned long)I2C_HZ);
  for (uint8_t i = 0; i < n_; i++) {
    select(i);
    Wire.beginTransmission(0x3C);
    ok_[i] = Wire.endTransmission() == 0;
    oled_[i] = new Adafruit_SSD1306(128, 64, &Wire, -1, I2C_HZ, I2C_HZ);
    oled_[i]->begin(SSD1306_SWITCHCAPVCC, 0x3C, false, false);
    oled_[i]->setRotation(list_[i].flip ? 2 : 0);
    oled_[i]->setTextColor(SSD1306_WHITE);
    oled_[i]->clearDisplay();
    oled_[i]->display();
    Serial.printf("  %-10s switch 0x%02X ch%u  %s\n", list_[i].name, list_[i].mux, list_[i].ch,
                  ok_[i] ? "OK" : "MISSING (check the module and its socket)");
    found += ok_[i];
  }
  Serial.printf("  keys (PCF8574 0x20): %s\n", hasKeys() ? "found" : "none");
  fpsT_ = millis();
  return found;
}

void OledBoard::show(uint8_t i) {
  select(i);
  oled_[i]->display();
  frames_++;
  uint32_t now = millis();
  if (now - fpsT_ >= 1000) {
    fps_ = frames_ * 1000.0f / (now - fpsT_);
    frames_ = 0;
    fpsT_ = now;
  }
}

void OledBoard::showAll() {
  for (uint8_t i = 0; i < n_; i++) show(i);
}

void OledBoard::clearAll() {
  for (uint8_t i = 0; i < n_; i++) oled_[i]->clearDisplay();
}

void OledBoard::blit(GFXcanvas1 &c, uint8_t i, int16_t x0, int16_t y0) {
  Adafruit_SSD1306 &o = *oled_[i];
  o.clearDisplay();
  for (int16_t y = 0; y < 64; y++)
    for (int16_t x = 0; x < 128; x++)
      if (c.getPixel(x0 + x, y0 + y)) o.drawPixel(x, y, SSD1306_WHITE);
}

bool OledBoard::hasKeys() {
  if (open_ >= 0) {                    // the PCF8574 sits on the main bus
    for (uint8_t a : SWITCHES) muxWrite(a, 0x00);
    open_ = -1;
  }
  Wire.beginTransmission(PCF8574);
  Wire.write(0xFF);                    // all pins high = inputs
  return Wire.endTransmission() == 0;
}

uint8_t OledBoard::keys() {
  if (Wire.requestFrom(PCF8574, (uint8_t)1) != 1) return 0;
  return (~Wire.read()) & 0x0F;        // 0 = pressed
}

uint8_t OledBoard::pressed() {
  uint8_t k = keys();
  uint8_t p = k & ~lastKeys_;
  lastKeys_ = k;
  return p;
}

// ---- helpers --------------------------------------------------------------
void textCenter(Adafruit_GFX &g, const char *s, int16_t cx, int16_t y, uint8_t size) {
  g.setTextSize(size);
  g.setCursor(cx - (int16_t)strlen(s) * 3 * size, y);
  g.print(s);
}

//  aaa
// f   b
//  ggg
// e   c
//  ddd
static const uint8_t SEG[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};

void bigDigit(Adafruit_GFX &g, int16_t x, int16_t y, int16_t w, int16_t h, int16_t t, int d,
              uint16_t c) {
  if (d < 0 || d > 9) return;
  uint8_t s = SEG[d];
  int16_t m = (h - t) / 2, r = t / 2;
  if (s & 0x01) g.fillRoundRect(x, y, w, t, r, c);                       // a
  if (s & 0x02) g.fillRoundRect(x + w - t, y, t, m + t, r, c);           // b
  if (s & 0x04) g.fillRoundRect(x + w - t, y + m, t, h - m, r, c);       // c
  if (s & 0x08) g.fillRoundRect(x, y + h - t, w, t, r, c);               // d
  if (s & 0x10) g.fillRoundRect(x, y + m, t, h - m, r, c);               // e
  if (s & 0x20) g.fillRoundRect(x, y, t, m + t, r, c);                   // f
  if (s & 0x40) g.fillRoundRect(x, y + m, w, t, r, c);                   // g
}

void drawHeart(Adafruit_GFX &g, int16_t cx, int16_t cy, int16_t r, uint16_t c) {
  g.fillCircle(cx - r / 2, cy - r / 3, r / 2 + 1, c);
  g.fillCircle(cx + r / 2, cy - r / 3, r / 2 + 1, c);
  g.fillTriangle(cx - r, cy - r / 5, cx + r, cy - r / 5, cx, cy + r, c);
}

void drawStar(Adafruit_GFX &g, int16_t cx, int16_t cy, int16_t r, float turn, uint16_t c) {
  for (int i = 0; i < 5; i++) {
    float a1 = turn + i * 1.2566f, a2 = a1 + 0.6283f, a0 = a1 - 0.6283f;
    int16_t ox = cx + cosf(a1) * r, oy = cy + sinf(a1) * r;
    g.fillTriangle(cx, cy, ox, oy, cx + cosf(a2) * r * 0.4f, cy + sinf(a2) * r * 0.4f, c);
    g.fillTriangle(cx, cy, ox, oy, cx + cosf(a0) * r * 0.4f, cy + sinf(a0) * r * 0.4f, c);
  }
}
