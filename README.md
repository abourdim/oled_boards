<p align="center">
  <img src="assets/logo_wdiy.svg" alt="workshop-diy" height="90">
</p>

# OLED boards: many 128x64 screens on one I2C bus

**powered by [workshop-diy.org](https://workshop-diy.org)**

Ten PCBs that carry several 0.96" 128x64 SSD1306 I2C OLED modules. All
modules keep their address 0x3C and share **one** I2C bus (4 wires): an NXP
PCA9546A I2C switch connects one screen at a time. Every part comes from the
workshop stock.

| Board | Screens | Extra | Folder |
|---|---|---|---|
| Face 3 | left eye, right eye, nose | | [face3_eyes_nose](face3_eyes_nose) |
| Face 4 | eyes, nose, mouth | | [face4_eyes_nose_mouth](face4_eyes_nose_mouth) |
| Big display | 2x2 = 256x128 | bottom row upside down | [grid4_big_display](grid4_big_display) |
| Banner | 1x4 = 512x64 | | [banner_1x4](banner_1x4) |
| Clock | 4 big digits HH:MM | SET + - buttons (PCF8574) | [clock_4digit](clock_4digit) |
| Dashboard | 4 gauges | write-on label boxes | [dashboard_4gauge](dashboard_4gauge) |
| Macro pad | 4 screens | a 12 mm key under each (PCF8574) | [macropad_4key](macropad_4key) |
| Robot head | brows, eyes, cheeks, nose, mouth (8) | two switches, 0x70 + 0x72 | [robot_head_8](robot_head_8) |
| Robot with hands | eyes, mouth, two hands (5) | two switches, 0x70 + 0x72 | [robot_hands_5](robot_hands_5) |
| Duo | 2 side by side | one plug: turns any 4-pin OLED socket into two screens; VL53L0X distance sensor on top | [duo_2_screens](duo_2_screens) |

![Eight boards, front and back, same scale](assets/boards.png)

## The base board: ESP32-C3 + LiPo

[base_c3_lipo](base_c3_lipo) is a stand for any of these boards: ESP32-C3
SuperMini, LiPo on top or 18650 underneath, with charger and protection
(IP5306-I2C), JST and screw terminals, two keys.

![Base board](base_c3_lipo/top.png)

The newest screen boards, the robot with hands and the duo:

![Robot with hands](robot_hands_5/top.png)
![Duo](duo_2_screens/top.png)

## Size, weight and order settings

| Board | Size (mm) | Bare board | Thickness |
|---|---|---|---|
| Face 3 | 59.4 x 66.4 | 3.9 g | 1.0 mm |
| Face 4 | 59.4 x 97.2 | 4.9 g | 1.0 mm |
| Big display | 57.5 x 64 | 4.5 g | 1.0 mm |
| Banner | 115.1 x 34.6 | 4.4 g | 1.0 mm |
| Clock | 122.1 x 37.2 | 5.5 g | 1.0 mm |
| Dashboard | 59.5 x 75.4 | 5.7 g | 1.0 mm |
| Macro pad | 119.6 x 43 | 7.3 g | better 1.2 mm: you press on it |
| Robot head | 89.3 x 127 | 9.3 g | better 1.2 mm: long arms |
| Robot with hands | 105.8 x 65.4 | 6.6 g | better 1.2 mm: wide arms |
| Duo | 59.4 x 53.8 | 3.0 g | **1.6 mm**: the plug is on a 20 mm tongue |

Weights are calculated for FR4 at 1.0 mm, without parts or screens.

Upload a board's `gerbers.zip` and set these by hand, as Gerbers do not carry
them:

| Setting | Value | Why |
|---|---|---|
| Layers | 2 | |
| Thickness | 1.0 mm (or 1.2 mm, see above) | weight |
| Solder mask | black | the look in the picture; any colour works |
| Silkscreen | white | |
| Surface finish | ENIG (gold) | the window frames are bare copper; HASL makes them silver |

## Put one together

1. Solder the chips and small parts first, then the female sockets and the
   **one** plug that matches your host.
2. Screw the board down: the top M3 holes end up under a screen.
3. Plug the screens into the sockets, with a finger behind each one: the board
   is light and bends. Never solder a screen flat on the board, the chips sit
   underneath.

On the first eight boards the screens sit exactly where they were in `TAG_V1`;
only the board around them got smaller and lighter.

## See them animated

**[Open the live simulator](https://abourdim.github.io/oled_boards/animation/)**
([`animation/index.html`](animation/index.html)) shows eight of the boards
running (the robot with hands and the duo have their own replay, see Firmware below).
Pick a board and a demo: robot expressions, starfield and Pong on the 2x2
display, scrolling text on the banner, a working clock with clickable buttons,
live gauges, a macro pad with clickable keys. Every screen redraws only as fast
as a real I2C bus can send it, so you can judge how smooth each board will be
at 100 kHz, 400 kHz or 1 MHz before building it.

## How it works

Write one byte to the switch, then draw on 0x3C as usual:
channel 0 = `0x01`, 1 = `0x02`, 2 = `0x04`, 3 = `0x08`, none = `0x00`.
Each board's README has the channel table and code for Arduino, MicroPython
and micro:bit.

## Plugs

Every board stands upright like the VL53L0X riser, with no wires: right-angle
male headers (C91552) at the middle of the bottom edge, pins pointing down into
a straight 4-pin socket on the host. Two plugs, same bus:

| Plug | Left to right, seen from the screens | Plugs into |
|---|---|---|
| P1 OLED | GND VCC SCL SDA | any straight OLED socket: richa ESP32-C3 boards, micro:bit robot |
| P2 SENS | VCC GND SCL SDA | a VL53L0X / GY-521 style sensor socket |

Fit one plug only, check the pin order against the host's silkscreen, and
screw or tie tall boards to the chassis through the M3 holes.

The switches use 0x70 and 0x72, never 0x71, where the micro:bit robot's own
PCA9546A sits.

## Firmware

Every board folder has a standalone `firmware/` project for an ESP32-C3 (I2C
on SDA GPIO8, SCL GPIO9) with a fun demo that shows what the board can do,
in two versions: PlatformIO (Arduino C++, runs by itself) and ESPHome
(controlled from a phone or Home Assistant). In any board folder:

```bash
cd firmware && ./launch.sh
```

The menu checks and installs the tools, builds, lists the serial ports,
flashes and shows what the board says. Each `features.html` replays the real
firmware frame by frame (compiled for a PC by `firmware_src/sim/make_pages.py`),
with chapters, the serial monitor, the ESPHome controls and the build size.

| Board | Demo | Every feature |
|---|---|---|
| Face 3 | The Fly: the eyes chase a fly until it lands on the nose... ACHOO! | [features.html](https://abourdim.github.io/oled_boards/face3_eyes_nose/firmware/features.html) |
| Face 4 | Joke Bot: tells jokes over its mouth and laughs at them | [features.html](https://abourdim.github.io/oled_boards/face4_eyes_nose_mouth/firmware/features.html) |
| Big display | Arcade Wall: hyperspace, robot Pong, Game of Life, hacker rain, LEVEL UP! | [features.html](https://abourdim.github.io/oled_boards/grid4_big_display/firmware/features.html) |
| Banner | Mega Ticker: giant messages, a robot runner game, disco equalizer | [features.html](https://abourdim.github.io/oled_boards/banner_1x4/firmware/features.html) |
| Clock | Rolling Clock: rolling digits, speedrun stopwatch, homework timer | [features.html](https://abourdim.github.io/oled_boards/clock_4digit/firmware/features.html) |
| Dashboard | Robot Vital Signs: chip temperature, memory, pizza level, boredom meter | [features.html](https://abourdim.github.io/oled_boards/dashboard_4gauge/firmware/features.html) |
| Macro pad | Whack-a-Bot: reaction game with a saved high score, reaction board | [features.html](https://abourdim.github.io/oled_boards/macropad_4key/firmware/features.html) |
| Robot head | Drama Robot: 8 screens of emotions with subtitles | [features.html](https://abourdim.github.io/oled_boards/robot_head_8/firmware/features.html) |
| Robot with hands | Rock Paper Robot: waves, counts on its fingers, rock-paper-scissors, high five | [features.html](https://abourdim.github.io/oled_boards/robot_hands_5/firmware/features.html) |
| Duo | Two Eyes: ten moods, a word per eye, and it reacts when you come close (VL53L0X) | [features.html](https://abourdim.github.io/oled_boards/duo_2_screens/firmware/features.html) |

The board folders are generated from `firmware_src/` (shared library, demos,
ESPHome configs, `launch.sh`): edit there, then run
`python3 firmware_src/make_firmware.py`.

## Build

```bash
./make_board.sh face3      # place, autoroute (Freerouting), pour GND, schematic, ERC, DRC
./export_all.sh            # Gerbers + renders for every board
python3 make_readme.py     # per-board READMEs
./make_base.sh             # the ESP32-C3 + LiPo base board
```

`build_boards.py` holds every layout (`LAYOUTS`): add one there to make a new
board. Routing runs on one CPU core at low priority.

`make_schematic.py` writes a schematic for every board and links the PCB to it,
with the same references and nets. The PCA9546A and PCF8574 symbols are in
`symbols/`, the plug footprint in `footprints/`.

## Versions

| Version | How to get it |
|---|---|
| Current: featherweight, black and gold | `main` |
| First boards: larger, 1.6 mm, wired and plug-in | `git switch --detach TAG_V1` |

`git log` has every step in between.

---
*powered by [workshop-diy.org](https://workshop-diy.org)*
