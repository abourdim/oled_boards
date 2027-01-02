// Hand: a cartoon robot hand on one 128x64 screen (robot with hands board).
// Set a pose, call update() and draw(): the fingers glide to their new place.
// Works with Adafruit_GFX (PlatformIO) and with G from oled_fun.h (ESPHome).
#pragma once
#include <math.h>
#include <stdint.h>

enum Pose { ROCK, PAPER, SCISSORS, ONE, TWO, THREE, FOUR, FIVE, THUMB_UP, POSE_COUNT };
static const char *const POSE_NAMES[POSE_COUNT] = {"rock", "paper", "scissors", "1", "2", "3", "4", "5", "thumbs up"};

// Who wins? 0 = tie, 1 = a wins, 2 = b wins (ROCK, PAPER or SCISSORS).
inline int rpsWinner(int a, int b) { return (a - b + 3) % 3; }

struct Hand {
  Pose pose = ROCK;
  bool thumbRight = true;           // true for the hand on the left screen
  float up[5] = {0, 0, 0, 0, 0};    // thumb, index .. little finger: 0 folded, 1 straight
  float spread = 0;                 // fingers fan out (paper, scissors)
  float tilt = 0, targetTilt = 0;   // radians, for waving
  float y = 0, targetY = 0;         // pixels, + = lower
  bool flash = false;               // lines around the hand

  void update(float dt) {
    static const uint8_t F[POSE_COUNT] = {0, 31, 6, 2, 6, 7, 30, 31, 1};   // bit 0 = thumb
    float k = 1 - expf(-dt * 14);
    for (int i = 0; i < 5; i++) up[i] += (((F[pose] >> i) & 1) - up[i]) * k;
    spread += ((pose == PAPER || pose == FIVE ? 1.0f : pose == SCISSORS ? 1.6f : 0.35f) - spread) * k;
    tilt += (targetTilt - tilt) * k;
    y += (targetY - y) * k;
  }

  template <class GFX> void draw(GFX &g) const {
    g.fillScreen(0);
    const float side = thumbRight ? 1 : -1;
    // fingers first: little finger (i = 4) is on the side away from the thumb
    static const float LEN[5] = {0, 24, 28, 25, 18};
    for (int i = 1; i < 5; i++) {
      float x = side * (16.5f - (i - 1) * 11), a = side * (2.5f - i) * 0.13f * spread;
      float n = 3 + LEN[i] * up[i];
      limb(g, x, -27, x + sinf(a) * n, -27 - cosf(a) * n, 4, 1);
    }
    for (int i = 0; i < 4; i++) limb(g, -15 + i * 10, -22, -15 + i * 10, -4, 6, 1);   // palm
    limb(g, -6, 0, 6, 0, 6, 1);                                                        // wrist
    for (int i = 1; i < 4; i++) {                       // gaps between folded fingers
      if (up[i] > 0.5f || up[i + 1] > 0.5f) continue;
      float x = side * (11 - (i - 1) * 11);
      limb(g, x, -33, x, -18, 0, 0);
    }
    // thumb: folded across the palm, out to the side, or straight up
    float u = up[0], tu = pose == THUMB_UP ? 1 : 0;
    float bx = side * (10 + 10 * u), by = -12 - 6 * tu * u;
    float ex = side * (-8 + (tu ? 28 : 46) * u), ey = -13 - (tu ? 32 : 14) * u;
    if (u < 0.6f) limb(g, bx, by, ex, ey, 7, 0);        // dark edge over the fist
    limb(g, bx, by, ex, ey, 5, 1);
    if (flash)
      for (int i = -2; i <= 2; i++) {
        float a = i * 0.62f, c = sinf(a), s = -cosf(a);
        g.drawLine(64 + c * 52, 40 + s * 36, 64 + c * 62, 40 + s * 46, 1);
        g.drawLine(65 + c * 52, 40 + s * 36, 65 + c * 62, 40 + s * 46, 1);
      }
  }

 private:
  // A thick line with round ends; (0, 0) is the wrist, y up is negative.
  template <class GFX> void limb(GFX &g, float x0, float y0, float x1, float y1, int r, int c) const {
    float s = sinf(tilt), k = cosf(tilt);
    float ax = 64 + x0 * k - y0 * s, ay = 59 + y + x0 * s + y0 * k;
    float bx = 64 + x1 * k - y1 * s, by = 59 + y + x1 * s + y1 * k;
    float d = sqrtf((bx - ax) * (bx - ax) + (by - ay) * (by - ay));
    if (r == 0) {
      g.drawLine(ax, ay, bx, by, c);
      g.drawLine(ax + 1, ay, bx + 1, by, c);
      return;
    }
    int n = (int)(d / 2) + 1;
    for (int i = 0; i <= n; i++) g.fillCircle(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, r, c);
  }
};
