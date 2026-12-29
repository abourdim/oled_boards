#include "Face.h"

const char *const MOOD_NAMES[MOOD_COUNT] = {"neutral", "happy", "sad", "angry", "surprised",
                                            "sleepy", "love", "dizzy", "silly", "suspicious"};

static const uint16_t W = SSD1306_WHITE, B = SSD1306_BLACK;

//                      open  smile mouth tilt  up
static const float T[MOOD_COUNT][5] = {
    {1.00f, 0.25f, 0.00f, 0.0f, 0.0f},    // neutral
    {1.00f, 1.00f, 0.45f, 0.0f, 0.4f},    // happy
    {0.80f, -0.9f, 0.00f, 1.0f, 0.2f},    // sad
    {0.75f, -0.6f, 0.50f, -1.f, -0.4f},   // angry
    {1.20f, 0.00f, 1.00f, 0.0f, 1.0f},    // surprised
    {0.15f, 0.00f, 0.15f, 0.3f, -0.4f},   // sleepy
    {1.00f, 0.90f, 0.20f, 0.3f, 0.5f},    // love
    {1.00f, -0.2f, 0.20f, 0.0f, 0.2f},    // dizzy
    {1.00f, 0.80f, 0.55f, 0.6f, 0.5f},    // silly
    {0.45f, -0.2f, 0.00f, -0.5f, 0.0f},   // suspicious
};

void Face::update(float dt) {
  t += dt;
  float k = 1 - expf(-dt * 8);
  const float *m = T[mood];
  open = ease(open, m[0], k);
  smile = ease(smile, m[1], k);
  mouthOpen = ease(mouthOpen, m[2], k);
  browTilt = ease(browTilt, m[3], k);
  browUp = ease(browUp, m[4], k);
  nose = ease(nose, 0, k * 0.3f);

  // blink now and then (slowly when sleepy)
  if (t > nextBlink_) {
    float p = (t - nextBlink_) / 0.18f;
    blink = p < 0.5f ? p * 2 : 2 - p * 2;
    if (p >= 1) {
      blink = 0;
      nextBlink_ = t + (mood == SLEEPY ? frand(0.8f, 1.6f) : frand(2.0f, 5.0f));
    }
  }
  // look around
  if (mood == DIZZY) {
    lookX = cosf(t * 6);
    lookY = sinf(t * 6);
  } else {
    if (autoLook && t > nextLook_) {
      lookTX_ = random(3) ? frand(-1, 1) : 0;
      lookTY_ = frand(-0.6f, 0.6f);
      nextLook_ = t + frand(0.8f, 3.0f);
    }
    float tx = autoLook ? lookTX_ : targetX, ty = autoLook ? lookTY_ : targetY;
    lookX = ease(lookX, tx, k * 1.5f);
    lookY = ease(lookY, ty, k * 1.5f);
  }
  talk = talk > dt ? talk - dt : 0;
}

// A thick tilted bar: outer end at (ox, y), inner end at (ix, y + dy).
static void bar(Adafruit_GFX &g, int16_t ox, int16_t ix, int16_t y, int16_t dy, int16_t th) {
  g.fillTriangle(ox, y, ix, y + dy, ix, y + dy + th, W);
  g.fillTriangle(ox, y, ox, y + th, ix, y + dy + th, W);
}

static void brow(Adafruit_GFX &g, const Face &f, bool right, int16_t y, int16_t len, int16_t th,
                 int16_t amp, int16_t lift) {
  int16_t ox = right ? 64 + len / 2 : 64 - len / 2, ix = right ? 64 - len / 2 : 64 + len / 2;
  int16_t yy = y - f.browUp * lift - th / 2;
  int16_t dy = -f.browTilt * amp;             // tilt > 0 (sad): inner end up
  if (f.mood == SUSPICIOUS && right) dy = -dy;
  bar(g, ox, ix, yy, dy, th);
}

void drawBrow(Adafruit_GFX &g, const Face &f, bool right) {
  g.fillScreen(B);
  brow(g, f, right, 34, 92, 12, 16, 12);
}

void drawEye(Adafruit_GFX &g, const Face &f, bool right, bool withBrow) {
  g.fillScreen(B);
  const int16_t cx = 64, cy = withBrow ? 40 : 32, w = 76, H = withBrow ? 36 : 46;
  float open = f.open * (1 - f.blink);
  if (f.mood == SUSPICIOUS && right) open = min(1.0f, open * 2.0f) * (1 - f.blink);
  if (withBrow) brow(g, f, right, 9, 56, 6, 8, 5);

  switch (f.mood) {
    case HAPPY:                                   // ^ crescent
      if (f.blink > 0.5f) break;
      g.fillCircle(cx, cy + 16, 32, W);
      g.fillCircle(cx, cy + 28, 34, B);
      return;
    case LOVE:
      drawHeart(g, cx, cy, 24 + 4 * sinf(f.t * 9), W);
      return;
    case DIZZY:
      for (float a = 0; a < 12.5f; a += 0.12f) {
        float r = a * 2.3f, ang = a + f.t * (right ? -7 : 7);
        g.fillCircle(cx + cosf(ang) * r, cy + sinf(ang) * r * 0.8f, 2, W);
      }
      return;
    default:
      break;
  }
  int16_t h = constrain((int)(H * open), 2, 60);
  if (h < 6) {                                    // shut: a line
    g.fillRoundRect(cx - w / 2, cy - 2, w, 5, 2, W);
    return;
  }
  g.fillRoundRect(cx - w / 2, cy - h / 2, w, h, min(h / 2, 18), W);
  int16_t r = f.mood == SURPRISED ? 7 : 13;
  int16_t px = cx + f.lookX * 20, py = cy + f.lookY * max(0, h / 2 - r - 2);
  if (f.mood == SILLY) px = cx + (right ? -18 : 18);   // cross-eyed
  g.fillCircle(px, py, r, B);
  g.fillCircle(px - r / 3, py - r / 3, max(2, r / 4), W);
  int16_t top = cy - h / 2 - 1, in = right ? cx - w / 2 - 1 : cx + w / 2 + 1,
          out = right ? cx + w / 2 + 1 : cx - w / 2 - 1;
  if (f.mood == ANGRY) g.fillTriangle(out, top, in, top, in, cy + 2, B);    // inner corner down
  if (f.mood == SAD) g.fillTriangle(in, top, out, top, out, cy + 2, B);     // outer corner down
}

void drawNose(Adafruit_GFX &g, const Face &f) {
  g.fillScreen(B);
  int16_t w = sinf(f.t * 30) * f.nose * 7;
  if (f.mood == SILLY) {                          // clown nose
    g.fillCircle(64 + w, 32, 22, W);
    g.fillCircle(56 + w, 24, 5, B);
    return;
  }
  g.fillTriangle(64 + w, 10, 42 + w, 46, 86 + w, 46, W);
  g.fillCircle(42 + w, 42, 6, W);
  g.fillCircle(86 + w, 42, 6, W);
  g.fillCircle(52 + w, 42, 4, B);
  g.fillCircle(76 + w, 42, 4, B);
  if (f.mood == SLEEPY) {                         // snot bubble, the classic
    int16_t r = 3 + 8 * (0.5f + 0.5f * sinf(f.t * 1.7f));
    g.drawCircle(90 + w + r, 50, r, W);
    g.drawCircle(90 + w + r, 50, r - 1, W);
  }
  if (f.mood == LOVE) drawHeart(g, 108, 14 - (int)(f.t * 10) % 14, 7, W);
}

void drawMouth(Adafruit_GFX &g, const Face &f) {
  g.fillScreen(B);
  const int16_t cy = 28;
  float op = f.mouthOpen + (f.talk > 0 ? fabsf(sinf(f.t * 17)) * 0.7f : 0);
  if (f.mood == SURPRISED && f.talk <= 0) {       // O
    int16_t r = 10 + 14 * op;
    g.fillCircle(64, 32, r, W);
    g.fillCircle(64, 32, r - 6, B);
    return;
  }
  for (int16_t x = -48; x <= 48; x++) {
    float u = x / 48.0f;
    int16_t top = cy + f.smile * 8 - f.smile * 16 * u * u;
    if (f.mood == DIZZY) top = cy + sinf(u * 9 + f.t * 6) * 5;
    int16_t depth = op * 30 * sqrtf(max(0.0f, 1 - u * u));
    if (depth > 4) {
      g.drawFastVLine(64 + x, top - 2, depth + 5, W);
      if (fabsf(u) < 0.93f) g.drawFastVLine(64 + x, top + 2, depth - 3, B);
    } else {
      g.drawFastVLine(64 + x, top - 2, 5, W);
    }
  }
  float d = op * 30;
  if (f.mood == ANGRY && d > 8)                   // gritted teeth
    for (int16_t x = -36; x <= 36; x += 12) g.fillRect(64 + x - 4, cy + 1, 8, d * 0.45f, W);
  if (f.mood == SILLY && d > 8) {                 // tongue out
    g.fillRoundRect(52, cy + d - 6, 24, 22, 10, W);
    g.drawFastVLine(64, cy + d - 2, 14, B);
  }
}

void drawCheek(Adafruit_GFX &g, const Face &f, bool right) {
  g.fillScreen(B);
  float t = f.t;
  switch (f.mood) {
    case HAPPY:                                   // blush
      for (int i = -3; i <= 3; i++) {
        g.drawLine(60 + i * 9, 22, 50 + i * 9, 42, W);
        g.drawLine(61 + i * 9, 22, 51 + i * 9, 42, W);
      }
      break;
    case LOVE:
      for (int i = 0; i < 3; i++) {
        float y = 74 - fmodf(t * 22 + i * 27, 84);
        drawHeart(g, 34 + i * 30, y, 8 + i % 2 * 3, W);
      }
      break;
    case SAD:                                     // falling tears
      for (int i = 0; i < 2; i++) {
        float y = fmodf(t * 45 + i * 40, 84) - 10;
        int16_t x = right ? 30 + i * 12 : 98 - i * 12;
        g.fillCircle(x, y, 5, W);
        g.fillTriangle(x - 5, y - 1, x + 5, y - 1, x, y - 12, W);
      }
      break;
    case ANGRY: {                                 // popping vein mark
      int16_t s = 12 + 3 * sinf(t * 12), c = right ? 84 : 44;
      for (int q = 0; q < 4; q++) {
        int16_t sx = q & 1 ? 1 : -1, sy = q & 2 ? 1 : -1;
        g.fillRect(c + sx * 4 - (sx < 0 ? 4 : 0), 32 + sy * s - (sy < 0 ? 0 : 3), 4, 4, W);
        g.drawLine(c + sx * 4, 32 + sy * 4, c + sx * s, 32 + sy * s, W);
        g.drawLine(c + sx * 5, 32 + sy * 4, c + sx * (s + 1), 32 + sy * s, W);
      }
      break;
    }
    case SLEEPY: {                                // Z z z floating up
      float p = fmodf(t * 0.6f, 1.0f);
      g.setTextSize(3);
      g.setCursor(20, 40 - p * 20);
      g.print('Z');
      g.setTextSize(2);
      g.setCursor(56, 26 - p * 20);
      g.print('z');
      g.setTextSize(1);
      g.setCursor(86, 14 - p * 12);
      g.print('z');
      break;
    }
    case DIZZY:
      for (int i = 0; i < 3; i++) {
        float a = t * 3 + i * 2.094f;
        drawStar(g, 64 + cosf(a) * 40, 32 + sinf(a) * 16, 8, t * 4, W);
      }
      break;
    case SURPRISED:
      textCenter(g, "!!", 64, 14 + sinf(t * 20) * 3, 5);
      break;
    case SILLY:
      textCenter(g, right ? "HA" : "LOL", 64, 20 + fabsf(sinf(t * 8)) * -10 + 8, 3);
      break;
    case SUSPICIOUS:
      textCenter(g, right ? "hmm" : "?", 64, right ? 26 : 10, right ? 2 : 6);
      break;
    default:
      g.drawCircle(64, 34, 14, W);
      break;
  }
}
