// OLED BASE - "Plug and See"
// Finds by itself which OLED board stands in the socket, numbers its screens
// and shows the battery. Key A: next page. Key B: light every pixel (test).
#include <OledBase.h>
#include <OledBoards.h>

OledBase base;
Screen found[8];
uint8_t n = 0, page = 0;
OledBoard *board = nullptr;

static bool answers(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

static void mux(uint8_t addr, uint8_t v) {
  Wire.beginTransmission(addr);
  Wire.write(v);
  Wire.endTransmission();
}

static void scan() {                    // which channels have a screen at 0x3C?
  const uint8_t SW[] = {0x70, 0x72};
  for (uint8_t s : SW) mux(s, 0);
  for (uint8_t s : SW) {
    if (!answers(s)) continue;
    Serial.printf("switch 0x%02X found\n", s);
    for (uint8_t ch = 0; ch < 4 && n < 8; ch++) {
      mux(s, 1 << ch);
      if (answers(0x3C)) found[n++] = {s, ch, false, "SCREEN"};
    }
    mux(s, 0);
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  bool pm = base.begin(1.0f);           // 1 A: for a 2000 mAh battery
  Serial.printf("\nOLED base. IP5306: %s, battery %.2f V\n",
                pm ? "found, 5 V stays on" : "no answer (no battery?)", base.volts());
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_HZ);
  scan();
  Serial.printf("%u screens\n", n);
  if (n) {
    board = new OledBoard(found, n);
    board->begin();
  }
}

void battery(Adafruit_GFX &g) {
  int p = base.percent();
  bool chg = base.charging() && !base.full();
  g.drawRoundRect(14, 4, 92, 34, 4, SSD1306_WHITE);
  g.fillRect(106, 14, 6, 14, SSD1306_WHITE);
  int fill = chg ? (millis() / 15) % 85 : p * 84 / 100;
  g.fillRect(18, 8, fill, 26, SSD1306_WHITE);
  char s[24];
  snprintf(s, sizeof s, "%d%% %.2fV", p, base.volts());
  textCenter(g, base.found() ? s : "NO BATTERY", 64, 46, 2);
}

void loop() {
  static bool was = false;
  bool a = base.keyA();
  if (a && !was) page = (page + 1) % 2;
  was = a;
  static uint32_t said = 0;
  if (millis() - said > 5000) {
    said = millis();
    Serial.printf("battery %.2f V, %d %%%s%s\n", base.volts(), base.percent(),
                  base.charging() ? ", charging" : "", base.full() ? ", full" : "");
  }
  for (uint8_t i = 0; i < n; i++) {
    Adafruit_SSD1306 &o = (*board)[i];
    o.clearDisplay();
    if (base.keyB()) {
      o.fillScreen(SSD1306_WHITE);
    } else if (page == 0) {
      battery(o);
    } else {
      bigDigit(o, 6, 4, 32, 56, 9, i + 1);
      char s[12];
      snprintf(s, sizeof s, "0x%02X", found[i].mux);
      textCenter(o, s, 88, 14, 2);
      snprintf(s, sizeof s, "ch %u", found[i].ch);
      textCenter(o, s, 88, 38, 2);
    }
    board->show(i);
  }
  delay(20);
}
