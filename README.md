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

## See them animated

[`animation/index.html`](animation/index.html) is a live simulator of all eight
boards: open it in a browser (download the repo, or one file, and double-click it).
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

## Build

```bash
./make_board.sh face3      # place, autoroute (Freerouting), pour GND, DRC
./export_all.sh            # Gerbers + renders for every board
python3 make_readme.py     # per-board READMEs
```

`build_boards.py` holds every layout (`LAYOUTS`): add one there to make a new
board. Routing runs on one CPU core at low priority.

---
*powered by [workshop-diy.org](https://workshop-diy.org)*
