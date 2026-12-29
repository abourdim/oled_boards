// BANNER 1x4 - "Mega Ticker"
// Four screens in a row = one 512x64 strip.
// Scenes: giant scrolling messages, a robot runner game that plays itself,
// and disco mode (a 32-band equalizer with a DJ).
// Change the messages below to your own!
#include <OledBoards.h>

static const Screen S[] = {{0x70, 0, false, "PART 1"}, {0x70, 1, false, "PART 2"},
                           {0x70, 2, false, "PART 3"}, {0x70, 3, false, "PART 4"}};
OledBoard board(S, 4);
GFXcanvas1 strip(512, 64);
const uint16_t W = 1, B = 0;
float T = 0;

static const char *const MESSAGES[] = {
    "WARNING: CAT ON KEYBOARD",
    "HOMEWORK.EXE HAS STOPPED RESPONDING",
    "BRB - GONE TO FIND PIZZA",
    "4 SCREENS, 1 BUS, 0 PROBLEMS",
    "LOADING COOLNESS... 99%",
};
static const int N_MSG = sizeof(MESSAGES) / sizeof(MESSAGES[0]);

// ---- 1. giant ticker ------------------------------------------------------
float tx = 512;
int msgI = 0;
void ticker(float dt) {
  const char *m = MESSAGES[msgI];
  strip.setTextSize(5);                       // 30 x 40 px letters
  strip.setTextWrap(false);
  strip.setCursor(tx, 12);
  strip.print(m);
  tx -= dt * 160;
  if (tx < -(int)strlen(m) * 30) {
    tx = 512;
    msgI = (msgI + 1) % N_MSG;
    Serial.printf("Ticker: %s\n", MESSAGES[msgI]);
  }
}

// ---- 2. robot runner -------------------------------------------------------
float ry = 0, rvy = 0, obs[4], speed = 150, crashT = 0;
int score = 0, best = 0;
void runnerReset() {
  for (int i = 0; i < 4; i++) obs[i] = 560 + i * 170 + random(80);
  speed = 150;
  score = 0;
}
void robot(int x, int y, bool legs) {          // a tiny robot, 16 px tall
  strip.fillRect(x + 2, y, 10, 8, W);          // head
  strip.fillRect(x + 4, y + 2, 2, 2, B);       // eyes
  strip.fillRect(x + 8, y + 2, 2, 2, B);
  strip.drawFastVLine(x + 7, y - 3, 3, W);     // antenna
  strip.fillRect(x, y + 9, 14, 5, W);          // body
  strip.fillRect(x + (legs ? 2 : 4), y + 14, 3, 3, W);
  strip.fillRect(x + (legs ? 9 : 7), y + 14, 3, 3, W);
}
void runner(float dt) {
  const int ground = 60, rx = 40;
  strip.drawFastHLine(0, ground, 512, W);
  for (int x = -(int)(T * speed) % 24; x < 512; x += 24) strip.drawPixel(x, ground + 2, W);
  if (crashT > 0) {                            // OOPS
    crashT -= dt;
    robot(rx, ground - 17 - ry, false);
    textCenter(strip, "OOPS!", 256, 16, 4);
    if (crashT <= 0) runnerReset();
    return;
  }
  // jump physics; the AI jumps when a book pile is close
  rvy -= 600 * dt;
  ry = max(0.0f, ry + rvy * dt);
  for (int i = 0; i < 4; i++) {
    obs[i] -= speed * dt;
    if (obs[i] < -20) {
      obs[i] = 512 + random(60, 220);
      score++;
      best = max(best, score);
    }
    int h = 10 + (i % 3) * 4;
    for (int b = 0; b < h; b += 5) strip.drawRect(obs[i] + (b % 2), ground - b - 5, 12, 5, W); // books
    float d = obs[i] - rx;
    if (ry == 0 && d > 18 && d < 18 + speed * 0.09f && random(100) < 97) rvy = 230;   // 3% "oops"
    if (d < 13 && d > -12 && ry < h) {
      crashT = 1.5f;
      Serial.printf("Runner: crashed! score %d (best %d)\n", score, best);
    }
  }
  speed += dt * 4;
  robot(rx, ground - 17 - ry, (int)(T * 10) % 2);
  strip.setTextSize(1);
  strip.setCursor(400, 4);
  strip.printf("SCORE %d  BEST %d", score, best);
  strip.setCursor(140, 4);
  strip.print("ROBOT VS HOMEWORK");
}

// ---- 3. disco equalizer ---------------------------------------------------
float bars[32], peak[32];
void disco(float dt) {
  for (int i = 0; i < 32; i++) {
    float beat = fabsf(sinf(T * 7.3f)) * (i < 8 ? 1.0f : 0.4f);
    float target = 6 + 44 * fabsf(sinf(T * (1.3f + i * 0.21f) + i)) * (0.4f + 0.6f * beat);
    bars[i] = ease(bars[i], target, 0.3f);
    peak[i] = max(peak[i] - dt * 30, bars[i]);
    int x = i * 16 + 2;
    for (int y = 0; y < bars[i]; y += 3) strip.fillRect(x, 62 - y, 12, 2, W);
    strip.drawFastHLine(x, 60 - peak[i], 12, W);
  }
  strip.fillRect(196, 0, 120, 14, B);
  textCenter(strip, "~ DJ BOT ~", 256, 0, 2);
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  runnerReset();
  Serial.println("Mega Ticker: 4 screens = 512 x 64 pixels.");
}

void loop() {
  static uint32_t last = micros();
  static int scene = -1;
  uint32_t now = micros();
  float dt = min(0.1f, (now - last) / 1e6f);
  last = now;
  T += dt;
  int sc = (int)(T / 20) % 3;
  if (sc != scene) {
    scene = sc;
    const char *names[] = {"Giant ticker", "Robot runner", "Disco mode"};
    Serial.printf("\n>> Scene: %s\n", names[sc]);
  }
  strip.fillScreen(B);
  if (sc == 0) ticker(dt);
  else if (sc == 1) runner(dt);
  else disco(dt);
  for (uint8_t i = 0; i < 4; i++) board.blit(strip, i, i * 128, 0);
  board.showAll();
}
