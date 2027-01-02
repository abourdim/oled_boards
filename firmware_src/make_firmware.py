#!/usr/bin/env python3
"""Writes a standalone firmware/ folder into every board folder.

Each board folder then holds everything it needs (PlatformIO project, ESPHome
config, the drawing library, launch.sh), so it can be copied, built and
flashed on its own. Edit the sources here, then run:  python3 make_firmware.py

    demos/<board>.cpp        the PlatformIO demo        -> firmware/src/main.cpp
    lib/OledBoards/          switches, screens, face    -> firmware/lib/OledBoards/
    esphome/<board>.yaml     the ESPHome version        -> firmware/esphome/
    launch.sh                the menu (@BOARD@ ...)     -> firmware/launch.sh
Your Wi-Fi files (include/secrets.h, esphome/secrets.yaml) and build folders
in the board folders are left alone.
"""
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# id: (folder, menu label, simulator tab, what the demo does)
BOARDS = {
    "face3": ("face3_eyes_nose", "😵 Face 3 - The Fly", "face-3",
              "A fly buzzes around the face: the eyes follow it from screen to screen, it lands on "
              "the nose, the robot goes cross-eyed and... ACHOO! Then it is happy, then it falls "
              "asleep with a snot bubble."),
    "face4": ("face4_eyes_nose_mouth", "😂 Face 4 - Joke Bot", "face-4",
              "Tells (terrible) jokes: the joke scrolls over the mouth while it talks, a dramatic "
              "pause, the punchline, then it laughs at its own joke. Every 4th joke nobody laughs: "
              "sad, then angry. TOUGH CROWD!"),
    "grid4": ("grid4_big_display", "🕹️ Big display - Arcade Wall", "big-display",
              "Four screens = one 256x128 picture. Scenes of 15 s: hyperspace, robot Pong with "
              "trash talk, alien bacteria (Game of Life), hacker rain, and a bouncing LEVEL UP! "
              "that celebrates when it hits a corner."),
    "banner": ("banner_1x4", "📢 Banner - Mega Ticker", "banner",
               "Four screens = one 512x64 strip. Giant scrolling messages (change them in "
               "src/main.cpp), a robot running and jumping over piles of homework, and disco mode "
               "with a 32-band equalizer."),
    "clock": ("clock_4digit", "⏰ Clock - Rolling Clock", "clock",
              "One giant digit per screen; the digits roll when they change, wave every hour and "
              "glitch now and then. SET switches CLOCK / SPEEDRUN (stopwatch) / HOMEWORK (25 min "
              "timer that ends with GO PLAY OUT SIDE!). Time from Wi-Fi, or set it with the buttons."),
    "dash": ("dashboard_4gauge", "📊 Dashboard - Robot Vital Signs", "dashboard",
             "Two real gauges (the chip's temperature, free memory with a history line) and two "
             "very important fake ones: PIZZA LEVEL (NOM NOM refills) and the BOREDOM METER "
             "(at 100 % it does a barrel roll)."),
    "macro": ("macropad_4key", "🔨 Macro pad - Whack-a-Bot", "macro-pad",
              "An angry robot pops up on a screen: hit the key under it, fast! Faster every hit, "
              "3 lives, high score kept in flash. Hold keys 1 + 4 for the reaction board "
              "(GG, LOL, BRB, RAGE). No keys fitted? It plays a demo by itself."),
    "robot8": ("robot_head_8", "🎭 Robot head - Drama Robot", "robot-head",
               "Eight screens of pure drama: a message about homework, tears, anger, checking the "
               "calendar, joy (it is for next year!), a disco victory dance, dizziness and sleep. "
               "Subtitles on the mouth."),
    "duo": ("duo_2_screens", "👀 Duo - Two Eyes", "robot-head",
            "Two screens from one OLED socket: a pair of eyes that looks around, goes through ten "
            "moods and now and then says something, one word per eye. With a VL53L0X on top it is "
            "surprised when you come near and angry when you come too close."),
    "hands": ("robot_hands_5", "✋ Robot with hands - Rock Paper Robot", "robot-head",
              "Waves hello, counts to ten on its fingers, plays rock-paper-scissors against itself "
              "(left hand against right hand, first to 2), gives you a high five, then falls asleep. "
              "Show your own hand when it says SHOOT! and you can play too."),
}
FACES = {"face3", "face4", "robot8", "hands", "duo"}

PIO_INI = """; {label} - demo firmware for ESP32-C3 (richa boards, ESP32-C3 SuperMini...)
;
; Easiest: ./launch.sh (menu: check, install, build, flash, serial ports, monitor)
; By hand:  pio run                  build
;           pio run -t upload        flash
;           pio device monitor       watch what it says
;
; I2C pins: SDA GPIO8, SCL GPIO9 - change PIN_SDA / PIN_SCL if your board differs.

[platformio]
default_envs = {id}

[env:{id}]
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
framework = arduino
board = esp32-c3-devkitm-1
board_build.flash_mode = dio
monitor_speed = 115200
build_flags =
    -DARDUINO_USB_MODE=1          ; native USB-C of the C3
    -DARDUINO_USB_CDC_ON_BOOT=1   ; Serial = USB
    -DCORE_DEBUG_LEVEL=0
    -DPIN_SDA=8
    -DPIN_SCL=9
    -DI2C_HZ=400000
lib_deps =
    adafruit/Adafruit GFX Library@^1.12.1
    adafruit/Adafruit SSD1306@^2.5.13
"""

README = """<p align="center">
  <img src="../../assets/logo_wdiy.svg" alt="workshop-diy" height="70">
</p>

# {label} - firmware

**powered by [workshop-diy.org](https://workshop-diy.org)**

{what}

**See every feature:** [`features.html`](https://abourdim.github.io/oled_boards/{folder}/firmware/features.html)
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
| 4 Wi-Fi settings | {wifi} |
| 5 Build | compile |
| 6 List serial ports | which USB boards are plugged in |
| 7 Flash | build and upload to the board |
| 8 Monitor | see what the board says (it narrates the show!) |
| 9 Features | open `features.html`: every feature, replayed from the real firmware |
| 10 Clean | delete the build folders |

One step at a time also works: `./launch.sh flash`, `./launch.sh monitor`.
On a hot laptop builds use one core (`JOBS=1`); on a desktop try `JOBS=4 ./launch.sh build`.

## Two versions

| | PlatformIO (`src/main.cpp`) | ESPHome (`esphome/{id}.yaml`) |
|---|---|---|
| What | the full fun demo above | {esphome} |
| Wi-Fi | {pio_wifi} | needed (or its own hotspot to set it up) |
| Control | {pio_ctl} | web page `http://oled-{id}.local`, Home Assistant |

## Files

- `src/main.cpp`: the demo - read it, change the texts, make it yours
- `lib/OledBoards/`: talks to the I2C switches and the screens (+ the cartoon face)
- `esphome/`: the ESPHome version (`oled_fun.h` is made from the library by `make_oled_fun.py`)
- `features.html`: the replay of every feature (made by `firmware_src/sim/make_pages.py`)
- `launch.sh`: the menu
- `platformio.ini`: the PlatformIO settings (pins, libraries)

---
*{label} · powered by [workshop-diy.org](https://workshop-diy.org)*
"""

ESPHOME_WHAT = {
    "face3": "pick the mood from a phone, auto drama, a Sneeze button",
    "face4": "moods + type a sentence: it scrolls over the mouth while it talks",
    "grid4": "starfield, bouncing text you choose, Game of Life",
    "banner": "your message (from a phone or Home Assistant), disco mode",
    "clock": "internet time, the same SET / + / - modes",
    "dash": "real gauges: chip temperature, Wi-Fi signal, free memory (+ boredom)",
    "macro": "a Home Assistant control pad: each key sends an event, labels you choose",
    "robot8": "pick the mood from a phone, auto drama, a Sneeze button",
    "duo": "pick the mood from a phone, auto drama, a Sneeze button, the distance",
    "hands": "pick the mood and what each hand shows, wave, or play against your phone",
}


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main():
    subprocess.run(["python3", os.path.join(HERE, "esphome", "make_oled_fun.py")], check=True)
    template = open(os.path.join(HERE, "launch.sh"), encoding="utf-8").read()
    for bid, (folder, label, anim, what) in BOARDS.items():
        out = os.path.join(ROOT, folder, "firmware")
        os.makedirs(out, exist_ok=True)
        j = lambda *p: os.path.join(out, *p)
        open(j("platformio.ini"), "w").write(PIO_INI.format(id=bid, label=label)
                                          + ("    pololu/VL53L0X@^1.3.1\n" if bid == "duo" else ""))
        copy(os.path.join(HERE, "demos", bid + ".cpp"), j("src", "main.cpp"))
        for f in os.listdir(os.path.join(HERE, "lib", "OledBoards", "src")):
            copy(os.path.join(HERE, "lib", "OledBoards", "src", f), j("lib", "OledBoards", "src", f))
        if bid == "hands":
            for dst in (("lib", "Hands", "src"), ("esphome",)):
                copy(os.path.join(HERE, "lib", "Hands", "src", "Hand.h"), j(*dst, "Hand.h"))
            copy(os.path.join(HERE, "esphome", "hands_fun.h"), j("esphome", "hands_fun.h"))
        if bid == "clock":
            copy(os.path.join(HERE, "include", "secrets.h.example"), j("include", "secrets.h.example"))
        e = os.path.join(HERE, "esphome")
        for f in ["oled_fun.h", "boards_fun.h", "make_oled_fun.py", "secrets.yaml.example", bid + ".yaml"]:
            copy(os.path.join(e, f), j("esphome", f))
        copy(os.path.join(e, "common", "base.yaml"), j("esphome", "common", "base.yaml"))
        if bid in FACES:
            copy(os.path.join(e, "common", "face_controls.yaml"), j("esphome", "common", "face_controls.yaml"))
        sh = template.replace("@BOARD@", bid).replace("@LABEL@", label).replace("@ANIM@", anim)
        open(j("launch.sh"), "w", encoding="utf-8").write(sh)
        os.chmod(j("launch.sh"), 0o755)
        copy(os.path.join(HERE, ".gitignore"), j(".gitignore"))
        open(j("README.md"), "w", encoding="utf-8").write(README.format(
            id=bid, folder=folder, label=label, what=what, esphome=ESPHOME_WHAT[bid],
            wifi=("for the clock's time (PlatformIO) and for ESPHome" if bid == "clock" else "for the ESPHome version"),
            pio_wifi=("optional, for the time" if bid == "clock" else "not needed"),
            pio_ctl=("SET / + / - buttons" if bid in ("clock",) else "the 4 keys" if bid == "macro" else "it runs by itself")))
        print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
