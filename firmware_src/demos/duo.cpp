// DUO - "Two Eyes"
// Two screens where there was one: a pair of eyes that looks around, changes
// its mood, and now and then says something, one word per eye.
#include <OledBoards.h>
#include <Face.h>

static const Screen S[] = {{0x70, 1, false, "LEFT"}, {0x70, 0, false, "RIGHT"}};
OledBoard board(S, 2);
Face face;

static const char *const WORDS[][2] = {{"HI", "YOU!"}, {"TWO", "EYES"}, {"ONE", "PLUG"}, {"BEEP", "BOOP"}};
static const Mood SHOW[] = {NEUTRAL, HAPPY, SUSPICIOUS, LOVE, SURPRISED, ANGRY, SAD, SILLY, DIZZY, SLEEPY};
float t = 0;
int step_ = -1, line_ = 0;

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  Serial.println("Two Eyes online.");
}

void loop() {
  static uint32_t last = micros();
  uint32_t now = micros();
  float dt = (now - last) / 1e6f;
  last = now;
  t += dt;
  face.update(dt);

  int n = (int)(t / 3.5f);                     // a new mood every 3.5 s
  if (n != step_) {
    step_ = n;
    Mood m = SHOW[n % (sizeof SHOW / sizeof SHOW[0])];
    face.setMood(m);
    line_ = n / 3 % 4;
    Serial.printf("[%s]\n", MOOD_NAMES[m]);
  }
  bool talk = n % 3 == 2 && t - n * 3.5f < 1.2f;   // every third mood starts with two words
  for (uint8_t i = 0; i < 2; i++) {
    if (talk) {
      board[i].fillScreen(SSD1306_BLACK);
      textCenter(board[i], WORDS[line_][i], 64, 16, 4);
    } else {
      drawEye(board[i], face, i == 1, true);
    }
    board.show(i);
  }
}
