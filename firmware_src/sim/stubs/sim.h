// Shared state of the PC simulator (time, keys, captured screens, serial log).
#pragma once
#include <cstdint>
#include <cstdio>
namespace sim {
extern uint64_t now_us;          // simulated clock
extern bool keys_present;        // is there a PCF8574 at 0x20?
extern uint8_t keys_down;        // keys held now (bit i = key i)
extern FILE *log_file;
struct Shot { uint8_t px[128 * 64 / 8]; bool inverted; };
extern Shot screens[8];          // last picture sent to each screen
extern int n_screens;
}
