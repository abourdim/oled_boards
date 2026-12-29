<p align="center">
  <img src="../../assets/logo_wdiy.svg" alt="workshop-diy" height="70">
</p>

# 📊 Dashboard - Robot Vital Signs - firmware

**powered by [workshop-diy.org](https://workshop-diy.org)**

Two real gauges (the chip's temperature, free memory with a history line) and two very important fake ones: PIZZA LEVEL (NOM NOM refills) and the BOREDOM METER (at 100 % it does a barrel roll).

**See every feature:** [`features.html`](https://abourdim.github.io/oled_boards/dashboard_4gauge/firmware/features.html)
replays the real firmware frame by frame, with chapters, the serial monitor,
the ESPHome controls and the build size. It also works offline: open the file
in a browser, or choose menu 9.

Everything for this board is in this folder: copy it anywhere and it still
builds. It runs on an ESP32-C3 (richa boards, ESP32-C3 SuperMini...) with the
board on its I2C pins: **SDA GPIO8, SCL GPIO9**.

## Quick start

```bash
./launch.sh
```

| Menu | What it does |
|---|---|
| 1 Check install | Python, PlatformIO, ESPHome, USB permission, disk space, boards plugged in |
| 2 Install | PlatformIO (and ESPHome if you want) in their own folders |
| 3 Pick a builder | PlatformIO (the full demo) or ESPHome (phone / Home Assistant) |
| 4 Wi-Fi settings | for the ESPHome version |
| 5 Build | compile |
| 6 List serial ports | which USB boards are plugged in |
| 7 Flash | build and upload to the board |
| 8 Monitor | see what the board says (it narrates the show!) |
| 9 Features | open `features.html`: every feature, replayed from the real firmware |
| 10 Clean | delete the build folders |

One step at a time also works: `./launch.sh flash`, `./launch.sh monitor`.
On a hot laptop builds use one core (`JOBS=1`); on a desktop try `JOBS=4 ./launch.sh build`.

## Two versions

| | PlatformIO (`src/main.cpp`) | ESPHome (`esphome/dash.yaml`) |
|---|---|---|
| What | the full fun demo above | real gauges: chip temperature, Wi-Fi signal, free memory (+ boredom) |
| Wi-Fi | not needed | needed (or its own hotspot to set it up) |
| Control | it runs by itself | web page `http://oled-dash.local`, Home Assistant |

## Files

- `src/main.cpp`: the demo - read it, change the texts, make it yours
- `lib/OledBoards/`: talks to the I2C switches and the screens (+ the cartoon face)
- `esphome/`: the ESPHome version (`oled_fun.h` is made from the library by `make_oled_fun.py`)
- `features.html`: the replay of every feature (made by `firmware_src/sim/make_pages.py`)
- `launch.sh`: the menu
- `platformio.ini`: the PlatformIO settings (pins, libraries)

---
*📊 Dashboard - Robot Vital Signs · powered by [workshop-diy.org](https://workshop-diy.org)*
