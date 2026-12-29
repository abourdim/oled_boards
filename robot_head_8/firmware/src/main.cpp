// ROBOT HEAD 8 - "Drama Robot"
// Eight screens, two I2C switches (0x70 + 0x72), one very dramatic robot.
// It gets a message about homework, cries, gets angry, checks the calendar,
// realises it is the holidays, falls in love with life, dances until dizzy
// and falls asleep. Then it starts again. Every screen acts: brows, eyes,
// cheeks (tears, hearts, Zzz...), nose and mouth (with subtitles).
#include <OledBoards.h>
#include <Face.h>

static const Screen S[] = {
    {0x70, 0, false, "LEFT BROW"},  {0x70, 1, false, "RIGHT BROW"}, {0x70, 2, false, "LEFT EYE"},
    {0x70, 3, false, "RIGHT EYE"},  {0x72, 0, false, "LEFT CHEEK"}, {0x72, 1, false, "NOSE"},
    {0x72, 2, false, "RIGHT CHEEK"}, {0x72, 3, false, "MOUTH"}};
OledBoard board(S, 8);
Face face;

struct Scene {
  float at;            // starts at (s)
  Mood mood;
  const char *sub;     // subtitle on the mouth screen
};
static const Scene STORY[] = {
    {0, NEUTRAL, "la la la..."},
    {4, SURPRISED, "*BZZT* new message"},
    {6.5f, SAD, "HOMEWORK DUE TOMORROW?!"},
    {11, ANGRY, "IN THE HOLIDAYS?!"},
    {14.5f, SUSPICIOUS, "wait... the date..."},
    {17.5f, LOVE, "IT'S FOR NEXT YEAR!"},
    {21.5f, SILLY, "victory dance!"},
    {25, DIZZY, "too... much... dance"},
    {28, SLEEPY, "zzz"},
    {34, NEUTRAL, nullptr},          // end of the loop
};
static const int N = sizeof(STORY) / sizeof(STORY[0]);

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  Serial.println("Drama Robot: 8 screens of pure emotion.");
}

void loop() {
  static uint32_t last = micros(), fpsT = 0;
  static int cur = -1;
  uint32_t now = micros();
  float dt = (now - last) / 1e6f;
  last = now;
  face.update(dt);

  float s = fmodf(face.t, STORY[N - 1].at);
  int k = 0;
  while (k < N - 2 && s >= STORY[k + 1].at) k++;
  if (k != cur) {
    cur = k;
    face.setMood(STORY[k].mood);
    Serial.printf("[%s] %s\n", MOOD_NAMES[STORY[k].mood], STORY[k].sub);
  }
  if (face.mood == SAD || face.mood == ANGRY || face.mood == SILLY) face.talk = 0.2f;
  if (face.mood == SURPRISED) face.nose = 1;

  drawBrow(board[0], face, false);
  drawBrow(board[1], face, true);
  drawEye(board[2], face, false, false);
  drawEye(board[3], face, true, false);
  drawCheek(board[4], face, false);
  drawNose(board[5], face);
  drawCheek(board[6], face, true);
  Adafruit_SSD1306 &m = board[7];
  drawMouth(m, face);
  if (STORY[k].sub) {
    m.fillRect(0, 54, 128, 10, SSD1306_BLACK);
    m.setTextSize(1);
    m.setTextWrap(false);
    m.setCursor(64 - strlen(STORY[k].sub) * 3, 56);
    m.print(STORY[k].sub);
  }
  board.showAll();
  // Disco dance: the screens flash in a checkerboard, to the beat.
  static int beat = -1;
  int b = face.mood == SILLY ? (int)(face.t * 4) % 2 : 2;     // 2 = no dance
  if (b != beat) {
    beat = b;
    for (uint8_t i = 0; i < 8; i++) {
      board.select(i);
      board[i].invertDisplay(b < 2 && (b ^ (i & 1)));
    }
  }

  if (millis() - fpsT > 5000) {
    fpsT = millis();
    Serial.printf("  bus: %.1f screens/s = %.1f full faces/s\n", board.fps(), board.fps() / 8);
  }
}
