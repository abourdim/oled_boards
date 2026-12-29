// MACRO PAD 4 keys - "Whack-a-Bot" + reaction board
// GAME: an angry robot pops up on one screen: hit the key under it, fast!
//   It gets faster every hit. 3 lives. The high score is kept in flash.
// REACTION BOARD: hold the two outer keys (1 + 4) for a second to switch.
//   Each key shows a reaction: GG, LOL, BRB, RAGE. The key name is also
//   printed on the serial port, so a PC program could use it as a macro pad.
// No PCF8574 found? It plays a demo by itself.
#include <OledBoards.h>
#include <Preferences.h>

static const Screen S[] = {{0x70, 0, false, "KEY 1"}, {0x70, 1, false, "KEY 2"},
                           {0x70, 2, false, "KEY 3"}, {0x70, 3, false, "KEY 4"}};
OledBoard board(S, 4);
Preferences prefs;
const uint16_t W = SSD1306_WHITE, B = SSD1306_BLACK;

enum State { ATTRACT, COUNTDOWN, PLAY, HIT, MISS, OVER, BOARD };
State state = ATTRACT;
float T = 0, st = 0, limit = 1.2f;
int target = 0, score = 0, lives = 3, best = 0, lastMs = 0;
bool demo = false;
float react[4] = {0, 0, 0, 0};

void go(State s) { state = s; st = 0; }

void bot(Adafruit_GFX &g, int cx, int cy, bool hit) {        // the angry robot
  g.fillRoundRect(cx - 30, cy - 20, 60, 40, 8, W);
  g.drawFastVLine(cx, cy - 28, 8, W);
  g.fillCircle(cx, cy - 29, 3, W);
  if (hit) {                                                  // X X eyes
    for (int s = -1; s <= 1; s += 2) {
      g.drawLine(cx + s * 13 - 5, cy - 11, cx + s * 13 + 5, cy - 1, B);
      g.drawLine(cx + s * 13 + 5, cy - 11, cx + s * 13 - 5, cy - 1, B);
    }
  } else {
    g.fillCircle(cx - 13, cy - 5, 6, B);
    g.fillCircle(cx + 13, cy - 5, 6, B);
    g.fillTriangle(cx - 22, cy - 16, cx - 6, cy - 10, cx - 22, cy - 10, W);
    g.fillTriangle(cx - 22, cy - 16, cx - 6, cy - 10, cx - 6, cy - 14, B);   // angry brows
    g.fillTriangle(cx + 22, cy - 16, cx + 6, cy - 10, cx + 6, cy - 14, B);
  }
  g.fillRect(cx - 14, cy + 8, 28, 5, B);
}

uint8_t readKeys() {
  if (!demo) return board.pressed();
  // demo player: presses the right key after 250-1100 ms, sometimes too late
  if (state == PLAY && st > 0.25f + (millis() % 850) / 1000.0f) return 1 << target;
  if ((state == ATTRACT || state == OVER) && st > 3) return 1;
  return 0;
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  demo = !board.hasKeys();
  prefs.begin("whack", false);
  best = prefs.getInt("best", 0);
  Serial.printf("Whack-a-Bot! High score: %d%s\n", best, demo ? "  (no keys found: demo mode)" : "");
}

void loop() {
  static uint32_t last = micros(), holdT = 0;
  uint32_t now = micros();
  float dt = min(0.1f, (now - last) / 1e6f);
  last = now;
  T += dt;
  st += dt;
  uint8_t p = readKeys();

  // keys 1 + 4 held for 1 s: switch game <-> reaction board
  if (!demo && (board.keys() & 0x09) == 0x09) {
    if (!holdT) holdT = millis();
    if (millis() - holdT > 1000) {
      holdT = 0;
      go(state == BOARD ? ATTRACT : BOARD);
      Serial.println(state == BOARD ? "Reaction board mode" : "Game mode");
      p = 0;
      delay(400);
    }
  } else holdT = 0;

  switch (state) {
    case ATTRACT: case OVER:
      if (p && st > 1) { score = 0; lives = 3; limit = 1.2f; go(COUNTDOWN); }
      break;
    case COUNTDOWN:
      if (st > 3) { target = random(4); go(PLAY); }
      break;
    case PLAY:
      if (p & (1 << target)) {
        lastMs = st * 1000;
        score++;
        limit = max(0.35f, limit * 0.95f);
        Serial.printf("BONK! %d ms  (score %d)\n", lastMs, score);
        go(HIT);
      } else if (p || st > limit) {
        lives--;
        Serial.printf("MISS! lives left: %d\n", lives);
        go(MISS);
      }
      break;
    case HIT: case MISS:
      if (st > 0.5f) {
        if (lives <= 0) {
          if (score > best) { best = score; prefs.putInt("best", best); Serial.println("NEW RECORD!"); }
          go(OVER);
        } else {
          int t;
          do t = random(4); while (t == target && random(3));
          target = t;
          go(PLAY);
        }
      }
      break;
    case BOARD:
      for (int i = 0; i < 4; i++) {
        static const char *const NAMES[] = {"GG", "LOL", "BRB", "RAGE"};
        if (p & (1 << i)) { react[i] = 2; Serial.printf("[MACRO] %s\n", NAMES[i]); }
        react[i] = max(0.0f, react[i] - dt);
      }
      break;
  }

  for (uint8_t i = 0; i < 4; i++) {
    Adafruit_SSD1306 &g = board[i];
    g.fillScreen(B);
    char s[24];
    switch (state) {
      case ATTRACT: {
        static const char *const W4[] = {"PRESS", "ANY", "KEY", "!!!"};
        textCenter(g, W4[i], 64, 14 + sinf(T * 5 + i) * 8, 2);
        snprintf(s, sizeof s, "BEST %d", best);
        textCenter(g, i == 0 ? "WHACK-A-BOT" : i == 3 ? s : "", 64, 54, 1);
        break;
      }
      case COUNTDOWN:
        snprintf(s, sizeof s, "%d", 3 - (int)st);
        textCenter(g, s, 64, 12, 6);
        break;
      case PLAY: case HIT: case MISS:
        if (i == target && state != MISS) bot(g, 64, 34, state == HIT);
        if (i == target && state == HIT) textCenter(g, "BONK!", 64, 0, 1);
        if (state == MISS) textCenter(g, "MISS", 64, 20, 3);
        if (i != target && state == PLAY) {
          g.setTextSize(1);
          g.setCursor(0, 0);
          if (i == (target + 1) % 4) g.printf("SCORE %d", score);
          if (i == (target + 2) % 4) for (int l = 0; l < lives; l++) drawHeart(g, 20 + l * 30, 32, 9);
          if (i == (target + 3) % 4) g.printf("%d ms", lastMs);
        }
        break;
      case OVER:
        snprintf(s, sizeof s, "%d", score);
        textCenter(g, i == 0 ? "GAME" : i == 1 ? "OVER" : i == 2 ? "SCORE" : s, 64, 18, 3);
        if (i == 3 && score >= best && score > 0) textCenter(g, "NEW RECORD!", 64, 52, 1);
        break;
      case BOARD: {
        float r = react[i];
        if (i == 0) { textCenter(g, "GG", 64, 18 - r * 4, 4); if (r > 0) drawStar(g, 108, 14, 10, T * 6); }
        if (i == 1) textCenter(g, "LOL", 64 + (r > 0 ? sinf(T * 30) * 6 : 0), 18, 4);
        if (i == 2) { textCenter(g, "BRB", 64, 18, 4); if (r > 0) textCenter(g, "z z z", 64, 2 - r * 2, 1); }
        if (i == 3) { textCenter(g, "RAGE", 64 + (r > 0 ? random(-4, 5) : 0), 18, 4); }
        if (r > 0) g.drawRect(0, 0, 128, 64, W);
        break;
      }
    }
    board.show(i);
  }
}
