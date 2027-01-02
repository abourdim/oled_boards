#!/usr/bin/env python3
"""Write README.md for every board folder, from the LAYOUTS in build_boards.py."""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_boards.py"), encoding="utf-8").read()
ns = {"__file__": os.path.join(HERE, "build_boards.py")}
exec(src.split("name = sys.argv[1]")[0], ns)
LAYOUTS = ns["LAYOUTS"]
fw = {"__name__": "fw", "__file__": os.path.join(HERE, "firmware_src", "make_firmware.py")}
exec(open(os.path.join(HERE, "firmware_src", "make_firmware.py"), encoding="utf-8").read(), fw)
FW = fw["BOARDS"]

ANIM = {"face3": "face-3", "face4": "face-4", "grid4": "big-display", "banner": "banner",
        "clock": "clock", "dash": "dashboard", "macro": "macro-pad", "robot8": "robot-head"}

NEW = {"hands", "duo"}                # made after TAG_V1, not in the simulator yet

ABOUT = {
    "face3": "Two eyes and a nose: a robot face from three screens.",
    "face4": "Two eyes, a nose and a mouth: a full robot face from four screens.",
    "grid4": "Four screens in a 2x2 square that act as one 256x128 display. "
             "The bottom row is mounted upside down so the glass of all four "
             "screens meets in the middle; turn it the right way up in "
             "software (`setRotation(2)` in Adafruit_SSD1306, `rotate(True)` "
             "or send 0xA0 0xC0 in MicroPython).",
    "banner": "Four screens in a row: one 512x64 strip for scrolling text, "
              "a name badge or a ticker.",
    "clock": "One big digit per screen, HH:MM, with a colon printed between "
             "the pairs and three buttons (SET, +, -) read over the same bus "
             "by a PCF8574. There is no RTC on the board: the host keeps the "
             "time (an ESP32-C3 can get it over WiFi with NTP).",
    "dash": "Four gauges, each on its own screen, with a box printed under "
            "each one to write what it shows (temperature, speed...).",
    "macro": "Four screens, each above a 12 mm key, so every key shows its "
             "own label or icon (keys 2 and 3 sit 5 mm outwards to make "
             "room for the plug). The keys are read over the same bus by "
             "a PCF8574.",
    "robot8": "A whole robot head: eyebrows, eyes, cheeks, nose and mouth on "
              "eight screens, driven by two switch chips at 0x70 and 0x72.",
    "duo": "Turns any 4-pin OLED socket into two screens side by side: plug it "
           "in where the single OLED was. The plug is on a 20 mm neck, so the "
           "screens stand clear of the parts around the socket. A VL53L0X distance "
           "sensor fits on top, in the middle. Same channels as the older "
           "dual_oled_riser, so its code still works.",
    "hands": "A robot with two eyes, a mouth and a screen in each hand: it can "
             "wave, count or play rock-paper-scissors. The face is on one "
             "switch chip (0x70), the hands are on the other (0x72).",
}


def code(name, L):
    chips = [b[2] for b in L["blocks"]]
    mods = sorted(L["mods"], key=lambda m: (m[5], m[3]))
    arr = ", ".join(f"{{0x{chips[m[5]]:02X}, {m[3]}}}" for m in mods)
    py_arr = ", ".join(f"(0x{chips[m[5]]:02X}, {m[3]})" for m in mods)
    names = ", ".join(f'"{m[0].lower()}"' for m in mods)
    other = ""
    if len(chips) > 1:
        other = ("\n  // close the other switch so only one screen hears 0x3C\n"
                 "  for (uint8_t a : SWITCHES) if (a != sw) {"
                 " Wire.beginTransmission(a); Wire.write(0); "
                 "Wire.endTransmission(); }")
    sw_list = ", ".join(f"0x{a:02X}" for a in chips)
    rot = ""
    if any(m[4] for m in L["mods"]):
        rot = ("\n    if (i >= 2) oled.setRotation(2);   "
               "// bottom row is mounted upside down")
    keys = ""
    if L.get("keys"):
        labels = ", ".join(k[0] for k in L["keys"])
        keys = f"""
Keys ({labels}) are on a PCF8574 at 0x20, pins P0..P{len(L['keys']) - 1}. A pressed key reads 0:

```cpp
uint8_t readKeys() {{                 // bit i set = key i pressed
  Wire.requestFrom(0x20, 1);
  return ~Wire.read() & 0x{(1 << len(L['keys'])) - 1:02X};
}}
// at start-up write 0xFF to 0x20 once so every pin is an input
```
"""
    return f"""### Arduino / ESP32 (Adafruit_SSD1306)

```cpp
#include <Wire.h>
#include <Adafruit_SSD1306.h>

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
const uint8_t SWITCHES[] = {{{sw_list}}};
const uint8_t SCREENS[][2] = {{{arr}}};   // {{switch address, channel}}
// {names}

void pick(uint8_t i) {{
  uint8_t sw = SCREENS[i][0];{other}
  Wire.beginTransmission(sw);
  Wire.write(1 << SCREENS[i][1]);
  Wire.endTransmission();
}}

void setup() {{
  Wire.begin();
  for (uint8_t i = 0; i < {len(mods)}; i++) {{
    pick(i);
    oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);{rot}
    oled.clearDisplay();
    oled.setTextSize(2);
    oled.setTextColor(SSD1306_WHITE);
    oled.setCursor(0, 24);
    oled.print(i + 1);
    oled.display();
  }}
}}

void loop() {{}}
```
{keys}
### MicroPython (ESP32 / Pico, ssd1306.py driver)

```python
from machine import I2C, Pin
import ssd1306

i2c = I2C(0, scl=Pin(9), sda=Pin(8))        # your bus pins
SWITCHES = [{sw_list}]
SCREENS = [{py_arr}]                          # (switch, channel)

def pick(i):
    sw, ch = SCREENS[i]
    for a in SWITCHES:
        i2c.writeto(a, bytes([1 << ch if a == sw else 0]))

oleds = []
for i in range(len(SCREENS)):
    pick(i)
    o = ssd1306.SSD1306_I2C(128, 64, i2c)
    o.text("screen %d" % (i + 1), 20, 28)
    o.show()
    oleds.append(o)
# before drawing on screen i later: pick(i); oleds[i].show()
```

### micro:bit (MakeCode)

```javascript
function pick(sw: number, ch: number) {{
    pins.i2cWriteNumber(sw, 1 << ch, NumberFormat.UInt8BE, false)
}}
// then use any SSD1306 extension at address 0x3C
```
"""


for name, L in LAYOUTS.items():
    d = os.path.join(HERE, L["folder"])
    if not os.path.isdir(d):
        continue
    chips = [b[2] for b in L["blocks"]]
    rows = []
    for lab, _, _, ch, flipped, chip in sorted(L["mods"],
                                               key=lambda m: (m[5], m[3])):
        rows.append(f"| {lab.title()} | 0x{chips[chip]:02X} | {ch} | "
                    f"0x{1 << ch:02X} |" + (" upside down |" if flipped
                                             else " |"))
    bom = list(csv.reader(open(os.path.join(d, "bom.csv"))))[1:]
    parts = {}
    for ref, val, fp, lcsc, note in bom:
        if val.startswith("OLED"):
            val = "OLED socket"
        parts.setdefault((val, lcsc, note), []).append(ref)
    plist = "\n".join(f"| {', '.join(refs)} | {v} | {lc} | {nt} |"
                      for (v, lc, nt), refs in parts.items())
    n = len(L["mods"])
    title = L["title"].split("  ")[0].title().replace("Oled", "OLED")
    sub = L["title"].split("  ")[1] if "  " in L["title"] else ""
    sim = "" if name in NEW else (
        "**See it animated:** [live simulator](https://abourdim.github.io/"
        f"oled_boards/animation/#{ANIM[name]}).")
    two = f"""No wires: the board stands upright like the VL53L0X riser. Two **right-angle
male headers** (1x4, C91552) sit at the middle of the bottom edge, on the front
with the screens. Their pins point down into a **straight 4-pin female socket**
on the host, and the plastic body rests on the socket top.

| Plug | Left to right, seen from the screens | Plugs into |
|---|---|---|
| P1 OLED | GND VCC SCL SDA | a straight OLED socket: richa ESP32-C3 boards, micro:bit robot |
| P2 SENS | VCC GND SCL SDA | the VL53L0X riser socket: richa "VL53L0X raised", micro:bit robot J23 (VIN end; its last 2 pins stay empty) |

- Fit **one** plug only, the one that matches your socket, and check the
  order against the host's silkscreen before powering.
"""
    one = """No wires: the board stands upright in the socket of a single OLED. One
**right-angle male header** (1x4, C91552) sits at the middle of the bottom edge,
on the front with the screens, its pins pointing down.

| Plug | Left to right, seen from the screens |
|---|---|
| P1 OLED | GND VCC SCL SDA |

- Check the order against the host's silkscreen before powering. Some hosts have
  VCC GND first: do not plug it in there.
- **Your old one-screen program shows nothing at first:** the switch starts with
  both screens off. Write 0x01 (right) or 0x02 (left) to 0x70 before drawing.
"""
    plug = one if L.get("one_plug") else two
    firm = f"""## Firmware: {FW[name][1]}

{FW[name][3]}

`firmware/` is a standalone project for an ESP32-C3 (I2C on SDA GPIO8, SCL
GPIO9), in two versions: PlatformIO (the full demo) and ESPHome (phone and
Home Assistant control). Start the menu and follow it:

```bash
cd firmware && ./launch.sh
```

It checks and installs the tools, builds, lists the serial ports, flashes and
shows what the board says. More in [firmware/README.md](firmware/README.md).

**See every feature:** [`firmware/features.html`](https://abourdim.github.io/oled_boards/{FW[name][0]}/firmware/features.html)
replays the real firmware frame by frame, with chapters and the serial monitor.

"""
    tof = """## Distance sensor (optional)

J3, in the middle of the top edge, takes a **VL53L0X** module (GY-VL53L0XV2,
25 x 10.7 mm, 6 pins). It is on the same four wires, at **0x29**, and does not go
through the switch: read it at any time.

| J3, left to right, seen from the screens |
|---|
| VIN GND SCL SDA GPIO1 XSHUT (the last two are not connected) |

- Solder a **straight** male header on the **back** of the module, with the sensor
  on the other side, so that it looks forward like the screens. Its pins are at
  the bottom and VIN is on the left.
- Check the names on your module against the board before powering: some modules
  have another order.
- Peel the protective film off the sensor if there is one.

"""
    md = f"""<p align="center">
  <img src="../assets/logo_wdiy.svg" alt="workshop-diy" height="80">
</p>

# {title}{' - ' + sub if sub else ''}

**powered by [workshop-diy.org](https://workshop-diy.org)**

![top](top.png)

{ABOUT[name]}

{sim}

{n} x 0.96" 128x64 SSD1306 I2C modules, all at 0x3C, on **one** I2C bus
(4 wires). An NXP PCA9546A I2C switch{'es' if len(chips) > 1 else ''} at
{' and '.join(f'0x{a:02X}' for a in chips)} connect{'' if len(chips) > 1 else 's'} one screen at a time: write one byte to
the switch, then draw on 0x3C as usual.

| Screen | Switch | Channel | Byte |   |
|---|---|---|---|---|
{chr(10).join(rows)}
{'''
Only one switch may be open at a time: write 0x00 to the other one.
''' if len(chips) > 1 else ''}
## Size and mounting

**{L['W'] - 2 * ns['TRIM']:g} x {L['H'] + L.get('top', 0) - 2 * ns['TRIM']:g} mm**, {ns['THICK']:g} mm thick, with a window milled behind every
screen to save weight.

Set these when you order, as the Gerbers do not carry them:

- **Thickness:** {"**1.6 mm**: the plug is at the end of a 20 mm neck, which needs the stiffness" if name == "duo" else "1.2 mm is the better choice for this board: it is stiffer. 1.0 mm works too" if name in ("macro", "robot8", "hands") else "1.0 mm, or 1.2 mm for a stiffer board"}.
- **Look in the picture:** black solder mask, white silkscreen, ENIG (gold)
  finish. The window frames are bare copper; HASL makes them silver.

To mount it:

- Fit the screens in the female sockets from the parts list. Never solder them
  flat on the board: the chips sit **under a screen**.
- Screw the board down first, then plug the screens in: the top M3 holes are
  under a screen.
- Hold a finger behind each socket when you plug a screen in, as the board is
  light and bends.

{"" if name in NEW else "The screens sit exactly where they were on the first boards (tag `TAG_V1`)."}

## Plug it in

{plug}- The pins are numbered from the right (pin 1 = SDA): a right-angle header
  on the front can only point down that way. The nets follow the order above.
- A {"wide" if L["W"] > L["H"] else "tall"} board is a lever on 4 pins: screw or tie it to the
  chassis through the M3 holes.

The switches are never at 0x71: the micro:bit robot's own PCA9546A sits
there, so this board can hang off one of its channels.
R1 and R2 (4k7 pull-ups) are optional: fit them only if the host has none.

{tof if L.get("tof") else ""}{firm}## Parts (all from the workshop stock)

| Ref | Part | LCSC | Note |
|---|---|---|---|
{plist}

The PCA9546A is a TSSOP-16 (0.65 mm pitch): use flux and a fine tip, or
let JLCPCB assemble it.

## Code

{code(name, L)}
## Check before ordering

- Pin order of your modules: GND VCC SCL SDA (some batches swap GND/VCC).
- Print the board 1:1 and lay a module on it: header and M2 holes must line
  up (they use typical 0.96" module sizes: 27.3 x 27.8 mm, holes 1.9 mm in).
- Compare the pins of the chips in the schematic with their datasheets.
- Have someone check the board before powering it.

## Files

- `oled_{name}.kicad_pro`: open this in KiCad 9 (schematic + board)
- `oled_{name}.kicad_sch`, `oled_{name}.kicad_pcb`: linked, so Annotate,
  Update PCB from Schematic and DRC with schematic parity all work
- `gerbers.zip`: upload to a board maker
- `bom.csv`: parts with LCSC numbers
- `top.png`, `bottom.png`: renders
- `firmware/`: demo firmware (PlatformIO + ESPHome) with `launch.sh`

Regenerate from the folder above: `./make_board.sh {name}`

![bottom](bottom.png)

---
*{title} · powered by [workshop-diy.org](https://workshop-diy.org)*
"""
    open(os.path.join(d, "README.md"), "w", encoding="utf-8").write(md)
    print("README", d)
