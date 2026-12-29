// CLOCK 4 digits - "Rolling Clock"
// One giant digit per screen. Digits roll like an old flip clock, do a wave
// every hour and glitch now and then ("nothing to see here").
// Buttons (PCF8574): SET changes mode, + and - do what the mode says.
//   CLOCK     + hour, - minute        (no Wi-Fi: set the time this way)
//   SPEEDRUN  + start/stop, - reset   (a stopwatch, MM:SS)
//   HOMEWORK  + start/pause, - adds 5 minutes; at 00:00 it tells you to
//             GO PLAY OUT SIDE!
// Wi-Fi time: put WIFI_SSID / WIFI_PASS in include/secrets.h (./launch.sh wifi).
#include <OledBoards.h>
#if __has_include("secrets.h")
#include "secrets.h"
#endif
#ifdef WIFI_SSID
#include <WiFi.h>
#ifndef TZ_INFO
#define TZ_INFO "CET-1CEST,M3.5.0,M10.5.0/3"
#endif
#endif

static const Screen S[] = {{0x70, 0, false, "HOURS 1"}, {0x70, 1, false, "HOURS 2"},
                           {0x70, 2, false, "MINUTES 1"}, {0x70, 3, false, "MINUTES 2"}};
OledBoard board(S, 4);
enum Mode { CLOCK, SPEEDRUN, HOMEWORK, N_MODES };
const char *const MODE_NAMES[] = {"CLOCK", "SPEEDRUN", "HOMEWORK"};
Mode mode = CLOCK;
bool keysOk = false, ntp = false;
int32_t offsetS = 12 * 3600;                  // manual time (no Wi-Fi): starts at 12:00
uint32_t swStart = 0, swAcc = 0;              // stopwatch, ms
bool swRun = false;
int hwLeft = 25 * 60;                         // homework timer, s
bool hwRun = false;
float party = 0, glitch = 0, T = 0;
int shown[4] = {-1, -1, -1, -1}, prev[4] = {0, 0, 0, 0};
float roll[4] = {1, 1, 1, 1};

int secondsOfDay() {
#ifdef WIFI_SSID
  struct tm tm;
  if (getLocalTime(&tm, 0)) {
    ntp = true;
    return tm.tm_hour * 3600 + tm.tm_min * 60 + tm.tm_sec;
  }
#endif
  return (offsetS + millis() / 1000) % 86400;
}

void keys() {
  if (!keysOk) return;
  uint8_t p = board.pressed();
  if (p & 1) {
    mode = (Mode)((mode + 1) % N_MODES);
    Serial.printf("Mode: %s\n", MODE_NAMES[mode]);
  }
  bool plus = p & 2, minus = p & 4;
  if (mode == CLOCK) {
    if (plus) offsetS += 3600;
    if (minus) offsetS += 60;
    if (plus || minus) offsetS %= 86400;
  } else if (mode == SPEEDRUN) {
    if (plus) {
      if (swRun) swAcc += millis() - swStart; else swStart = millis();
      swRun = !swRun;
      Serial.println(swRun ? "Speedrun: GO GO GO!" : "Speedrun: stopped.");
    }
    if (minus) { swRun = false; swAcc = 0; }
  } else {
    if (plus) hwRun = !hwRun;
    if (minus) hwLeft = min(hwLeft + 300, 99 * 60);
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  board.begin();
  keysOk = board.hasKeys();
#ifdef WIFI_SSID
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTzTime(TZ_INFO, "pool.ntp.org", "time.google.com");
  Serial.printf("Wi-Fi: connecting to %s for the time...\n", WIFI_SSID);
#else
  Serial.println("No Wi-Fi in secrets.h: set the time with + (hours) and - (minutes).");
#endif
}

void loop() {
  static uint32_t last = micros(), lastSec = 0;
  uint32_t now = micros();
  float dt = min(0.1f, (now - last) / 1e6f);
  last = now;
  T += dt;
  keys();

  int a, b;                                   // the two numbers shown: a:b
  int sod = secondsOfDay();
  if (mode == CLOCK) {
    a = sod / 3600; b = sod / 60 % 60;
    if (b == 0 && sod % 60 < 3) party = max(party, 0.1f);   // hourly wave
  } else if (mode == SPEEDRUN) {
    uint32_t ms = swAcc + (swRun ? millis() - swStart : 0);
    a = ms / 60000 % 100; b = ms / 1000 % 60;
  } else {
    if (hwRun && millis() / 1000 != lastSec && hwLeft > 0 && --hwLeft == 0) {
      party = 6;
      hwRun = false;
      Serial.println("HOMEWORK TIMER: DONE! GO PLAY OUTSIDE!");
    }
    a = hwLeft / 60; b = hwLeft % 60;
  }
  lastSec = millis() / 1000;
  if (random(20000) == 0) { glitch = 0.4f; Serial.println("...nothing to see here."); }
  int d[4] = {a / 10, a % 10, b / 10, b % 10};

  for (uint8_t i = 0; i < 4; i++) {
    Adafruit_SSD1306 &g = board[i];
    g.fillScreen(SSD1306_BLACK);
    if (d[i] != shown[i]) { prev[i] = shown[i] < 0 ? d[i] : shown[i]; shown[i] = d[i]; roll[i] = 0; }
    roll[i] = min(1.0f, roll[i] + dt * 4);
    int wave = party > 0 && party < 1 ? sinf(T * 12 - i * 1.2f) * 6 : 0;
    if (mode == HOMEWORK && party >= 1) {     // GO PLAY OUT SIDE!
      static const char *const WORDS[] = {"GO", "PLAY", "OUT", "SIDE!"};
      textCenter(g, WORDS[i], 64, 22 + sinf(T * 10 + i) * 8, 3);
    } else if (glitch > 0) {
      bigDigit(g, 32, 4, 64, 56, 11, random(10));
    } else if (roll[i] < 1) {                 // old digit rolls up, new one comes in
      int o = roll[i] * 64;
      bigDigit(g, 32, 4 - o, 64, 56, 11, prev[i]);
      bigDigit(g, 32, 68 - o, 64, 56, 11, d[i]);
    } else {
      bigDigit(g, 32, 4 + wave, 64, 56, 11, d[i]);
    }
    g.setTextSize(1);
    if (i == 0) { g.setCursor(0, 0); g.print(MODE_NAMES[mode]); }
    if (i == 3) {
      g.setCursor(104, 0);
      g.print(mode == CLOCK ? (ntp ? "NTP" : "SET") : mode == SPEEDRUN ? (swRun ? "RUN" : "") : (hwRun ? "RUN" : "||"));
    }
    board.show(i);
  }
  if (party > 0) party -= dt;
  if (glitch > 0) glitch -= dt;
}
