// ROBOT WITH HANDS - "Rock Paper Robot"
// Waves hello, counts to ten on its fingers, plays rock-paper-scissors against
// itself (left hand against right hand, first to 2), gives you a high five,
// then falls asleep. Play too: show your own hand when it says SHOOT!
#include <OledBoards.h>
#include <Face.h>
#include <Hand.h>

static const Screen S[] = {{0x70, 1, false, "LEFT EYE"}, {0x70, 0, false, "RIGHT EYE"},
                           {0x70, 2, false, "MOUTH"}, {0x72, 0, false, "LEFT HAND"},
                           {0x72, 1, false, "RIGHT HAND"}};
OledBoard board(S, 5);
Face face;
Hand left, right;

enum Act { HELLO, COUNTING, CHANT, REVEAL, CHAMPION, HIGH_FIVE, SLEEP };
Act act = HELLO;
float actT = 0;
int scoreL = 0, scoreR = 0, winner = 0, lastN = -1;
char caption[16] = "";

void say(const char *s) {              // the caption above the mouth (10 letters)
  strncpy(caption, s, sizeof caption - 1);
}

void look(float x, float y) {
  face.autoLook = false;
  face.targetX = x;
  face.targetY = y;
}

void go(Act a) {
  act = a;
  actT = 0;
  lastN = -1;
  left.flash = right.flash = false;
  left.targetTilt = right.targetTilt = left.targetY = right.targetY = 0;
  face.autoLook = true;
  switch (a) {
    case HELLO: Serial.println("\n[hello] Hello! Two hands, so much to do."); break;
    case COUNTING: Serial.println("[count] Counting to ten, no help needed."); break;
    case CHANT:
      if (!scoreL && !scoreR) Serial.println("[game] Rock paper scissors! First to 2. Play too!");
      break;
    case HIGH_FIVE: Serial.println("[five] High five!"); break;
    case SLEEP: Serial.println("[sleep] Hands are tired. Zzz..."); break;
    default: break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  randomSeed(esp_random());
  right.thumbRight = false;            // both thumbs point at the face
  Serial.println("Rock Paper Robot online. Hands up!");
  go(HELLO);
}

void hello() {
  face.setMood(HAPPY);
  say(actT < 2.5f ? "HELLO!" : "HI THERE!");
  left.pose = right.pose = PAPER;
  left.targetTilt = sinf(actT * 9) * 0.35f;
  right.targetTilt = actT > 2.5f ? sinf(actT * 9 + 1.5f) * 0.35f : 0;
  if (actT > 5) go(COUNTING);
}

void counting() {
  int n = min(10, (int)(actT / 0.7f) + 1);
  if (n != lastN) {
    lastN = n;
    face.talk = 0.25f;
    Serial.printf("  %d\n", n);
  }
  face.setMood(n == 10 ? SURPRISED : NEUTRAL);
  look(n <= 5 ? -1 : 1, 0.8f);
  left.pose = (Pose)(ONE + min(n, 5) - 1);
  right.pose = n <= 5 ? ROCK : (Pose)(ONE + n - 6);
  snprintf(caption, sizeof caption, n == 10 ? "TEN!!!" : "%d", n);
  if (actT > 8.5f) {
    scoreL = scoreR = 0;
    go(CHANT);
  }
}

void chant() {                          // fists pump up and down with the words
  static const char *const WORDS[3] = {"ROCK", "PAPER", "SCISSORS"};
  face.setMood(SUSPICIOUS);
  look(sinf(actT * 5), 0.6f);
  left.pose = right.pose = ROCK;
  int n = (int)(actT / 0.6f);
  if (n > 2) {
    static int before = -1;             // never the same round twice in a row
    int round;
    do round = random(9); while (round == before);
    before = round;
    left.pose = (Pose)(round / 3);
    right.pose = (Pose)(round % 3);
    winner = rpsWinner(left.pose, right.pose);
    scoreL += winner == 1;
    scoreR += winner == 2;
    Serial.printf("  %s / %s: %s   %d - %d\n", POSE_NAMES[left.pose], POSE_NAMES[right.pose],
                  winner == 0 ? "tie" : winner == 1 ? "left wins" : "right wins", scoreL, scoreR);
    go(REVEAL);
    return;
  }
  if (n != lastN) {
    lastN = n;
    face.talk = 0.3f;
  }
  say(WORDS[n]);
  left.targetY = right.targetY = fabsf(sinf(actT / 0.6f * PI)) * -10 + 6;
}

void reveal() {
  if (actT < 0.7f) {
    say("SHOOT!");
    face.setMood(SURPRISED);
    look(0, 1);
    return;
  }
  say(winner == 0 ? "TIE!" : winner == 1 ? "LEFT WINS!" : "RIGHT WINS");
  face.setMood(winner == 0 ? SILLY : HAPPY);
  left.flash = winner == 1;
  right.flash = winner == 2;
  left.targetY = winner == 1 ? sinf(actT * 12) * 2 : 0;
  right.targetY = winner == 2 ? sinf(actT * 12) * 2 : 0;
  if (actT > 2.6f) go(scoreL == 2 || scoreR == 2 ? CHAMPION : CHANT);
}

void champion() {                       // thumbs up for the winner, the other hand sulks
  Hand &w = scoreL > scoreR ? left : right, &l = scoreL > scoreR ? right : left;
  if (lastN < 0) {
    lastN = 0;
    Serial.printf("[game] The %s hand is the champion! The robot wins. And loses.\n",
                  scoreL > scoreR ? "left" : "right");
  }
  w.pose = THUMB_UP;
  w.flash = (int)(actT * 5) % 2;
  l.pose = ROCK;
  l.targetY = 16;
  look(actT < 2 ? (&w == &left ? -1 : 1) : (&w == &left ? 1 : -1), 0.8f);
  face.setMood(actT < 2 ? HAPPY : SAD);
  snprintf(caption, sizeof caption, actT < 2 ? "%d-%d WIN!" : "OH, SORRY", max(scoreL, scoreR), min(scoreL, scoreR));
  if (actT > 4) go(HIGH_FIVE);
}

void highFive() {
  bool hit = actT > 1.5f && fmodf(actT, 1.0f) > 0.5f;
  face.setMood(hit ? LOVE : HAPPY);
  say("HIGH FIVE!");
  left.pose = right.pose = PAPER;
  left.targetY = right.targetY = hit ? -2 : 12;
  left.flash = right.flash = hit;
  if (actT > 5) go(SLEEP);
}

void sleepy() {
  face.setMood(SLEEPY);
  say((int)(actT * 1.5f) % 2 ? "Zzz" : "Z z z");
  left.pose = right.pose = actT < 1.5f ? PAPER : ROCK;
  left.targetY = 14 + sinf(actT * 1.7f) * 3;
  right.targetY = 14 + sinf(actT * 1.7f + 0.6f) * 3;
  if (actT > 6) go(HELLO);
}

void loop() {
  static uint32_t last = micros();
  uint32_t now = micros();
  float dt = (now - last) / 1e6f;
  last = now;
  actT += dt;
  face.update(dt);
  switch (act) {
    case HELLO: hello(); break;
    case COUNTING: counting(); break;
    case CHANT: chant(); break;
    case REVEAL: reveal(); break;
    case CHAMPION: champion(); break;
    case HIGH_FIVE: highFive(); break;
    case SLEEP: sleepy(); break;
  }
  left.update(dt);
  right.update(dt);

  drawEye(board[0], face, false, true);
  drawEye(board[1], face, true, true);
  Adafruit_SSD1306 &m = board[2];
  drawMouth(m, face);
  m.fillRect(0, 0, 128, 17, SSD1306_BLACK);   // caption strip above the mouth
  m.setTextWrap(false);
  textCenter(m, caption, 64, 0, 2);
  left.draw(board[3]);
  right.draw(board[4]);
  for (uint8_t i = 0; i < 5; i++) board.show(i);
}
