// boards_fun.h - the moving parts of the ESPHome demos that are not faces.
// Each board's YAML runs step() from an interval and calls draw() from every
// display lambda with G g(it, x, y): (x, y) = where that screen sits in the
// big picture, so one picture spreads over several screens.
#pragma once
#include "oled_fun.h"

namespace oledfun {

// ---- big display 2x2 (256x128) -------------------------------------------
namespace grid {
struct Star { float x, y, z; };
static Star stars[120];
static float bx = 20, by = 20, vx = 55, vy = 37, party = 0;
static uint8_t cell[64][128], nxt[64][128];
static int gen = 0;
inline void seed() {
  for (auto &r : cell) for (auto &c : r) c = random(100) < 30;
  gen = 0;
}
inline void step(float dt, int scene) {
  if (scene == 0) {
    for (auto &s : stars) {
      s.z -= dt * 0.6f;
      float nx = 128 + s.x / s.z, ny = 64 + s.y / s.z;
      if (s.z < 0.05f || nx < 0 || nx > 255 || ny < 0 || ny > 127) s = {frand(-60, 60), frand(-30, 30), frand(0.6f, 1.5f)};
    }
  } else if (scene == 1) {
    bx += vx * dt; by += vy * dt;
    bool hx = false, hy = false;
    if (bx < 0 || bx > 136) { vx = -vx; bx = constrain(bx, 0, 136); hx = true; }
    if (by < 0 || by > 94) { vy = -vy; by = constrain(by, 0, 94); hy = true; }
    if (hx && hy) party = 2;
    if (party > 0) party -= dt;
  } else {
    for (int y = 0; y < 64; y++)
      for (int x = 0; x < 128; x++) {
        int n = 0;
        for (int dy = -1; dy <= 1; dy++)
          for (int dx = -1; dx <= 1; dx++)
            if (dx || dy) n += cell[(y + dy + 64) % 64][(x + dx + 128) % 128];
        nxt[y][x] = n == 3 || (n == 2 && cell[y][x]);
      }
    memcpy(cell, nxt, sizeof(cell));
    if (++gen > 300) seed();
  }
}
// Draws the part of the 256x128 picture that screen (ox, oy) shows.
inline void draw(G &g, int ox, int oy, int scene, const char *text) {
  g.fillScreen(0);
  if (scene == 0) {
    for (auto &s : stars) {
      int x = 128 + s.x / s.z, y = 64 + s.y / s.z, r = s.z < 0.4f ? 1 : 0;
      g.fillRect(x, y, r + 1, r + 1, 1);
    }
  } else if (scene == 1) {
    g.drawRect(bx, by, 120, 34, 1);
    textCenter(g, text, bx + 60, by + 9, 2);
    if (party > 0) textCenter(g, "CORNER!", 128, 110, 1);
  } else {
    for (int y = oy / 2; y < oy / 2 + 32; y++)
      for (int x = ox / 2; x < ox / 2 + 64; x++)
        if (cell[y][x]) g.fillRect(x * 2, y * 2, 2, 2, 1);
  }
}
}  // namespace grid

// ---- banner 1x4 (512x64) --------------------------------------------------
namespace banner {
static float x = 512, bars[32], peak[32], T = 0;
inline void step(float dt, int scene, int textLen) {
  T += dt;
  if (scene == 0) {
    x -= dt * 160;
    if (x < -textLen * 32) x = 512;
  } else {
    for (int i = 0; i < 32; i++) {
      float beat = fabsf(sinf(T * 7.3f)) * (i < 8 ? 1.0f : 0.4f);
      bars[i] = ease(bars[i], 6 + 44 * fabsf(sinf(T * (1.3f + i * 0.21f) + i)) * (0.4f + 0.6f * beat), 0.3f);
      peak[i] = max(peak[i] - dt * 30, bars[i]);
    }
  }
}
inline void draw(G &g, int ox, int scene, const char *text) {
  g.fillScreen(0);
  if (scene == 0) {
    g.setTextSize(4);
    g.setCursor(x, 16);
    g.print(text);
  } else {
    for (int i = 0; i < 32; i++) {
      int bx = i * 16 + 2;
      if (bx < ox - 16 || bx > ox + 128) continue;
      for (int y = 0; y < bars[i]; y += 3) g.fillRect(bx, 62 - y, 12, 2, 1);
      g.drawFastHLine(bx, 60 - peak[i], 12, 1);
    }
  }
}
}  // namespace banner

// ---- dashboard gauges -----------------------------------------------------
inline void gaugeTitle(G &g, const char *s) {
  g.setTextSize(1);
  g.setCursor(0, 0);
  g.print(s);
}
inline void dial(G &g, float v, float lo, float hi, const char *fmt) {
  const int cx = 64, cy = 60, r = 46;
  for (int k = 0; k <= 8; k++) {
    float a = PI + k * PI / 8;
    g.drawLine(cx + cosf(a) * (r - 5), cy + sinf(a) * (r - 5), cx + cosf(a) * r, cy + sinf(a) * r, 1);
  }
  if (std::isnan(v)) return;
  float a = PI + PI * constrain((v - lo) / (hi - lo), 0.0f, 1.0f);
  g.drawLine(cx, cy, cx + cosf(a) * (r - 8), cy + sinf(a) * (r - 8), 1);
  g.drawLine(cx + 1, cy, cx + 1 + cosf(a) * (r - 8), cy + sinf(a) * (r - 8), 1);
  g.fillCircle(cx, cy, 4, 1);
  char s[16];
  snprintf(s, sizeof s, fmt, v);
  g.fillRect(36, 28, 56, 10, 0);
  textCenter(g, s, 64, 29, 1);
}
inline void bar(G &g, float frac, const char *label) {
  g.drawRect(4, 44, 120, 14, 1);
  g.fillRect(6, 46, 116 * constrain(frac, 0.0f, 1.0f), 10, 1);
  textCenter(g, label, 64, 22, 2);
}

// ---- macro pad icons ------------------------------------------------------
inline void keyScreen(G &g, const char *label, bool on, float flash) {
  g.fillScreen(0);
  if (on) g.fillRoundRect(2, 2, 124, 60, 10, 1);
  else g.drawRect(2, 2, 124, 60, 1);
  int len = strlen(label);
  int size = len <= 4 ? 4 : len <= 7 ? 2 : 1;
  if (on) {               // dark text on a lit key: draw the text, then invert the box
    g.fillRect(8, 18, 112, 28, 0);
  }
  textCenter(g, label, 64, size == 4 ? 16 : size == 2 ? 24 : 28, size);
  if (flash > 0) for (int i = 0; i < 3; i++) g.drawRect(i * 4, i * 4, 128 - i * 8, 64 - i * 8, 1);
}

}  // namespace oledfun
