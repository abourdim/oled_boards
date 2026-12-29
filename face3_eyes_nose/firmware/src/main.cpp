// FACE 3 - "The Fly"
// A robot face (two eyes + a nose) that gets bothered by a fly. The eyes follow
// it from screen to screen, it lands on the nose, the robot goes cross-eyed
// and... ACHOO! Then it is happy, then it falls asleep (with a snot bubble).
#include <OledBoards.h>
#include <Face.h>

static const Screen S[] = {{0x70, 1, false, "LEFT EYE"}, {0x70, 0, false, "RIGHT EYE"},
                           {0x70, 2, false, "NOSE"}};
OledBoard board(S, 3);
Face face;

// Where each screen sits in a "world" drawn around the face (pixels).
static const int16_t OX[] = {0, 136, 68}, OY[] = {0, 0, 72};

float flyX = -40, flyY = 30;   // world position
bool flyOn = false;

void drawFly(Adafruit_GFX &g, uint8_t i, float t) {
  if (!flyOn) return;
  int16_t x = flyX - OX[i], y = flyY - OY[i];
  if (x < -8 || x > 136 || y < -8 || y > 72) return;
  g.fillCircle(x, y, 3, SSD1306_WHITE);
  int16_t w = (int)(t * 40) % 2 ? 5 : 3;              // flapping wings
  g.drawCircle(x - 3, y - w, 3, SSD1306_WHITE);
  g.drawCircle(x + 3, y - w, 3, SSD1306_WHITE);
}

void say(const char *s) { Serial.printf("[%6.1f s] %s\n", face.t, s); }

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  say("Hello! I am a robot face. Watch out for the fly...");
}

void loop() {
  static uint32_t last = micros();
  static int step = -1;
  uint32_t now = micros();
  float dt = (now - last) / 1e6f;
  last = now;
  face.update(dt);

  // The story, in seconds of a 32 s loop.
  float s = fmodf(face.t, 32.0f);
  int st = s < 4 ? 0 : s < 7 ? 1 : s < 15 ? 2 : s < 18 ? 3 : s < 20 ? 4 : s < 24 ? 5 : s < 26 ? 6 : 7;
  if (st != step) {
    step = st;
    const char *lines[] = {"Just chilling...", "Ooh, a nice day!", "Bzzzz... what is THAT?",
                           "It landed on my NOSE!", "Ah... ah... AH...", "ACHOO!!!",
                           "Ha, bye bye fly!", "Time for a nap. Zzz"};
    const Mood moods[] = {NEUTRAL, HAPPY, SUSPICIOUS, SURPRISED, SILLY, DIZZY, HAPPY, SLEEPY};
    face.setMood(moods[st]);
    say(lines[st]);
  }
  face.autoLook = st < 2 || st > 5;
  flyOn = st >= 2 && st <= 5;
  if (st == 2) {                         // fly wanders around the face
    float u = s - 7;
    flyX = 132 + 150 * sinf(u * 0.9f) * cosf(u * 0.37f);
    flyY = 40 + 34 * sinf(u * 1.7f);
    if (u > 4) face.setMood(ANGRY);
  } else if (st == 3 || st == 4) {       // sitting on the nose
    flyX = ease(flyX, 132, 0.1f);
    flyY = ease(flyY, 84, 0.1f);
    if (st == 4) face.nose = 1;
  } else if (st == 5) {                  // blown away
    flyX += dt * 400;
    flyY -= dt * 150;
  }
  if (!face.autoLook) {                  // the eyes follow the fly
    face.targetX = constrain((flyX - 132) / 90.0f, -1.0f, 1.0f);
    face.targetY = constrain((flyY - 32) / 40.0f, -1.0f, 1.0f);
  }

  for (uint8_t i = 0; i < 3; i++) {
    Adafruit_SSD1306 &g = board[i];
    if (i < 2) drawEye(g, face, i == 1, true);
    else if (st == 5 && s < 21.5f) {     // the sneeze
      g.fillScreen(SSD1306_BLACK);
      int16_t j = random(-3, 4);
      textCenter(g, "ACHOO!", 64 + j, 20 + j, 3);
    } else drawNose(g, face);
    drawFly(g, i, face.t);
    board.show(i);
  }
}
