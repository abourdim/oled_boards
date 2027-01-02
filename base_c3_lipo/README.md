<p align="center">
  <img src="../assets/logo_wdiy.svg" alt="workshop-diy" height="80">
</p>

# OLED Base - ESP32-C3 + LiPo

**powered by [workshop-diy.org](https://workshop-diy.org)**

![top](top.png)

A stand, a brain and a battery for every OLED board: an ESP32-C3 SuperMini, a
LiPo on top with its charger (or an 18650 underneath), and two sockets the OLED
boards stand in. Parts of the same function sit together in a printed, named
outline. **88 x 68 mm**, order it 1.2 mm thick (1.6 mm if you want it stiffer). Not built yet: read "Check before ordering".

## What is on it

| | |
|---|---|
| Brain | ESP32-C3 SuperMini on two 1x8 female headers |
| Battery, **one** of | a 1-cell LiPo, **2000 mAh or more**, on the JST PH plug (J2) or the Phoenix screw terminal (J3); or an 18650 in the holder under the board (BT1) |
| Charger | IP5306-I2C, up to 2 A from its own USB-C port; the board works while it charges |
| 5 V | IP5306 boost, through the ON / OFF slide switch (about 4.7 V after the diode) |
| 3.3 V | AP2112K, 600 mA, for the screens |
| Protection | over-charge, over-discharge, short circuit (DW01A + FS8205A), battery plugged in backwards (P-FET) |
| Sockets | OLED (GND VCC SCL SDA) and SENS (VCC GND SCL SDA) |
| Ports | JST PH: GPIO4 + 3.3 V, GPIO10 + 5 V (servo, LED strip). Screw terminal: 5V GND 3V3. Header: GPIO20 / 21 |
| Keys | A, B, and KEY to wake the 5 V |
| Lights | CABLE (red): charging cable in. ON (green): 3.3 V is on |

## Stand an OLED board in it

Plug P1 goes in OLED, plug P2 in SENS. The board is centred either way. Here
you **may fit both plugs**: the two sockets carry the same bus in the right
order, and eight pins hold a tall board better than four. Screens look to the
front, over the battery.

## Battery: read this first

- **Check + and - before you plug it in.** JST PH batteries are sold with both
  polarities. Here + is on the right, as printed. The board survives a reversed
  battery, but it will not work.
- **One battery only:** J2, J3 and the 18650 holder are joined. Two batteries
  at once would push current into each other, which can start a fire.
- **2000 mAh or more.** The chip charges at up to 2 A by itself. The firmware
  lowers that to 1 A once it runs, but not while the switch is OFF. A small
  battery charged at 2 A can overheat.
- The LiPo goes on top, in the printed frame (34 x 52 mm at most, 10 mm thick),
  on foam tape with a strap through the two slots. An OLED board's lowest screen
  should clear a 10 mm battery: try it with yours before you fix it down.
- **18650 instead:** solder one holder under the board, MYOUNG BH-18650-A1AJ006
  (C5290175, flat tabs in the long slots) **or** BH-18650-A1BJ033 (C49215505,
  round pins). The two footprints overlap, so either fits. Use standoffs of 20 mm
  or more, and the + and - printed next to the holder.
- Do not leave it charging alone the first times.

## Turning it on

1. Slide the switch to ON. Nothing? Press KEY: that wakes the charger chip.
2. OFF cuts the 5 V and 3.3 V. The battery still charges.

The IP5306 stops its 5 V after about 32 s when less than 45 mA flows. A board
with few screens can be that light, so **the firmware must tell it to stay on**:

```cpp
#include <OledBase.h>
OledBase base;
void setup() { base.begin(1.0f); }    // 5 V stays on, charge at 1 A at most
```

Copy `firmware/lib/OledBase` into the `lib/` of any OLED board's firmware and
add those lines: the pins (SDA 8, SCL 9) already match.

## Two USB ports

| Port | For |
|---|---|
| on the SuperMini | programming; also runs the board, does not charge |
| CHARGE, on the back edge | charging, 5 V only |

Both can be plugged in together: a diode keeps them apart.

## Pins

| GPIO | Use |
|---|---|
| 0 | battery voltage / 2 |
| 1, 3 | keys A, B (0 = pressed) |
| 4, 10 | ports J7 (3.3 V), J8 (5 V) |
| 6, 7 | IP5306 SDA, SCL (address 0x75) |
| 8, 9 | screens SDA, SCL, 4k7 pull-ups |
| 20, 21 | header J9, RX and TX |
| 2, 5 | free, on the module only |

The IP5306 is not on the screens' bus on purpose: with no battery it has no
supply and would hold that bus down.

## Firmware: Plug and See

`firmware/` finds by itself which OLED board is plugged in, shows the battery on
every screen, numbers the screens (key A) and lights every pixel (key B).

```bash
cd firmware && pio run -t upload && pio device monitor
```

## Parts

| Ref | Part | LCSC | Note |
|---|---|---|---|
| J1 | USB-C CHARGE | C283540 | charging only, 5 V |
| R1, R2 | 5k1 | C27834 |  |
| C1, C2, C7, C8, C12, C13 | 10uF | C386085 |  |
| R3, R7 | 2R | C723591 | damps the cable's ringing |
| U2 | IP5306-I2C | C488349 | INJOINIC IP5306-I2C, address 0x75 (not the plain IP5306) |
| L1 | 1uH | C135299 | SMNR6045-1R0M, 9.85 A saturation |
| R4 | 10k | C2930231 |  |
| SW2 | KEY | C388883 | short press wakes the boost, double or long press stops it |
| R5, R6 | 2k4 | C17526 |  |
| C3, C4, C5, C6, C11 | 22uF | C29277 |  |
| J2 | LiPo | C173752 | JST PH 2.0 mm, + is pin 1: check your battery's plug |
| J3 | LiPo | C5188442 | screw terminal, same as J2: use one of them |
| BT1 | 18650 | C5290175 | under the board: BH-18650-A1AJ006 or BH-18650-A1BJ033 (C49215505), instead of the LiPo |
| Q1, Q3 | AO3401A | C347476 | blocks a battery plugged in backwards; load switch |
| Q2 | FS8205A | C16052 |  |
| U3 | DW01A | C351410 | over-charge, over-discharge and short-circuit protection |
| R8 | 100 | C17408 |  |
| C9, C10, C14 | 100nF | C314285 |  |
| R9, R15, R16 | 1k | C17513 |  |
| R10, R11, R12 | 100k | C149504 | battery voltage / 2 |
| SW1 | ON/OFF | C393937 | slide switch |
| D1 | SK34 | C174040 | keeps the SuperMini's USB out of the boost |
| U4 | AP2112K-3.3 | C51118 | 3.3 V, 600 mA |
| U1 | ESP32-C3_SuperMini | - | on two 1x8 female headers (C429957) |
| R13, R14 | 4k7 | C17673 |  |
| J4 | OLED | C2718488 | socket for plug P1 of an OLED board |
| J5 | SENS | C2718488 | socket for plug P2, or a VL53L0X / GY-521 style sensor |
| J6 | POWER OUT | C557686 | screw terminal |
| J7 | PORT 3V3 | C157929 | JST PH: sensor, GPIO4 |
| J8 | PORT 5V | C157929 | JST PH: servo or LED strip, GPIO10 |
| J9 | UART | C2337 | GPIO20 / GPIO21 |
| SW3 | A | C412375 | pressed = 0 |
| SW4 | B | C412375 | pressed = 0 |
| D2 | USB | C7496834 | red: charging cable in |
| D3 | ON | C7496832 | green: the 3.3 V rail is on |

Also: two 1x8 female headers (C429957) for the SuperMini, four M3 standoffs.
It must be the **IP5306-I2C** (C488349); the plain IP5306 has no I2C.

## Check before ordering

- Compare the pins of every chip in [schematic.pdf](schematic.pdf) with its
  data sheet, the IP5306-I2C first.
- Print the board 1:1 and lay your parts on it, above all the SuperMini, the
  slide switch and the keys.
- Slide switch: check with a meter that ON joins the middle pin to the pin on
  the ON side. If yours works the other way round, ON and OFF are swapped.
- First power-up: no battery and no SuperMini, charger cable in, and measure
  5 V and 3.3 V at the OUT terminal (press KEY). Then add the battery.

## Files

- `oled_base.kicad_pro`: open this in KiCad 9
- `gerbers.zip`, `bom.csv`, `schematic.pdf`

Made by `build_base.py` (one table makes the schematic and the board). Run it
all again with `./make_base.sh`.

![bottom](bottom.png)

---
*powered by [workshop-diy.org](https://workshop-diy.org)*
