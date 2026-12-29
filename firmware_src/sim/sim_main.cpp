// PC simulator: runs a demo's real setup()/loop() with a simulated clock and
// records every picture the screens get, plus everything printed on Serial.
//
//   sim SCRIPT FRAMES LOG
//
// Script commands (one per line, # = comment):
//   fps F            loops per simulated second (default 12.5)
//   keys on|off      is the PCF8574 key chip there (before the first run)
//   chapter TITLE    a chapter starts here (shown in the page)
//   run S            run S seconds and record them
//   skip S           run S seconds without recording (fast-forward)
//   press MASK       press keys MASK for one loop, then release (recorded if the last run/skip was)
//   presses MASK N   N presses
//   hold MASK S      hold keys MASK for S seconds
// FRAMES: per recorded loop: uint32 time_ms, uint8 inverted bits, uint8 keys held, then 1024
// bytes per screen (128x64, row-major, MSB first).
#include "Arduino.h"
#include "Wire.h"

namespace sim {
uint64_t now_us = 1000000;
bool keys_present = false;
uint8_t keys_down = 0;
FILE *log_file = nullptr;
Shot screens[8];
int n_screens = 0;
}  // namespace sim

TwoWire Wire;
HardwareSerial Serial;
EspClass ESP;

static uint64_t rng = 0x2545F4914F6CDD1DULL;
static uint32_t xr() {
  rng ^= rng << 13;
  rng ^= rng >> 7;
  rng ^= rng << 17;
  return (uint32_t)rng;
}
long random(long n) { return n > 0 ? (long)(xr() % (uint32_t)n) : 0; }
long random(long a, long b) { return b > a ? a + random(b - a) : a; }
void randomSeed(unsigned long s) { if (s) rng = s * 2654435761ULL + 1; }
uint32_t esp_random() { return xr(); }
float temperatureRead() { return 38.5f + 3 * sinf(millis() / 9000.0f) + (xr() % 100) / 100.0f; }
uint32_t EspClass::getFreeHeap() { return 251000 - (millis() / 40) % 4000 + xr() % 600; }
size_t HardwareSerial::write(uint8_t c) {
  if (c == '\n' || n_ >= 250) {
    line_[n_] = 0;
    if (sim::log_file) fprintf(sim::log_file, "%lu\t%s\n", millis(), line_);
    n_ = 0;
  } else if (c != '\r') {
    line_[n_++] = c;
  }
  return 1;
}

void setup();
void loop();

static FILE *frames;
static double fps = 12.5;
static bool started = false, recording = true;
static long n_frames = 0;

static void step() {
  if (!started) {
    started = true;
    setup();
  }
  sim::now_us += (uint64_t)(1e6 / fps);
  loop();
  if (!recording) return;
  uint32_t t = millis();
  uint8_t inv = 0;
  for (int i = 0; i < sim::n_screens; i++) inv |= sim::screens[i].inverted << i;
  fwrite(&t, 4, 1, frames);
  fwrite(&inv, 1, 1, frames);
  fwrite(&sim::keys_down, 1, 1, frames);
  for (int i = 0; i < sim::n_screens; i++) fwrite(sim::screens[i].px, 1, 1024, frames);
  n_frames++;
}

static void steps(double s) {
  for (long k = lround(s * fps); k > 0; k--) step();
}

int main(int argc, char **argv) {
  if (argc < 4) {
    fprintf(stderr, "usage: sim SCRIPT FRAMES LOG\n");
    return 2;
  }
  FILE *sc = fopen(argv[1], "r");
  frames = fopen(argv[2], "wb");
  sim::log_file = fopen(argv[3], "w");
  if (!sc || !frames || !sim::log_file) return 1;
  char line[256];
  while (fgets(line, sizeof line, sc)) {
    line[strcspn(line, "\r\n")] = 0;
    char cmd[32] = "";
    double a = 0, b = 0;
    unsigned mask = 0;
    if (sscanf(line, "%31s", cmd) != 1 || cmd[0] == '#') continue;
    const char *rest = line + strlen(cmd);
    while (*rest == ' ') rest++;
    if (!strcmp(cmd, "fps")) fps = atof(rest);
    else if (!strcmp(cmd, "keys")) sim::keys_present = !strcmp(rest, "on");
    else if (!strcmp(cmd, "chapter")) fprintf(sim::log_file, "%lu\t@chapter %s\n", started ? millis() + (unsigned long)(1000 / fps) : 1000 + (unsigned long)(1000 / fps), rest);
    else if (!strcmp(cmd, "run")) { recording = true; steps(atof(rest)); }
    else if (!strcmp(cmd, "skip")) { recording = false; steps(atof(rest)); }
    else if (!strcmp(cmd, "press") && sscanf(rest, "%u", &mask) == 1) {
      sim::keys_down = mask; step(); sim::keys_down = 0; step();
    } else if (!strcmp(cmd, "presses") && sscanf(rest, "%u %lf", &mask, &a) == 2) {
      for (int k = 0; k < (int)a; k++) { sim::keys_down = mask; step(); sim::keys_down = 0; step(); }
    } else if (!strcmp(cmd, "hold") && sscanf(rest, "%u %lf", &mask, &b) == 2) {
      sim::keys_down = mask; steps(b); sim::keys_down = 0;
    } else fprintf(stderr, "unknown script line: %s\n", line);
  }
  fprintf(stderr, "%ld frames, %d screens\n", n_frames, sim::n_screens);
  fclose(frames);
  fclose(sim::log_file);
  return 0;
}
