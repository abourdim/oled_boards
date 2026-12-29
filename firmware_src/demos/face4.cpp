// FACE 4 - "Joke Bot"
// Eyes, nose and a mouth that tells (terrible) jokes. The joke scrolls across
// the mouth while it talks, it waits for you to get it, then laughs at its
// own joke. Every few jokes nobody laughs and it gets sad. Then angry.
#include <OledBoards.h>
#include <Face.h>

static const Screen S[] = {{0x70, 1, false, "LEFT EYE"}, {0x70, 0, false, "RIGHT EYE"},
                           {0x70, 2, false, "NOSE"}, {0x70, 3, false, "MOUTH"}};
OledBoard board(S, 4);
Face face;

static const char *const JOKES[][2] = {
    {"Why did the robot go on holiday?", "To recharge its batteries!"},
    {"What does a robot eat for lunch?", "Micro-chips!"},
    {"Why was the maths book sad?", "It had too many problems."},
    {"Why did the OLED dump the LCD?", "It wanted more contrast!"},
    {"Why was the computer cold?", "It left its Windows open!"},
    {"What did the 0 say to the 8?", "Nice belt!"},
    {"Why don't skeletons fight?", "They don't have the guts."},
    {"How does a robot shave?", "With a laser blade!"},
    {"Why did the kid eat his homework?", "The teacher said it was a piece of cake!"},
    {"What is a robot's favourite music?", "Heavy metal!"},
};
static const int N_JOKES = sizeof(JOKES) / sizeof(JOKES[0]);

enum Phase { THINK, SETUP_LINE, WAIT, PUNCH, LAUGH, FLOP };
Phase phase = THINK;
float phaseT = 0, scrollX = 128;
int joke = 0, told = 0;
const char *caption = nullptr;

void go(Phase p) {
  phase = p;
  phaseT = 0;
  scrollX = 128;
  if (p == SETUP_LINE) Serial.printf("\nJOKE BOT: %s\n", JOKES[joke][0]);
  if (p == PUNCH) Serial.printf("JOKE BOT: %s\n", JOKES[joke][1]);
  if (p == FLOP) Serial.println("JOKE BOT: ...nobody laughed? TOUGH CROWD!");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  joke = random(N_JOKES);
  Serial.println("Joke Bot online. Prepare to groan.");
}

void loop() {
  static uint32_t last = micros();
  uint32_t now = micros();
  float dt = (now - last) / 1e6f;
  last = now;
  face.update(dt);
  phaseT += dt;
  const char *setupLine = JOKES[joke][0], *punch = JOKES[joke][1];

  switch (phase) {
    case THINK:                           // looks up, thinking of a joke
      face.setMood(NEUTRAL);
      face.autoLook = false;
      face.targetX = 0.7f;
      face.targetY = -1;
      caption = "hmm...";
      if (phaseT > 1.5f) go(SETUP_LINE);
      break;
    case SETUP_LINE:
    case PUNCH: {
      face.autoLook = true;
      face.setMood(phase == PUNCH ? HAPPY : NEUTRAL);
      caption = phase == PUNCH ? punch : setupLine;
      face.talk = 0.2f;
      scrollX -= dt * 70;
      if (scrollX < -(int)strlen(caption) * 12) go(phase == PUNCH ? (told % 4 == 3 ? FLOP : LAUGH) : WAIT);
      break;
    }
    case WAIT:                            // dramatic pause
      face.setMood(SUSPICIOUS);
      caption = "...";
      if (phaseT > 1.8f) go(PUNCH);
      break;
    case LAUGH:
      face.setMood(HAPPY);
      face.nose = 1;
      face.talk = 0.2f;
      caption = (int)(phaseT * 4) % 2 ? "HA HA HA!" : "HA  HA  HA";
      if (phaseT > 3) {
        told++;
        joke = (joke + 1 + random(N_JOKES - 1)) % N_JOKES;
        go(THINK);
      }
      break;
    case FLOP:                            // nobody laughed
      face.setMood(phaseT < 2.5f ? SAD : ANGRY);
      caption = phaseT < 2.5f ? "...nobody?" : "TOUGH CROWD!";
      if (phaseT > 5) {
        told++;
        joke = (joke + 1) % N_JOKES;
        go(THINK);
      }
      break;
  }

  drawEye(board[0], face, false, true);
  drawEye(board[1], face, true, true);
  drawNose(board[2], face);
  Adafruit_SSD1306 &m = board[3];
  drawMouth(m, face);
  m.fillRect(0, 0, 128, 17, SSD1306_BLACK);  // caption strip above the mouth
  m.setTextSize(2);
  m.setTextWrap(false);
  bool scrolling = phase == SETUP_LINE || phase == PUNCH;
  m.setCursor(scrolling ? (int)scrollX : 64 - (int)strlen(caption) * 6, 0);
  m.print(caption);
  for (uint8_t i = 0; i < 4; i++) board.show(i);
}
