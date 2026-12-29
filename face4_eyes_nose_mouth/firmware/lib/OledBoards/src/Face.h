// Face: a cartoon robot face drawn across several 128x64 screens.
// One Face holds the mood and the moving parts (blink, look, talk); the draw
// functions paint one screen each, so the same face works on 3, 4 or 8 screens.
#pragma once
#include "OledBoards.h"

enum Mood { NEUTRAL, HAPPY, SAD, ANGRY, SURPRISED, SLEEPY, LOVE, DIZZY, SILLY, SUSPICIOUS, MOOD_COUNT };
extern const char *const MOOD_NAMES[MOOD_COUNT];

struct Face {
  Mood mood = NEUTRAL;
  // live values, eased toward the mood's targets every update()
  float open = 1, smile = 0, mouthOpen = 0, browTilt = 0, browUp = 0;
  float lookX = 0, lookY = 0;       // -1..1, where the pupils point
  float blink = 0;                  // 0 open .. 1 shut
  float talk = 0;                   // > 0 while talking: the mouth flaps
  float nose = 0;                   // nose wiggle, 0..1
  float t = 0;                      // seconds since start
  bool autoLook = true;             // look around by itself
  float targetX = 0, targetY = 0;   // where to look when autoLook is off

  void setMood(Mood m) { mood = m; }
  void update(float dt);

 private:
  float nextBlink_ = 1.5f, nextLook_ = 1.0f, lookTX_ = 0, lookTY_ = 0;
};

// Whole-screen parts. withBrow puts the eyebrow at the top of the eye screen
// (boards without brow screens).
void drawEye(Adafruit_GFX &g, const Face &f, bool right, bool withBrow);
void drawBrow(Adafruit_GFX &g, const Face &f, bool right);
void drawNose(Adafruit_GFX &g, const Face &f);
void drawMouth(Adafruit_GFX &g, const Face &f);
void drawCheek(Adafruit_GFX &g, const Face &f, bool right);
