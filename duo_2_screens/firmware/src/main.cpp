// DUO - "Two Eyes"
// Two screens where there was one: a pair of eyes that looks around, changes
// its mood, and now and then says something, one word per eye.
// With a VL53L0X in the socket on top it also sees you: surprised when you come
// near, angry when you come too close. Without one it just runs the show.
#include <OledBoards.h>
#include <Face.h>
#ifdef ARDUINO_ARCH_ESP32              // not in the features.html replay
#include <VL53L0X.h>
#endif

static const Screen S[] = {{0x70, 1, false, "LEFT"}, {0x70, 0, false, "RIGHT"}};
OledBoard board(S, 2);
Face face;

static const char *const WORDS[][2] = {{"HI", "YOU!"}, {"TWO", "EYES"}, {"ONE", "PLUG"}, {"BEEP", "BOOP"}};
static const Mood SHOW[] = {NEUTRAL, HAPPY, SUSPICIOUS, LOVE, SURPRISED, ANGRY, SAD, SILLY, DIZZY, SLEEPY};

// Distance in mm from the VL53L0X (0x29, always on the bus), 9999 = nobody.
int distance() {
  static int mm = 9999;
#ifdef ARDUINO_ARCH_ESP32
  static VL53L0X tof;
  static int8_t ready = -1;
  if (ready < 0) {
    tof.setTimeout(50);
    ready = tof.init();
    if (ready) tof.startContinuous();
    Serial.println(ready ? "VL53L0X: ok" : "VL53L0X: not fitted");
  }
  if (ready && (tof.readReg(VL53L0X::RESULT_INTERRUPT_STATUS) & 7)) {   // new value
    int v = tof.readRangeContinuousMillimeters();
    mm = tof.timeoutOccurred() || v > 2000 ? 9999 : v;
  }
#endif
  return mm;
}

const int NEAR_MM = 400, CLOSE_MM = 120;
int zone_ = 0;                          // 0 nobody, 1 near, 2 too close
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

  int mm = distance();
  int margin = zone_ ? 40 : 0;                 // no flicker at the limits
  int zone = mm < CLOSE_MM + (zone_ == 2 ? margin : 0) ? 2 : mm < NEAR_MM + margin ? 1 : 0;
  if (zone != zone_) {
    zone_ = zone;
    step_ = -1;                                // nobody left: back to the show
    if (zone) {
      face.setMood(zone == 2 ? ANGRY : SURPRISED);
      Serial.printf("%d mm: %s\n", mm, zone == 2 ? "TOO CLOSE!" : "hello you");
    }
  }

  int n = (int)(t / 3.5f);                     // a new mood every 3.5 s
  if (!zone_ && n != step_) {
    step_ = n;
    Mood m = SHOW[n % (sizeof SHOW / sizeof SHOW[0])];
    face.setMood(m);
    line_ = n / 3 % 4;
    Serial.printf("[%s]\n", MOOD_NAMES[m]);
  }
  bool talk = !zone_ && n % 3 == 2 && t - n * 3.5f < 1.2f;   // every third mood starts with two words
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
