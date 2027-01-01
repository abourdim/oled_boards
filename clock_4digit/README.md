<p align="center">
  <img src="../assets/logo_wdiy.svg" alt="workshop-diy" height="80">
</p>

# OLED Big-Digit Clock - HH:MM

**powered by [workshop-diy.org](https://workshop-diy.org)**

![top](top.png)

One big digit per screen, HH:MM, with a colon printed between the pairs and three buttons (SET, +, -) read over the same bus by a PCF8574. There is no RTC on the board: the host keeps the time (an ESP32-C3 can get it over WiFi with NTP).

**See it animated:** [live simulator](https://abourdim.github.io/oled_boards/animation/#clock).

4 x 0.96" 128x64 SSD1306 I2C modules, all at 0x3C, on **one** I2C bus
(4 wires). An NXP PCA9546A I2C switch at
0x70 connects one screen at a time: write one byte to
the switch, then draw on 0x3C as usual.

| Screen | Switch | Channel | Byte |   |
|---|---|---|---|---|
| Hours 1 | 0x70 | 0 | 0x01 | |
| Hours 2 | 0x70 | 1 | 0x02 | |
| Minutes 1 | 0x70 | 2 | 0x04 | |
| Minutes 2 | 0x70 | 3 | 0x08 | |

## Size and mounting

119 x 37.8 mm (plug-in version 119 x 38.2 mm), 5 mm rounded corners, with
windows milled behind the screens to save weight. **Order it 1.2 mm thick**: the
fab asks, the Gerbers do not say. The chips sit **under a screen**, so fit the screens in the female sockets from the parts
list: do not solder them flat on the board. Some of the four M3 holes are under
a screen too: screw the board down first, then plug the screens in.

## Plug it in

Two 4-pin plugs on the same bus. Use whichever matches your board:

| Plug | Pin order | Plugs into |
|---|---|---|
| P1 OLED | GND VCC SCL SDA | any OLED socket: richa ESP32-C3 boards, micro:bit robot |
| P2 SENS | VCC GND SCL SDA | a VL53L0X / GY-521 style sensor socket |

The switches are never at 0x71: the micro:bit robot's own PCA9546A sits
there, so this board can hang off one of its channels.
R1 and R2 (4k7 pull-ups) are optional: fit them only if the host has none.

## Firmware: ⏰ Clock - Rolling Clock

One giant digit per screen; the digits roll when they change, wave every hour and glitch now and then. SET switches CLOCK / SPEEDRUN (stopwatch) / HOMEWORK (25 min timer that ends with GO PLAY OUT SIDE!). Time from Wi-Fi, or set it with the buttons.

`firmware/` is a standalone project for an ESP32-C3 (I2C on SDA GPIO8, SCL
GPIO9), in two versions: PlatformIO (the full demo) and ESPHome (phone and
Home Assistant control). Start the menu and follow it:

```bash
cd firmware && ./launch.sh
```

It checks and installs the tools, builds, lists the serial ports, flashes and
shows what the board says. More in [firmware/README.md](firmware/README.md).

**See every feature:** [`firmware/features.html`](https://abourdim.github.io/oled_boards/clock_4digit/firmware/features.html)
replays the real firmware frame by frame, with chapters and the serial monitor.

## Plug-in version (stands up like the VL53L0X riser)

![plug-in version](plug_in/top.png)

`plug_in/` holds a second version of this board that needs no wires.
It is 7 mm taller: P1 and P2 become **right-angle male headers** (1x4,
C91552, in stock) on the bottom edge, on the front with the screens. Their
pins point down into a **straight 4-pin female socket** on the host and the
plastic body rests on the socket top, exactly like the VL53L0X riser. The
board then stands upright behind the socket, screens facing forward.

| Plug | Left to right, seen from the screens | Plugs into |
|---|---|---|
| P1 OLED | GND VCC SCL SDA | a straight OLED socket |
| P2 SENS | VCC GND SCL SDA | the VL53L0X riser socket: richa "VL53L0X raised", micro:bit robot J23 (VIN end; its last 2 pins stay empty) |

- Fit **one** plug only, the one that matches your socket, and check the
  order against the host's silkscreen before powering.
- The pins are numbered from the right (pin 1 = SDA): a right-angle header
  on the front can only point down that way. The nets follow the order above.
- A wide board is a lever on 4 pins: screw or tie it to the
  chassis through the M3 holes.
- Files: `plug_in/oled_clock_plug.kicad_pcb`, `plug_in/gerbers.zip`,
  `plug_in/bom.csv`, renders. Regenerate: `./make_board.sh clock-plug`

## Parts (all from the workshop stock)

| Ref | Part | LCSC | Note |
|---|---|---|---|
| J1, J2, J3, J4 | OLED socket | C2718488 | female header 1x4, 2.54 mm |
| U1 | PCA9546APW | C149507 | NXP PCA9546APW,118 4-ch I2C switch @0x70 |
| R10 | 10k | C2930231 | RESET pull-up |
| C10, C5 | 100nF | C314285 |  |
| C11 | 10uF | C386085 |  |
| R1, R2 | 4k7 | C17673 | optional: fit only if the host has no I2C pull-ups |
| P1 | IN OLED | C429959 | pin header, cut 4 from a 1x40 strip (OLED order) |
| P2 | IN SENS | C429959 | pin header, cut 4 from a 1x40 strip (SENS order) |
| SW1 | SET | C141873 | tactile switch 6.2x6.2 THT |
| SW2 | + | C141873 | tactile switch 6.2x6.2 THT |
| SW3 | - | C141873 | tactile switch 6.2x6.2 THT |
| U5 | PCF8574M | C5310792 | 8-bit I2C I/O expander @0x20 (keys P0..P3 to GND) |

The PCA9546A is a TSSOP-16 (0.65 mm pitch): use flux and a fine tip, or
let JLCPCB assemble it.

## Code

### Arduino / ESP32 (Adafruit_SSD1306)

```cpp
#include <Wire.h>
#include <Adafruit_SSD1306.h>

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
const uint8_t SWITCHES[] = {0x70};
const uint8_t SCREENS[][2] = {{0x70, 0}, {0x70, 1}, {0x70, 2}, {0x70, 3}};   // {switch address, channel}
// "hours 1", "hours 2", "minutes 1", "minutes 2"

void pick(uint8_t i) {
  uint8_t sw = SCREENS[i][0];
  Wire.beginTransmission(sw);
  Wire.write(1 << SCREENS[i][1]);
  Wire.endTransmission();
}

void setup() {
  Wire.begin();
  for (uint8_t i = 0; i < 4; i++) {
    pick(i);
    oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
    oled.clearDisplay();
    oled.setTextSize(2);
    oled.setTextColor(SSD1306_WHITE);
    oled.setCursor(0, 24);
    oled.print(i + 1);
    oled.display();
  }
}

void loop() {}
```

Keys (SET, +, -) are on a PCF8574 at 0x20, pins P0..P2. A pressed key reads 0:

```cpp
uint8_t readKeys() {                 // bit i set = key i pressed
  Wire.requestFrom(0x20, 1);
  return ~Wire.read() & 0x07;
}
// at start-up write 0xFF to 0x20 once so every pin is an input
```

### MicroPython (ESP32 / Pico, ssd1306.py driver)

```python
from machine import I2C, Pin
import ssd1306

i2c = I2C(0, scl=Pin(9), sda=Pin(8))        # your bus pins
SWITCHES = [0x70]
SCREENS = [(0x70, 0), (0x70, 1), (0x70, 2), (0x70, 3)]                          # (switch, channel)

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
function pick(sw: number, ch: number) {
    pins.i2cWriteNumber(sw, 1 << ch, NumberFormat.UInt8BE, false)
}
// then use any SSD1306 extension at address 0x3C
```

## Check before ordering

- Pin order of your modules: GND VCC SCL SDA (some batches swap GND/VCC).
- Print the board 1:1 and lay a module on it: header and M2 holes must line
  up (they use typical 0.96" module sizes: 27.3 x 27.8 mm, holes 1.9 mm in).
- Have someone check the board before powering it.

## Files

- `oled_clock.kicad_pro`: open this in KiCad 9 (schematic + board)
- `oled_clock.kicad_sch`, `oled_clock.kicad_pcb`: linked, so Annotate,
  Update PCB from Schematic and DRC with schematic parity all work
- `gerbers.zip`: upload to a board maker
- `bom.csv`: parts with LCSC numbers
- `top.png`, `bottom.png`: renders
- `firmware/`: demo firmware (PlatformIO + ESPHome) with `launch.sh`

Regenerate from the folder above: `./make_board.sh clock`

![bottom](bottom.png)

---
*OLED Big-Digit Clock · powered by [workshop-diy.org](https://workshop-diy.org)*
