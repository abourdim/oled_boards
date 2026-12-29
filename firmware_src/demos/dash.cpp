// DASHBOARD 4 gauges - "Robot Vital Signs"
// Two REAL measurements from the ESP32-C3 and two very important fake ones:
//   1  CPU TEMP     the chip's own thermometer (real)      dial
//   2  MEMORY       free RAM + a history line (real)        bar + graph
//   3  PIZZA LEVEL  drains, then NOM NOM refill (fake)      pizza slice
//   4  BOREDOM      rises until 100 %... BARREL ROLL! (fake) big number
// Write what each gauge shows in the boxes printed under the screens.
#include <OledBoards.h>

static const Screen S[] = {{0x70, 0, false, "GAUGE 1"}, {0x70, 1, false, "GAUGE 2"},
                           {0x70, 2, false, "GAUGE 3"}, {0x70, 3, false, "GAUGE 4"}};
OledBoard board(S, 4);
const uint16_t W = SSD1306_WHITE, B = SSD1306_BLACK;
float T = 0, temp = 0, pizza = 100, boredom = 0, roll = 0, nom = 0;
float hist[64];
uint8_t histN = 0;

void title(Adafruit_GFX &g, const char *s) {
  g.setTextSize(1);
  g.setCursor(0, 0);
  g.print(s);
}

void dial(Adafruit_GFX &g, float v, float lo, float hi, const char *unit) {
  const int cx = 64, cy = 60, r = 46;
  for (int k = 0; k <= 8; k++) {                       // ticks
    float a = PI + k * PI / 8;
    g.drawLine(cx + cosf(a) * (r - 5), cy + sinf(a) * (r - 5), cx + cosf(a) * r, cy + sinf(a) * r, W);
  }
  for (float a = PI; a <= 2 * PI; a += 0.04f) g.drawPixel(cx + cosf(a) * r, cy + sinf(a) * r, W);
  float a = PI + PI * constrain((v - lo) / (hi - lo), 0.0f, 1.0f);
  g.drawLine(cx, cy, cx + cosf(a) * (r - 8), cy + sinf(a) * (r - 8), W);
  g.drawLine(cx + 1, cy, cx + 1 + cosf(a) * (r - 8), cy + sinf(a) * (r - 8), W);
  g.fillCircle(cx, cy, 4, W);
  char s[16];
  snprintf(s, sizeof s, "%.1f%s", v, unit);
  g.fillRect(40, 26, 48, 16, B);
  textCenter(g, s, 64, 30, 1);
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  Serial.println("Robot Vital Signs. Monitoring pizza levels...");
}

void loop() {
  static uint32_t last = micros(), sampleT = 0;
  uint32_t now = micros();
  float dt = min(0.1f, (now - last) / 1e6f);
  last = now;
  T += dt;

  temp = ease(temp, temperatureRead(), 0.05f);
  if (millis() - sampleT > 500) {
    sampleT = millis();
    memmove(hist, hist + 1, sizeof(float) * 63);
    hist[63] = ESP.getFreeHeap() / 1024.0f;
    histN = min(64, histN + 1);
  }
  if (nom > 0) { nom -= dt; pizza = min(100.0f, pizza + dt * 50); }
  else if ((pizza -= dt * 6) < 5) { nom = 2.5f; Serial.println("PIZZA LOW! NOM NOM NOM..."); }
  if (roll > 0) roll -= dt;
  else if ((boredom += dt * 4) >= 100) { boredom = 0; roll = 3; Serial.println("TOO BORED. DOING A BARREL ROLL!"); }

  for (uint8_t i = 0; i < 4; i++) {
    Adafruit_SSD1306 &g = board[i];
    g.fillScreen(B);
    if (roll > 0) {                                     // barrel roll: everything spins
      g.setRotation(((int)(roll * 6) + i) % 2 ? 2 : 0);
      textCenter(g, "WHEEE!", 64, 24, 3);
      board.show(i);
      g.setRotation(0);
      continue;
    }
    if (i == 0) {
      title(g, "CPU TEMP");
      dial(g, temp, 20, 80, "C");
    } else if (i == 1) {
      title(g, "FREE MEMORY");
      char s[24];
      snprintf(s, sizeof s, "%.0f KB", hist[63]);
      g.setCursor(80, 0);
      g.print(s);
      float lo = 1e9, hi = 0;
      for (int k = 64 - histN; k < 64; k++) { lo = min(lo, hist[k]); hi = max(hi, hist[k]); }
      for (int k = 64 - histN + 1; k < 64; k++) {
        auto y = [&](float v) { return 58 - (hi > lo ? (v - lo) / (hi - lo) : 0.5f) * 40; };
        g.drawLine((k - 1) * 2, y(hist[k - 1]), k * 2, y(hist[k]), W);
      }
      g.setCursor(0, 56);
      g.printf("up %lus", millis() / 1000);
    } else if (i == 2) {
      title(g, "PIZZA LEVEL");
      // a slice: crust on top, tip at the bottom; filled from the tip up
      g.drawTriangle(34, 12, 94, 12, 64, 62, W);
      g.fillRoundRect(30, 9, 68, 6, 3, W);
      int lvl = 62 - pizza / 100 * 50;
      for (int y = lvl; y < 62; y++) {
        float half = (62 - y) * 30.0f / 50;
        g.drawFastHLine(64 - half, y, half * 2, W);
      }
      for (int k = 0; k < 3; k++) g.fillCircle(56 + k * 9, 34 + (k % 2) * 10, 3, (34 + (k % 2) * 10 > lvl) ? B : W);
      char s[8];
      snprintf(s, sizeof s, "%d%%", (int)pizza);
      g.setCursor(104, 28);
      g.print(s);
      if (nom > 0) textCenter(g, (int)(T * 6) % 2 ? "NOM" : "NOM NOM", 64, 26, 2);
    } else {
      title(g, "BOREDOM METER");
      char s[8];
      snprintf(s, sizeof s, "%d%%", (int)boredom);
      textCenter(g, s, 64, 16, 3);
      g.drawRect(4, 48, 120, 12, W);
      g.fillRect(6, 50, 116 * boredom / 100, 8, W);
      if (boredom > 80) textCenter(g, "so... bored...", 64, 38, 1);
    }
    board.show(i);
  }
}
