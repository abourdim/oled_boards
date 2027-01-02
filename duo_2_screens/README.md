<p align="center">
  <img src="../assets/logo_wdiy.svg" alt="workshop-diy" height="80">
</p>

# OLED Duo - 1 socket, 2 screens

**powered by [workshop-diy.org](https://workshop-diy.org)**

![top](top.png)

Turns any 4-pin OLED socket into two screens side by side: plug it in where the single OLED was. The plug is on a 20 mm neck, so the screens stand clear of the parts around the socket. A VL53L0X distance sensor fits on top, in the middle. Same channels as the older dual_oled_riser, so its code still works.



2 x 0.96" 128x64 SSD1306 I2C modules, all at 0x3C, on **one** I2C bus
(4 wires). An NXP PCA9546A I2C switch at
0x70 connects one screen at a time: write one byte to
the switch, then draw on 0x3C as usual.

| Screen | Switch | Channel | Byte |   |
|---|---|---|---|---|
| Right | 0x70 | 0 | 0x01 | |
| Left | 0x70 | 1 | 0x02 | |

## Size and mounting

**59.4 x 53.8 mm**, 1 mm thick, with a window milled behind every
screen to save weight.

Set these when you order, as the Gerbers do not carry them:

- **Thickness:** **1.6 mm**: the plug is at the end of a 20 mm neck, which needs the stiffness.
- **Look in the picture:** black solder mask, white silkscreen, ENIG (gold)
  finish. The window frames are bare copper; HASL makes them silver.

To mount it:

- Fit the screens in the female sockets from the parts list. Never solder them
  flat on the board: the chips sit **under a screen**.
- Screw the board down first, then plug the screens in: the top M3 holes are
  under a screen.
- Hold a finger behind each socket when you plug a screen in, as the board is
  light and bends.



## Plug it in

No wires: the board stands upright in the socket of a single OLED. One
**right-angle male header** (1x4, C91552) sits at the middle of the bottom edge,
on the front with the screens, its pins pointing down.

| Plug | Left to right, seen from the screens |
|---|---|
| P1 OLED | GND VCC SCL SDA |

- Check the order against the host's silkscreen before powering. Some hosts have
  VCC GND first: do not plug it in there.
- **Your old one-screen program shows nothing at first:** the switch starts with
  both screens off. Write 0x01 (right) or 0x02 (left) to 0x70 before drawing.
- The pins are numbered from the right (pin 1 = SDA): a right-angle header
  on the front can only point down that way. The nets follow the order above.
- A wide board is a lever on 4 pins: screw or tie it to the
  chassis through the M3 holes.

The switches are never at 0x71: the micro:bit robot's own PCA9546A sits
there, so this board can hang off one of its channels.
R1 and R2 (4k7 pull-ups) are optional: fit them only if the host has none.

## Distance sensor (optional)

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

## Firmware: 👀 Duo - Two Eyes

Two screens from one OLED socket: a pair of eyes that looks around, goes through ten moods and now and then says something, one word per eye. With a VL53L0X on top it is surprised when you come near and angry when you come too close.

`firmware/` is a standalone project for an ESP32-C3 (I2C on SDA GPIO8, SCL
GPIO9), in two versions: PlatformIO (the full demo) and ESPHome (phone and
Home Assistant control). Start the menu and follow it:

```bash
cd firmware && ./launch.sh
```

It checks and installs the tools, builds, lists the serial ports, flashes and
shows what the board says. More in [firmware/README.md](firmware/README.md).

**See every feature:** [`firmware/features.html`](https://abourdim.github.io/oled_boards/duo_2_screens/firmware/features.html)
replays the real firmware frame by frame, with chapters and the serial monitor.

## Parts (all from the workshop stock)

| Ref | Part | LCSC | Note |
|---|---|---|---|
| J1, J2 | OLED socket | C2718488 | female header 1x4, 2.54 mm |
| J3 | VL53L0X | C40877 | female header 1x6, 2.54 mm: VIN GND SCL SDA GPIO1 XSHUT |
| U1 | PCA9546APW | C149507 | NXP PCA9546APW,118 4-ch I2C switch @0x70 |
| R10 | 10k | C2930231 | RESET pull-up |
| C10 | 100nF | C314285 |  |
| C11 | 10uF | C386085 |  |
| R1, R2 | 4k7 | C17673 | optional: fit only if the host has no I2C pull-ups |
| P1 | PLUG OLED | C91552 | right-angle male header 1x4, pins down (OLED order) |

The PCA9546A is a TSSOP-16 (0.65 mm pitch): use flux and a fine tip, or
let JLCPCB assemble it.

## Code

### Arduino / ESP32 (Adafruit_SSD1306)

```cpp
#include <Wire.h>
#include <Adafruit_SSD1306.h>

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
const uint8_t SWITCHES[] = {0x70};
const uint8_t SCREENS[][2] = {{0x70, 0}, {0x70, 1}};   // {switch address, channel}
// "right", "left"

void pick(uint8_t i) {
  uint8_t sw = SCREENS[i][0];
  Wire.beginTransmission(sw);
  Wire.write(1 << SCREENS[i][1]);
  Wire.endTransmission();
}

void setup() {
  Wire.begin();
  for (uint8_t i = 0; i < 2; i++) {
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

### MicroPython (ESP32 / Pico, ssd1306.py driver)

```python
from machine import I2C, Pin
import ssd1306

i2c = I2C(0, scl=Pin(9), sda=Pin(8))        # your bus pins
SWITCHES = [0x70]
SCREENS = [(0x70, 0), (0x70, 1)]                          # (switch, channel)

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
- Compare the pins of the chips in the schematic with their datasheets.
- Have someone check the board before powering it.

## Files

- `oled_duo.kicad_pro`: open this in KiCad 9 (schematic + board)
- `oled_duo.kicad_sch`, `oled_duo.kicad_pcb`: linked, so Annotate,
  Update PCB from Schematic and DRC with schematic parity all work
- `gerbers.zip`: upload to a board maker
- `bom.csv`: parts with LCSC numbers
- `top.png`, `bottom.png`: renders
- `firmware/`: demo firmware (PlatformIO + ESPHome) with `launch.sh`

Regenerate from the folder above: `./make_board.sh duo`

![bottom](bottom.png)

---
*OLED Duo · powered by [workshop-diy.org](https://workshop-diy.org)*
