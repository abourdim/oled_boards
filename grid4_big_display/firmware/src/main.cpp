// BIG DISPLAY 2x2 - "Arcade Wall"
// Four screens act as ONE 256x128 picture: everything is drawn on a big canvas,
// then cut into four tiles. The bottom row is mounted upside down, so those two
// screens are simply rotated (setRotation(2)) and nobody notices.
// Scenes, 15 s each: hyperspace, robot Pong, alien bacteria (Game of Life),
// "hacker" rain, and the bouncing LEVEL UP! that celebrates corner hits.
#include <OledBoards.h>

static const Screen S[] = {{0x70, 0, false, "TOP LEFT"}, {0x70, 1, false, "TOP RIGHT"},
                           {0x70, 2, true, "BOTTOM LEFT"}, {0x70, 3, true, "BOTTOM RIGHT"}};
OledBoard board(S, 4);
GFXcanvas1 big(256, 128);
const uint16_t W = 1, B = 0;
float T = 0;

// ---- 1. hyperspace --------------------------------------------------------
struct Star { float x, y, z; } stars[160];
void hyperspace(float dt, float st) {
  float speed = 0.4f + st * 0.12f;
  for (auto &s : stars) {
    float px = 128 + s.x / s.z, py = 64 + s.y / s.z;
    s.z -= dt * speed;
    float nx = 128 + s.x / s.z, ny = 64 + s.y / s.z;
    if (s.z < 0.05f || nx < 0 || nx > 255 || ny < 0 || ny > 127) {
      s = {frand(-60, 60), frand(-30, 30), frand(0.6f, 1.5f)};
      continue;
    }
    big.drawLine(px, py, nx, ny, W);
  }
  if (st < 3) textCenter(big, "WARP SPEED!", 128, 56, 2);
}

// ---- 2. robot Pong --------------------------------------------------------
float bx, by, vx, vy, p1 = 64, p2 = 64;
int s1, s2;
float msgT = 0;
const char *msg = "";
void pongServe() {
  bx = 128; by = 64;
  vx = random(2) ? 90 : -90;
  vy = frand(-60, 60);
}
void pong(float dt) {
  bx += vx * dt; by += vy * dt;
  if (by < 3 || by > 124) vy = -vy;
  // each bot follows the ball, a bit lazily (so it can miss)
  p1 = ease(p1, by, vx < 0 ? 0.09f : 0.02f);
  p2 = ease(p2, by, vx > 0 ? 0.09f : 0.02f);
  if (bx < 8 && fabsf(by - p1) < 14) { vx = fabsf(vx) * 1.07f; vy += (by - p1) * 4; }
  if (bx > 248 && fabsf(by - p2) < 14) { vx = -fabsf(vx) * 1.07f; vy += (by - p2) * 4; }
  if (bx < -4 || bx > 260) {
    static const char *const TALK[] = {"EZ", "LAG!", "GG", "NOOB", "MY BAD"};
    (bx < 0 ? s2 : s1)++;
    msg = TALK[random(5)];
    msgT = 1.2f;
    Serial.printf("Pong: BOT A %d - %d BOT B  (%s)\n", s1, s2, msg);
    if (s1 == 5 || s2 == 5) s1 = s2 = 0;
    pongServe();
  }
  for (int y = 0; y < 128; y += 8) big.drawFastVLine(128, y, 4, W);
  big.fillRect(2, p1 - 12, 4, 24, W);
  big.fillRect(250, p2 - 12, 4, 24, W);
  big.fillRect(bx - 2, by - 2, 5, 5, W);
  big.setTextSize(3);
  big.setCursor(96, 4); big.print(s1);
  big.setCursor(144, 4); big.print(s2);
  if (msgT > 0) { msgT -= dt; textCenter(big, msg, 128, 92, 3); }
}

// ---- 3. alien bacteria (Game of Life, 2x2 pixel cells) -----------------
uint8_t cell[64][128], nxt[64][128];
int gen = 0;
void lifeSeed() {
  for (auto &r : cell) for (auto &c : r) c = random(100) < 30;
  gen = 0;
}
void life() {
  for (int y = 0; y < 64; y++)
    for (int x = 0; x < 128; x++) {
      int n = 0;
      for (int dy = -1; dy <= 1; dy++)
        for (int dx = -1; dx <= 1; dx++)
          if (dx || dy) n += cell[(y + dy + 64) % 64][(x + dx + 128) % 128];
      nxt[y][x] = n == 3 || (n == 2 && cell[y][x]);
    }
  memcpy(cell, nxt, sizeof(cell));
  if (++gen > 300) lifeSeed();
  for (int y = 0; y < 64; y++)
    for (int x = 0; x < 128; x++)
      if (cell[y][x]) big.fillRect(x * 2, y * 2, 2, 2, W);
  if (gen < 40) { big.fillRect(40, 52, 176, 24, B); textCenter(big, "ALIEN BACTERIA", 128, 57, 2); }
}

// ---- 4. hacker rain -------------------------------------------------------
float drop[42];
void rain(float dt, float st) {
  big.setTextSize(1);
  for (int i = 0; i < 42; i++) {
    drop[i] += dt * (30 + (i * 37) % 50);
    if (drop[i] > 180) drop[i] = -frand(0, 60);
    for (int k = 0; k < 6; k++) {
      int y = drop[i] - k * 9;
      if (y < -8 || y > 128) continue;
      big.drawChar(i * 6 + 1, y, 33 + (i * 7 + k * 13 + (int)(T * 8)) % 90, W, B, 1);
    }
  }
  const char *line = st < 7 ? "HACKING SCHOOL WIFI..." : st < 11 ? "ACCESS DENIED" : "...JUST KIDDING :)";
  big.fillRect(0, 54, 256, 20, B);
  textCenter(big, line, 128, 57, 2);
}

// ---- 5. bouncing LEVEL UP! -----------------------------------------------
float lx = 20, ly = 20, lvx = 55, lvy = 37, party = 0;
int corners = 0;
void levelUp(float dt) {
  const int w = 120, h = 34;
  lx += lvx * dt; ly += lvy * dt;
  bool hx = false, hy = false;
  if (lx < 0 || lx > 256 - w) { lvx = -lvx; lx = constrain(lx, 0, 256 - w); hx = true; }
  if (ly < 0 || ly > 128 - h) { lvy = -lvy; ly = constrain(ly, 0, 128 - h); hy = true; }
  if (hx && hy) {
    corners++;
    party = 2;
    Serial.printf("CORNER HIT! number %d\n", corners);
  }
  big.drawRoundRect(lx, ly, w, h, 6, W);
  textCenter(big, "LEVEL UP!", lx + w / 2, ly + 10, 2);
  if (party > 0) {
    party -= dt;
    for (int i = 0; i < 8; i++)
      drawStar(big, 128 + cosf(i * 0.785f + T * 3) * 100, 64 + sinf(i * 0.785f + T * 3) * 50, 7, T * 5, W);
    textCenter(big, "CORNER! +1000", 128, 112, 1);
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  for (auto &s : stars) s = {frand(-60, 60), frand(-30, 30), frand(0.1f, 1.5f)};
  for (auto &d : drop) d = -frand(0, 150);
  pongServe();
  lifeSeed();
  Serial.println("Arcade Wall: 4 screens, 1 picture (256x128).");
}

void loop() {
  static uint32_t last = micros();
  static int scene = -1;
  uint32_t now = micros();
  float dt = min(0.1f, (now - last) / 1e6f);
  last = now;
  T += dt;
  int sc = (int)(T / 15) % 5;
  float st = fmodf(T, 15);
  if (sc != scene) {
    scene = sc;
    const char *names[] = {"Hyperspace", "Robot Pong", "Alien bacteria", "Hacker rain", "Level up"};
    Serial.printf("\n>> Scene: %s\n", names[sc]);
  }
  big.fillScreen(B);
  switch (sc) {
    case 0: hyperspace(dt, st); break;
    case 1: pong(dt); break;
    case 2: life(); break;
    case 3: rain(dt, st); break;
    default: levelUp(dt); break;
  }
  board.blit(big, 0, 0, 0);
  board.blit(big, 1, 128, 0);
  board.blit(big, 2, 0, 64);
  board.blit(big, 3, 128, 64);
  board.showAll();
}
