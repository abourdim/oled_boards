<p align="center">
  <img src="assets/logo_wdiy.svg" alt="workshop-diy" height="90">
</p>

# OLED boards: many 128x64 screens on one I2C bus

**powered by [workshop-diy.org](https://workshop-diy.org)**

Eight PCBs that carry several 0.96" 128x64 SSD1306 I2C OLED modules. All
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

<p>
  <img src="face3_eyes_nose/top.png" width="24%">
  <img src="face4_eyes_nose_mouth/top.png" width="24%">
  <img src="grid4_big_display/top.png" width="24%">
  <img src="robot_head_8/top.png" width="24%">
</p>
<p>
  <img src="banner_1x4/top.png" width="49%">
  <img src="clock_4digit/top.png" width="49%">
</p>
<p>
  <img src="dashboard_4gauge/top.png" width="49%">
  <img src="macropad_4key/top.png" width="49%">
</p>

The boards are compact and light: 1.2 mm margins, 5 mm rounded corners, windows
milled behind the screens, the chips hidden under a screen, and 1.2 mm thick
(choose that when you order: Gerbers do not carry the thickness). Fit the
screens in the female sockets (not soldered flat) and screw the board
down before plugging them in: some M3 holes are under a screen.

## See them animated

**[Open the live simulator](https://abourdim.github.io/oled_boards/animation/)**
([`animation/index.html`](animation/index.html)) shows all eight boards running.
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

Every board has two 4-pin plugs on the same bus:

| Plug | Pin order | Plugs into |
|---|---|---|
| P1 OLED | GND VCC SCL SDA | any OLED socket: richa ESP32-C3 boards, micro:bit robot |
| P2 SENS | VCC GND SCL SDA | a VL53L0X / GY-521 style sensor socket |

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

The board folders are generated from `firmware_src/` (shared library, demos,
ESPHome configs, `launch.sh`): edit there, then run
`python3 firmware_src/make_firmware.py`.

## Plug-in versions

Every board also comes as a plug-in version, in its `plug_in/` folder. It
stands upright like the VL53L0X riser: P1 and P2 become right-angle male
headers (C91552) on the bottom edge, pins pointing down into a straight
4-pin socket on the host, so no wires are needed. The board is 7 mm taller.
Fit one plug only, check the pin order against the host's silkscreen, and
screw or tie tall boards to the chassis through the M3 holes.

| Board | Plug-in version |
|---|---|
| Face 3 | [face3_eyes_nose/plug_in](face3_eyes_nose/plug_in) |
| Face 4 | [face4_eyes_nose_mouth/plug_in](face4_eyes_nose_mouth/plug_in) |
| Big display | [grid4_big_display/plug_in](grid4_big_display/plug_in) |
| Banner | [banner_1x4/plug_in](banner_1x4/plug_in) |
| Clock | [clock_4digit/plug_in](clock_4digit/plug_in) |
| Dashboard | [dashboard_4gauge/plug_in](dashboard_4gauge/plug_in) |
| Macro pad | [macropad_4key/plug_in](macropad_4key/plug_in) |
| Robot head | [robot_head_8/plug_in](robot_head_8/plug_in) |

## Build

```bash
./make_board.sh face3      # place, autoroute (Freerouting), pour GND, schematic, ERC, DRC
./make_board.sh face3-plug # the plug-in version, into face3_eyes_nose/plug_in
./export_all.sh            # Gerbers + renders for every board
python3 make_readme.py     # per-board READMEs
```

`build_boards.py` holds every layout (`LAYOUTS`): add one there to make a new
board. Routing runs on one CPU core at low priority.

`make_schematic.py` writes a schematic for every board and links the PCB to it,
with the same references and nets. The PCA9546A and PCF8574 symbols are in
`symbols/`, the plug footprint in `footprints/`.

---
*powered by [workshop-diy.org](https://workshop-diy.org)*
