#!/usr/bin/env python3
"""Base board for the OLED boards: ESP32-C3 SuperMini + LiPo (KiCad 9, pcbnew).

One table, PARTS, holds every part with its nets and its place, and makes both
the schematic and the PCB, so the two cannot drift apart.

    python3 build_base.py lib       add its symbols to symbols/oled_boards.kicad_sym
    python3 build_base.py build     place parts, save, write the DSN
    java -jar freerouting.jar -de X.dsn -do X.ses ...
    python3 build_base.py finish    import routes, power copper, GND zones
    python3 build_base.py solid     fill the zones
    python3 build_base.py sch       schematic
    python3 build_base.py update    "Update PCB from Schematic"
(make_base.sh runs all of it.)

Power path
    USB-C (charge) -> IP5306-I2C <-> LiPo through DW01A + FS8205A, and a P-FET
    against a reversed plug. IP5306 boost 5 V -> slide switch FET -> Schottky ->
    5V rail = the SuperMini's 5V pin, so its own USB can be plugged in too.
    5V -> AP2112K -> 3V3 for the screens (600 mA), shared with the SuperMini.
I2C
    screens on GPIO8 / GPIO9. The IP5306 has its own two pins: without a battery
    it has no supply and would hold down a shared bus.
"""
import csv
import math
import os
import re
import subprocess
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
NAME, FOLDER = "base", "base_c3_lipo"
DIR = os.path.join(HERE, FOLDER)
BASE = os.path.join(DIR, "oled_" + NAME)
PCB, SCH = BASE + ".kicad_pcb", BASE + ".kicad_sch"
TITLE = "OLED BASE  ESP32-C3 + LiPo"
W, H, CX = 88.0, 68.0, 44.0
BX = 0.0                        # the power blocks at the back sit this far right
OX, OY = 100.0, 100.0
THICK = 1.2
SOCKET_Y = 28.7                 # row of the two sockets the OLED boards stand in
BATTERY = (18.2, 32.9, 69.8, 66.9)      # on top of the board, strapped down
OUTLINE = [(5, 0), (W - 5, 0), (W, 5), (W, H - 3), (W - 3, H), (3, H),
           (0, H - 3), (0, 5)]

# ---- symbols drawn as boxes: (number, name, type), left then right ----------
BOXES = {
    "ESP32-C3_SuperMini": (
        [("5V", "5V", "power_in"), ("3.3", "3V3", "passive"), None,
         ("8", "IO8 SDA", "bidirectional"), ("9", "IO9 SCL", "bidirectional"),
         ("6", "IO6", "bidirectional"), ("7", "IO7", "bidirectional"),
         ("20", "IO20 RX", "bidirectional"),
         ("21", "IO21 TX", "bidirectional"), ("G", "GND", "power_in")],
        [("0", "IO0", "bidirectional"), ("1", "IO1", "bidirectional"),
         ("2", "IO2", "bidirectional"), ("3", "IO3", "bidirectional"),
         ("4", "IO4", "bidirectional"), ("5", "IO5", "bidirectional"),
         ("10", "IO10", "bidirectional"), None, None, None],
        "ESP32-C3 SuperMini module, 2 x 8 pins"),
    "IP5306-I2C": (
        [("1", "VIN", "power_in"), ("2", "SCL", "input"),
         ("3", "SDA", "bidirectional"), ("4", "IRQ", "output"),
         ("9", "GND", "power_in")],
        [("8", "VOUT", "passive"), ("7", "SW", "passive"),
         ("6", "BAT", "passive"), ("5", "KEY", "input"), None],
        "LiPo charger + 5 V boost with I2C at 0x75, ESOP-8"),
    "DW01A": (
        [("5", "VCC", "passive"), ("2", "CS", "input"), ("4", "TD", "input"),
         ("6", "GND", "passive")],
        [("1", "OD", "output"), ("3", "OC", "output"), None, None],
        "One-cell lithium protection, SOT-23-6"),
    "FS8205A": (
        [("2", "S1", "passive"), ("3", "S1", "passive"), ("4", "G1", "input"),
         ("1", "D", "passive")],
        [("6", "S2", "passive"), ("7", "S2", "passive"), ("5", "G2", "input"),
         ("8", "D", "passive")],
        "Dual N-FET, common drain, TSSOP-8"),
    "AP2112K-3.3": (
        [("1", "VIN", "power_in"), ("3", "EN", "input"),
         ("2", "GND", "power_in")],
        [("5", "VOUT", "passive"), ("4", "NC", "no_connect"), None],
        "3.3 V 600 mA regulator, SOT-23-5"),
    "AO3401A": (
        [("2", "S", "passive"), ("1", "G", "input"), None],
        [("3", "D", "passive"), None, None], "P-FET 30 V 4 A, SOT-23"),
    "SK12D07VG4": (
        [("COM", "COM", "passive"), None],
        [("1", "ON", "passive"), ("2", "OFF", "passive")],
        "Slide switch SPDT, right angle"),
}
MODS = os.path.join(HERE, "footprints", "oled_boards.pretty")
SMALL_R = ("Resistor_SMD", "R_0805_2012Metric")
SMALL_C = ("Capacitor_SMD", "C_0805_2012Metric")
PH2 = ("Connector_JST", "JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal")
PH3 = ("Connector_JST", "JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal")
MPT = "oled_boards"
SOCK = ("Connector_PinSocket_2.54mm", "PinSocket_1x04_P2.54mm_Vertical")
TACT = ("Button_Switch_SMD", "SW_SPST_Omron_B3FS-100xP")
R_LCSC = {"2R": "C723591", "100": "C17408", "1k": "C17513", "2k4": "C17526",
          "4k7": "C17673", "5k1": "C27834", "10k": "C2930231",
          "100k": "C149504"}
C_LCSC = {"100nF": "C314285", "1uF": "C344178", "10uF": "C386085",
          "22uF": "C29277"}

PARTS = {}
SHIFT = 0.0


def part(ref, value, fp, x, y, rot, nets, sym, at, lcsc="", note=""):
    """nets: pad -> net (None = not connected). at: place in the schematic."""
    assert ref not in PARTS, ref
    PARTS[ref] = dict(value=value, fp=fp, x=x + SHIFT, y=y, rot=rot, nets=nets,
                      sym=sym, at=at, lcsc=lcsc, note=note)


def res(ref, value, x, y, rot, a, b, at, note=""):
    part(ref, value, SMALL_R, x, y, rot, {"1": a, "2": b}, ("Device", "R"),
         at, R_LCSC[value], note)


def cap(ref, value, x, y, rot, a, at, b="GND", note=""):
    part(ref, value, SMALL_C, x, y, rot, {"1": a, "2": b}, ("Device", "C"),
         at, C_LCSC[value], note)


def box(ref, sym, fp, x, y, rot, nets, at, lcsc, note=""):
    part(ref, sym, fp, x, y, rot, nets, ("oled_boards", sym), at, lcsc, note)


def conn(ref, value, fp, x, y, rot, nets, at, lcsc, note=""):
    part(ref, value, fp, x, y, rot, {str(i + 1): n for i, n in enumerate(nets)},
         ("Connector_Generic", f"Conn_01x{len(nets):02d}"), at, lcsc, note)


SHIFT = BX
# ---- charging input ----------------------------------------------------------
part("J1", "USB-C CHARGE", ("oled_boards", "USB_C_TYPE-C-31-M-17_Edge"), 13.0, 3.445, 180,
     {"A9": "VBUS", "B9": "VBUS", "A12": "GND", "B12": "GND", "S1": "GND",
      "A5": "CC1", "B5": "CC2"},
     ("Connector", "USB_C_Receptacle_PowerOnly_6P"), (40, 50), "C283540",
     "charging only, 5 V")
res("R1", "5k1", 6.0, 10.1, 90, "CC1", "GND", (75, 50))
res("R2", "5k1", 8.0, 10.1, 90, "CC2", "GND", (90, 50))
cap("C1", "10uF", 10.0, 10.1, 270, "VBUS", (105, 50))
res("R3", "2R", 7.2, 14.2, 270, "VBUS", "SNUB1", (118, 50),
    "damps the cable's ringing")
cap("C2", "10uF", 7.2, 18.2, 270, "SNUB1", (132, 50))
# ---- charger + boost ---------------------------------------------------------
box("U2", "IP5306-I2C", ("oled_boards", "ESOP-8_IP5306"), 14.4, 15.2, 0,
    {"1": "VBUS", "2": "IP_SCL", "3": "IP_SDA", "4": None, "5": "KEY_R",
     "6": "VBAT", "7": "LX", "8": "VBOOST", "9": "GND"}, (160, 50), "C488349",
    "INJOINIC IP5306-I2C, address 0x75 (not the plain IP5306)")
part("L1", "1uH", ("Inductor_SMD", "L_Taiyo-Yuden_NR-60xx"), 23.4, 15.9, 0,
     {"1": "LX", "2": "VBAT"}, ("Device", "L"), (215, 50), "C135299",
     "SMNR6045-1R0M, 9.85 A saturation")
res("R4", "10k", 18.2, 21.6, 0, "KEY_R", "KEY", (230, 50))
part("SW2", "KEY", ("oled_boards", "SW_EVQP7C_Edge"), 58.4, 2.0, 180,
     {"1": "KEY", "2": "GND"}, ("Switch", "SW_Push"), (255, 50), "C388883",
     "short press wakes the boost, double or long press stops it")
res("R5", "2k4", 8.8, 22.4, 0, "3V3", "IP_SCL", (285, 50))
res("R6", "2k4", 13.0, 22.4, 180, "3V3", "IP_SDA", (300, 50))
cap("C3", "22uF", 19.9, 10.4, 90, "VBOOST", (320, 50))
cap("C4", "22uF", 22.1, 10.4, 90, "VBOOST", (335, 50))
cap("C5", "22uF", 24.3, 10.4, 90, "VBOOST", (350, 50))
# ---- battery -----------------------------------------------------------------
conn("J2", "LiPo", PH2, 32.6, 6.8, 180, ["BAT_RAW", "BAT_N"], (40, 120),
     "C173752", "JST PH 2.0 mm, + is pin 1: check your battery's plug")
conn("J3", "LiPo", (MPT, "Phoenix_MPT-0.5-2_Edge"), 40.3, 3.6, 180, ["BAT_RAW", "BAT_N"],
     (40, 140), "C5188442", "screw terminal, same as J2: use one of them")
part("BT1", "18650", ("oled_boards", "BatteryHolder_18650_2in1"), CX - BX, 50.0,
     "back", {"1": "BAT_RAW", "2": "BAT_N"}, ("Device", "Battery_Cell"), (60, 130),
     "C5290175", "under the board: BH-18650-A1AJ006 or BH-18650-A1BJ033 "
     "(C49215505), instead of the LiPo")
box("Q1", "AO3401A", ("Package_TO_SOT_SMD", "SOT-23"), 30.4, 12.9, 90,
    {"1": "BAT_N", "2": "VBAT", "3": "BAT_RAW"}, (80, 125), "C347476",
    "blocks a battery plugged in backwards")
cap("C6", "22uF", 28.6, 16.9, 270, "VBAT", (115, 125))
cap("C7", "10uF", 30.8, 16.9, 270, "VBAT", (130, 125))
res("R7", "2R", 28.6, 21.6, 270, "VBAT", "SNUB2", (145, 125))
cap("C8", "10uF", 30.8, 21.6, 90, "SNUB2", (160, 125))
box("Q2", "FS8205A", ("Package_SO", "TSSOP-8_4.4x3mm_P0.65mm"), 38.2, 11.6, 180,
    {"1": "PROT_D", "8": "PROT_D", "2": "BAT_N", "3": "BAT_N", "6": "GND",
     "7": "GND", "4": "OD", "5": "OC"}, (185, 125), "C16052")
box("U3", "DW01A", ("Package_TO_SOT_SMD", "SOT-23-6"), 38.2, 16.2, 180,
    {"1": "OD", "2": "CS", "3": "OC", "4": None, "5": "DW_VCC",
     "6": "BAT_N"}, (235, 125), "C351410", "over-charge, over-discharge and "
    "short-circuit protection")
res("R8", "100", 34.4, 21.6, 90, "DW_VCC", "VBAT", (275, 125))
cap("C9", "100nF", 34.4, 16.9, 90, "DW_VCC", (290, 125), b="BAT_N")
res("R9", "1k", 43.0, 20.9, 90, "CS", "GND", (305, 125))
res("R10", "100k", 36.4, 21.6, 90, "VBAT", "BAT_SENSE", (325, 125),
    "battery voltage / 2")
res("R11", "100k", 38.6, 21.6, 270, "BAT_SENSE", "GND", (340, 125))
cap("C10", "100nF", 40.8, 21.6, 90, "BAT_SENSE", (355, 125))
# ---- ON / OFF and the rails ----------------------------------------------------
part("SW1", "ON/OFF", ("oled_boards", "SK12D07VG4_Edge"), 50.0, 2.2, 180,
     {"COM": "GND", "1": "SW_ON", "2": None}, ("oled_boards", "SK12D07VG4"),
     (45, 190), "C393937", "slide switch")
box("Q3", "AO3401A", ("Package_TO_SOT_SMD", "SOT-23"), 47.6, 10.8, 180,
    {"1": "SW_ON", "2": "VBOOST", "3": "VSW"}, (90, 190), "C347476",
    "load switch")
res("R12", "100k", 51.2, 9.6, 90, "SW_ON", "VBOOST", (120, 190))
part("D1", "SK34", ("Diode_SMD", "D_SMA"), 48.4, 15.0, 180,
     {"1": "5V", "2": "VSW"}, ("Device", "D_Schottky"), (140, 190), "C174040",
     "keeps the SuperMini's USB out of the boost")
cap("C11", "22uF", 47.0, 19.0, 0, "5V", (160, 190))
box("U4", "AP2112K-3.3", ("Package_TO_SOT_SMD", "SOT-23-5"), 55.0, 14.0, 0,
    {"1": "5V", "2": "GND", "3": "5V", "4": None, "5": "3V3"}, (195, 190),
    "C51118", "3.3 V, 600 mA")
cap("C12", "10uF", 51.6, 19.0, 0, "5V", (230, 190))
cap("C13", "10uF", 56.6, 19.0, 180, "3V3", (245, 190))
cap("C14", "100nF", 58.4, 9.9, 90, "3V3", (260, 190))
SHIFT = 0.0
# ---- SuperMini -----------------------------------------------------------------
part("U1", "ESP32-C3_SuperMini", ("oled_boards", "ESP32-C3_SuperMini"),
     W - 12.8, 13.4, 270,
     {"5V": "5V", "G": "GND", "3.3": "3V3", "0": "BAT_SENSE", "1": "KEY_A",
      "2": None, "3": "KEY_B", "4": "IO4", "5": None, "6": "IP_SDA",
      "7": "IP_SCL", "8": "SDA", "9": "SCL", "10": "IO10", "20": "RX",
      "21": "TX"}, ("oled_boards", "ESP32-C3_SuperMini"), (330, 195), "",
     "on two 1x8 female headers (C429957)")
res("R13", "4k7", CX + 20, 28.6, 90, "SDA", "3V3", (285, 190))
res("R14", "4k7", CX + 22.4, 28.6, 90, "SCL", "3V3", (300, 190))
# ---- screens: both plugs of an OLED board can be fitted for a firmer stand ----
conn("J4", "OLED", SOCK, CX - 6.35, SOCKET_Y, 90,
     ["GND", "VCC_", "SCL", "SDA"], (40, 250), "C2718488",
     "socket for plug P1 of an OLED board")
conn("J5", "SENS", SOCK, CX + 6.35, SOCKET_Y, 90,
     ["VCC_", "GND", "SCL", "SDA"], (40, 272), "C2718488",
     "socket for plug P2, or a VL53L0X / GY-521 style sensor")
for r in ("J4", "J5"):
    PARTS[r]["nets"] = {k: "3V3" if v == "VCC_" else v
                        for k, v in PARTS[r]["nets"].items()}
# ---- outputs and ports -----------------------------------------------------------
conn("J6", "POWER OUT", (MPT, "Phoenix_MPT-0.5-3_Edge"), 9.5, H - 3.6, 0,
     ["5V", "GND", "3V3"], (85, 250), "C557686", "screw terminal")
conn("J7", "PORT 3V3", PH3, 6.8, 28.7, 270, ["GND", "3V3", "IO4"],
     (130, 250), "C157929", "JST PH: sensor, GPIO4")
conn("J8", "PORT 5V", PH3, W - 6.8, 32.7, 90, ["GND", "5V", "IO10"],
     (130, 272), "C157929", "JST PH: servo or LED strip, GPIO10")
conn("J9", "UART", ("Connector_PinHeader_2.54mm",
                    "PinHeader_1x04_P2.54mm_Vertical"), 71.5, H - 3.6, 90,
     ["GND", "3V3", "RX", "TX"], (175, 250), "C2337", "GPIO20 / GPIO21")
for ref, lab, x, n, sx in (("SW3", "A", 7.0, "KEY_A", 220),
                           ("SW4", "B", W - 7.0, "KEY_B", 250)):
    part(ref, lab, TACT, x, 40.05, 0, {"1": n, "2": "GND"},
         ("Switch", "SW_Push"), (sx, 250), "C412375", "pressed = 0")
res("R15", "1k", 2.6, 51.6, 90, "VBUS", "LED1", (275, 245))
part("D2", "USB", ("LED_SMD", "LED_0805_2012Metric"), 2.6, 47.4, 270,
     {"1": "GND", "2": "LED1"}, ("Device", "LED"), (297, 245), "C7496834",
     "red: charging cable in")
res("R16", "1k", W - 2.6, 51.6, 90, "3V3", "LED2", (325, 245))
part("D3", "ON", ("LED_SMD", "LED_0805_2012Metric"), W - 2.6, 47.4, 270,
     {"1": "GND", "2": "LED2"}, ("Device", "LED"), (347, 245), "C7496832",
     "green: the 3.3 V rail is on")

POWER = ["VBUS", "VBAT", "VBOOST", "VSW", "5V", "LX", "BAT_RAW", "BAT_N",
         "PROT_D"]
HOLES = [(20.5, 29.4), (71.4, 29.4), (3.5, H - 4.0), (W - 3.5, H - 4.0)]
SLOTS = [(14.3, 42.6, 16.5, 54.6), (71.5, 42.6, 73.7, 54.6)]
mode = sys.argv[1] if len(sys.argv) > 1 else ""

# ---- helpers shared with the other boards ------------------------------------------
ms = {"__file__": os.path.join(HERE, "make_schematic.py"), "__name__": "ms"}
exec(open(ms["__file__"], encoding="utf-8").read()
     .split('if sys.argv[1] == "lib"')[0], ms)
ms["CHIPS"].update(BOXES)
q = ms["q"]
if mode == "lib":
    with open(os.path.join(HERE, "symbols", "oled_boards.kicad_sym"), "w",
              newline="\n") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator '
                '"make_schematic") (generator_version "9.0")\n' + "\n".join(
                    ms["chip_symbol"](c) for c in ms["CHIPS"]) + "\n)\n")
    import pcbnew
    K = "/usr/share/kicad/footprints/"
    io, todo = pcbnew.PCB_IO_KICAD_SEXPR(), []
    for lib, name, new, edge in [
            (K + "Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-17",
             "USB_C_TYPE-C-31-M-17_Edge", -99),
            (K + "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MPT-0,5-2-2.54"
             "_1x02_P2.54mm_Horizontal", "Phoenix_MPT-0.5-2_Edge", 3.6),
            (K + "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MPT-0,5-3-2.54"
             "_1x03_P2.54mm_Horizontal", "Phoenix_MPT-0.5-3_Edge", 3.6),
            (K + "Button_Switch_SMD", "SW_SPST_EVQP7C", "SW_EVQP7C_Edge", 2.0),
            (MODS[:-7], "SK12D07VG4", "SK12D07VG4_Edge", 2.2),
            (K + "Package_SO", "HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.3x2.3mm_"
             "ThermalVias", "ESOP-8_IP5306", 99)]:
        fp = pcbnew.FootprintLoad(lib + ".pretty", name)
        for p in fp.Pads():
            if 0 < p.GetDrillSizeX() < pcbnew.FromMM(.3):
                p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(.3),
                                               pcbnew.FromMM(.3)))
                p.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(.6), pcbnew.FromMM(.6)))
        fp.SetFPID(pcbnew.LIB_ID("oled_boards", new))
        todo.append((fp, [g for g in fp.GraphicalItems()    # print past the edge
                          if g.GetLayer() == pcbnew.F_SilkS and pcbnew.ToMM(
                              g.GetBoundingBox().GetBottom()) > edge - .25]))
    for fp, gone in todo:           # last: Remove() upsets later SWIG calls
        for g in gone:
            fp.Remove(g)
        io.FootprintSave(MODS, fp)
    sys.exit(0)

import pcbnew                                                    # noqa: E402


def mm(v):
    return pcbnew.FromMM(v)


def fplib(p):
    return p["fp"][0]


def poly_zone(board, net, layer, pts, prio, clearance=0.25):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if prio
                       else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


def add_via(board, net, x, y, d=0.6, hole=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    v.SetWidth(mm(d))
    v.SetDrill(mm(hole))
    v.SetNet(board.FindNet(net))
    v.SetLocked(True)
    board.Add(v)


def add_first(board):
    for net, side, w, pts in FIRST:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(mm(OX + a[0]), mm(OY + a[1])))
            t.SetEnd(pcbnew.VECTOR2I(mm(OX + b[0]), mm(OY + b[1])))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
            t.SetNet(board.FindNet(net))
            t.SetLocked(True)
            board.Add(t)
    for v in FIRST_VIAS:
        add_via(board, *v)


def inside(x, y, d):
    """True if (x, y) is at least d mm inside the outline."""
    n = len(OUTLINE)
    for i, (ax, ay) in enumerate(OUTLINE):
        bx, by = OUTLINE[(i + 1) % n]
        if ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) < \
                d * math.hypot(bx - ax, by - ay):
            return False
    return True


def box_pts(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


# copper areas for the big currents, on top of the routed tracks
COPPER = [
    ("LX", "F", box_pts(16.0, 13.95, 22.0, 17.4)),
    ("VBAT", "F", box_pts(25.0, 13.0, 32.3, 16.6)),
    ("VBOOST", "F", box_pts(16.0, 10.6, 25.3, 13.6)),
    ("VBUS", "F", [(10.75, 6.1), (12.2, 6.1), (12.2, 8.4), (13, 8.4),
                   (13, 13.6), (11, 13.6), (11, 10), (9.2, 10), (9.2, 8.4),
                   (10.75, 8.4)]),
    ("BAT_RAW", "F", [(31.8, 5.9), (33.3, 5.9), (33.3, 12.5), (29.5, 12.5),
                      (29.5, 10.4), (31.8, 10.4)]),
    ("BAT_N", "B", [(29.7, 5.9), (36.9, 5.9), (36.9, 2.7), (38.6, 2.7),
                    (38.6, 5.9), (43.4, 5.9), (43.4, 12.3), (41.9, 12.3),
                    (41.9, 8.4), (29.7, 8.4)]),
    ("BAT_N", "F", box_pts(40.3, 9.0, 43.4, 12.3)),
    ("GND", "F", box_pts(33.65, 10.3, 36.2, 12.4)),
]
COPPER = [(n, l_, [(x + BX, y) for x, y in pts]) for n, l_, pts in COPPER]
# laid before routing, so that the router goes round them
FIRST = [("BAT_N", "B", 1.5, [(30.6, 6.8), (30.6, 9.0), (42.7, 9.0), (42.7, 11.5)]),
         ("BAT_N", "B", 1.5, [(37.76, 3.6), (37.76, 9.0)]),
         ("BAT_N", "F", 1.2, [(42.7, 9.5), (42.7, 11.6)]),
         ("BAT_N", "F", 0.9, [(42.7, 11.6), (41.1, 11.6)])]
FIRST_VIAS = [("BAT_N", 42.7, 9.5), ("BAT_N", 42.7, 10.5), ("BAT_N", 42.7, 11.5),
              ("GND", 34.1, 10.7), ("GND", 34.1, 11.5), ("GND", 34.1, 12.3)]
FIRST = [(n, l_, w_, [(x + BX, y) for x, y in pts]) for n, l_, w_, pts in FIRST]
FIRST_VIAS = [(n, x + BX, y) for n, x, y in FIRST_VIAS]
# to the 18650 holder: + on the left, - on the right, seen from the front
FIRST += [("BAT_N", "B", 1.5, [(42.7, 11.5), (42.7, 21.0), (CX, 22.3), (CX, 31.0),
                               (53.0, 40.0), (78.0, 40.0), (80.0, 42.0),
                               (80.0, 45.5)]),
          ("BAT_RAW", "B", 1.5, [(32.5, 11.4), (32.5, 24.0), (16.5, 40.0),
                                 (10.0, 40.0), (8.0, 42.0), (8.0, 45.5)]),
          ("BAT_RAW", "F", 1.4, [(32.6, 6.8), (32.6, 11.4)])]
FIRST_VIAS += [("BAT_RAW", 32.7, 10.4), ("BAT_RAW", 32.7, 11.3)]

if mode == "finish":
    board = pcbnew.LoadBoard(PCB)
    print("ses import", pcbnew.ImportSpecctraSES(board, BASE + ".ses"))
    for net, side, pts in COPPER:
        poly_zone(board, net, pcbnew.F_Cu if side == "F" else pcbnew.B_Cu,
                  pts, 5)

    print("battery copper kept by the router:",
          any(t.GetWidth() == mm(1.5) for t in board.GetTracks()
              if t.GetClass() == "PCB_TRACK"))
    if not any(t.GetClass() == "PCB_TRACK" and t.GetWidth() == mm(1.5)
               for t in board.GetTracks()):
        add_first(board)
    # GND stitching wherever there is room
    for j in range(int(H / 5)):
        for i in range(int(W / 5)):
            x, y = 2.5 + i * 5, 3 + j * 5
            here = pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
            near = mm(0.75)
            if not inside(x, y, 1.0):
                continue
            if any(t.HitTest(here, near) for t in board.GetTracks()):
                continue
            if any(p.HitTest(here, near) for f in board.GetFootprints()
                   for p in f.Pads()):
                continue
            if any(z.Outline().Collide(here, near) for z in board.Zones()
                   if z.GetNetname() != "GND"):
                continue
            add_via(board, "GND", x, y)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        poly_zone(board, "GND", layer, box_pts(0.4, 0.4, W - 0.4, H - 0.4), 0,
                  0.3)
    for old in [z for z in board.Zones()
                if z.GetIsRuleArea() and z.GetZoneName() != "antenna"]:
        board.Remove(old)
    board.Save(PCB)
    sys.exit(0)

if mode == "prune":         # stitching vias that miss the pour on one side
    board = pcbnew.LoadBoard(PCB)
    zones = [z for z in board.Zones() if z.GetNetname() == "GND"]
    bad = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"
           and t.GetNetname() == "GND" and t.IsLocked()
           and not all(any(z.IsOnLayer(l_) and z.HitTestFilledArea(
               l_, t.GetPosition()) for z in zones)
               for l_ in (pcbnew.F_Cu, pcbnew.B_Cu))]
    print("vias removed:", len(bad))
    for t in bad:
        board.Remove(t)
    board.Save(PCB)
    sys.exit(0)

if mode == "solid":
    board = pcbnew.LoadBoard(PCB)
    for item in sys.argv[2:]:
        ref, num = item.split(":")
        for pad in board.FindFootprintByReference(ref).Pads():
            if pad.GetNumber() == num:
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        print("solid", ref, num)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB)
    sys.exit(0)

if mode == "build":
    os.makedirs(DIR, exist_ok=True)
    board = pcbnew.NewBoard(PCB)
    src = open(os.path.join(HERE, "build_boards.py"), encoding="utf-8").read()
    TRIM = 0
    L = {}
    exec(src[src.index("def pt(x, y):"):src.index("# ====", src.index(
        "def pt(x, y):"))], globals())
    BOM, nets = [], {}
    FP = "/usr/share/kicad/footprints"
    exec(src[src.index("def net(n):"):src.index("VIAS = []")], globals())
    exec(src[src.index("def svg_logo("):src.index("LOGO = os.path")], globals())
    R_OUT, R_IN = 3.0, 3.0
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.SetBoardThickness(mm(THICK))
    ns_ = ds.m_NetSettings
    nc = ns_.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.25))
    nc.SetClearance(mm(0.2))
    nc.SetViaDiameter(mm(0.7))
    nc.SetViaDrill(mm(0.35))
    pw = pcbnew.NETCLASS("Power")
    pw.SetTrackWidth(mm(0.6))
    pw.SetClearance(mm(0.2))
    pw.SetViaDiameter(mm(0.8))
    pw.SetViaDrill(mm(0.4))
    ns_.SetNetclass("Power", pw)
    rl = pcbnew.NETCLASS("Rail")
    rl.SetTrackWidth(mm(0.4))
    rl.SetClearance(mm(0.2))
    rl.SetViaDiameter(mm(0.7))
    rl.SetViaDrill(mm(0.35))
    ns_.SetNetclass("Rail", rl)
    ns_.SetNetclassPatternAssignment("3V3", "Rail")
    for n in POWER:
        ns_.SetNetclassPatternAssignment(n, "Power")
    rounded(OUTLINE, R_OUT, R_IN)
    edge_keepouts(OUTLINE, 0.5)
    for x1, y1, x2, y2 in SLOTS:                    # strap for the battery
        s = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        rounded(s, 1.2, 1.2)
        keepout(offset(s, 0.5))
    for i, (x, y) in enumerate(HOLES, 1):
        place("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", x, y,
              hide_ref=True)
    for ref, p in PARTS.items():
        lib, name = p["fp"]
        path = MODS if lib == "oled_boards" else os.path.join(FP, lib + ".pretty")
        fp = pcbnew.FootprintLoad(path, name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(p["value"])
        fp.Value().SetVisible(False)
        board.Add(fp)
        fp.SetPosition(pt(p["x"], p["y"]))
        if p["rot"] == "back":
            fp.SetOrientationDegrees(180)       # so that flipping leaves + left
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            at_ = sorted((round(pcbnew.ToMM(q_.GetPosition().x) - OX, 2),
                          round(pcbnew.ToMM(q_.GetPosition().y) - OY, 2),
                          q_.GetNumber()) for q_ in fp.Pads())
            print("holder pads", at_)
            assert at_ == [(8.0, 45.5, "1"), (9.0, 50.0, "1"),
                           (79.0, 50.0, "2"), (80.0, 45.5, "2")], at_
        elif p["rot"]:
            fp.SetOrientationDegrees(p["rot"])
        for pad in fp.Pads():
            n = p["nets"].get(pad.GetNumber())
            assert not pad.GetNumber() or pad.GetNumber() in p["nets"] or \
                pad.GetNumber() in ("M1", "M2"), (ref, pad.GetNumber())
            if n:
                pad.SetNet(net(n))
        if ref in ("J4", "J5"):                     # centre the row, pin 1 left
            a, b = pad_xy(fp, "1"), pad_xy(fp, "4")
            if a[0] > b[0]:
                fp.SetOrientationDegrees(270)
                a, b = pad_xy(fp, "1"), pad_xy(fp, "4")
            fp.Move(pcbnew.VECTOR2I(mm(p["x"] - (a[0] + b[0]) / 2), 0))
            assert pad_xy(fp, "1")[0] < pad_xy(fp, "4")[0]
        r = fp.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(mm(.8), mm(.8)))
        r.SetTextThickness(mm(.12))
        if ref == "BT1" or ref[0] in "JUS" and ref not in ("U2", "U3", "U4") or ref in "D2 D3":
            r.SetVisible(False)
        fp.SetField("LCSC", p["lcsc"])
        fp.GetFieldByName("LCSC").SetVisible(False)
    exec(open(os.path.join(HERE, "base_silk.py"), encoding="utf-8").read())

    def rect_of(bb, grow=0.0):
        return [pcbnew.ToMM(bb.GetLeft()) - grow, pcbnew.ToMM(bb.GetTop()) - grow,
                pcbnew.ToMM(bb.GetRight()) + grow, pcbnew.ToMM(bb.GetBottom()) + grow]

    def hit(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    busy = [rect_of(d.GetBoundingBox(), .1) for d in board.GetDrawings()
            if d.GetLayer() == S]
    for fp in board.GetFootprints():
        busy += [rect_of(p.GetBoundingBox(), .15) for p in fp.Pads()]
        busy.append(rect_of(fp.GetBoundingBox(False), -.1)
                    if not fp.GetReference().startswith("H") and
                    fp.GetReference() != "U1" else [0, 0, 0, 0])
    for fp in sorted(board.GetFootprints(),
                     key=lambda f: f.GetReference() not in REFS):
        r = fp.Reference()
        if not r.IsVisible():
            continue
        if fp.GetReference() in REFS:
            r.SetTextAngleDegrees(0)
            r.SetPosition(pt(*REFS[fp.GetReference()]))
            busy.append(rect_of(r.GetBoundingBox(), -.05))
            continue
        c = rect_of(fp.GetBoundingBox(False))
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        spots = [(cx, c[1] - .55), (cx, c[3] + .55)] + [
            (x, cy + d) for x in (c[0] - 1, c[2] + 1) for d in (0, -.9, .9)] + [
            (cx + d, y) for y in (c[1] - .55, c[3] + .55) for d in (-1, 1)]
        spots += [(cx + k * .5 * math.cos(a * .393), cy + k * .5 * math.sin(a * .393))
                  for k in range(3, 9) for a in range(16)]
        for x, y in spots:
            r.SetTextAngleDegrees(0)
            r.SetKeepUpright(True)
            r.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            b_ = rect_of(r.GetBoundingBox(), -.05)
            if not any(hit(b_, o) for o in busy):
                busy.append(b_)
                break
        else:
            print("no room for", fp.GetReference())
            r.SetVisible(False)
    z = pcbnew.ZONE(board)                          # under the antenna
    z.SetIsRuleArea(True)
    z.SetZoneName("antenna")
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.Outline().NewOutline()
    for x, y in box_pts(W - 26.4, 8.0, W - 21.8, 18.8):
        z.Outline().Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    add_first(board)
    board.Save(PCB)
    mask = '(layer "{0}.Mask" (type "{1} Solder Mask") (color "Black") ' \
           '(thickness 0.01))'
    t = open(PCB, encoding="utf-8").read()
    t = t.replace("(setup\n", "(setup\n\t\t(stackup " + " ".join([
        '(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
        '(layer "F.Paste" (type "Top Solder Paste"))', mask.format("F", "Top"),
        '(layer "F.Cu" (type "copper") (thickness 0.035))',
        '(layer "dielectric 1" (type "core") (color "FR4 natural") '
        f'(thickness {THICK - 0.09:.2f}) (material "FR4") (epsilon_r 4.5) '
        '(loss_tangent 0.02))',
        '(layer "B.Cu" (type "copper") (thickness 0.035))',
        mask.format("B", "Bottom"),
        '(layer "B.Paste" (type "Bottom Solder Paste"))',
        '(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
        '(copper_finish "ENIG") (dielectric_constraints no))']) + "\n", 1)
    open(PCB, "w", encoding="utf-8", newline="\n").write(t)
    board = pcbnew.LoadBoard(PCB)
    print("dsn", pcbnew.ExportSpecctraDSN(board, BASE + ".dsn"))
    with open(os.path.join(DIR, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "Value", "Footprint", "LCSC", "Note"])
        for ref, p in PARTS.items():
            w.writerow([ref, p["value"], p["fp"][1], p["lcsc"], p["note"]])
    sys.exit(0)

# ============================================================================
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, "oled_boards/base/root"))


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"oled_boards/base/{key}"))


def sym_pins(text_):
    """number -> (x, y, label angle) from a library symbol, sheet axes."""
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)'
                         r'[\s\S]*?\(number "([^"]+)"', text_):
        x, y, a = float(m[1]), float(m[2]), int(m[3])
        out[m[4]] = (x, -y, {0: 180, 180: 0, 90: 270, 270: 90}[a])
    return out


if mode == "sch":
    G = 1.27
    snap = lambda v: round(round(v / G) * G, 2)
    body, libs = [], {}

    def label(net_, x, y, a):
        just = "right" if a in (180, 270) else "left"
        body.append(f'(global_label {q(net_)} (shape bidirectional) (at {x} {y}'
                    f' {a}) (fields_autoplaced yes) (effects (font (size 1.27 '
                    f'1.27)) (justify {just})) (uuid "{uid(f"l{len(body)}")}"))')

    def symbol(lib, sym, ref, x, y, value, props, hide=False, side=True):
        if (lib, sym) not in libs:
            libs[(lib, sym)] = ms["lib_symbol"](lib, sym)
        power = lib == "power"
        pins = sym_pins(libs[(lib, sym)])
        top = min(p[1] for p in pins.values())
        bot = max(p[1] for p in pins.values())
        two = len(pins) == 2 and not power
        horiz = two and abs(pins["1"][0]) > 1
        if two and not horiz:
            rp, vp = (2.3, -1.2), (2.3, 1.6)
        elif two:
            rp, vp = (-2.5, -4.4), (-2.5, 4.2)
        else:
            rp, vp = (-5.5, top - 5.6), (-5.5, top - 3.6)
        if power:
            rp, vp = (0, 3.8), (0, 4.6 if value == "GND" else -4.2)

        def prop(k, v, d, h=False, just=" (justify left)"):
            return (f'(property {q(k)} {q(v)} (at {round(x + d[0], 2)} '
                    f'{round(y + d[1], 2)} 0) (effects (font (size 1.27 1.27))'
                    f'{"" if power else just}{" (hide yes)" if h else ""}))')
        s_ = [f'(symbol (lib_id "{lib}:{sym}") (at {x} {y} 0) (unit 1) '
              f'(exclude_from_sim no) (in_bom {"no" if power else "yes"}) '
              f'(on_board yes) (dnp no) (uuid "{uid(ref)}")',
              prop("Reference", ref, rp, hide), prop("Value", value, vp)]
        s_ += [prop(k, v, (0, 0), True) for k, v in props.items()]
        s_.append(f'(instances (project "oled_base" (path "/{ROOT}" '
                  f'(reference {q(ref)}) (unit 1)))))')
        body.append("\n  ".join(s_))
        return pins

    for ref, p in PARTS.items():
        x, y = snap(p["at"][0]), snap(p["at"][1])
        lib, name = p["fp"]
        pins = symbol(*p["sym"], ref, x, y, p["value"], {
            "Footprint": f"{lib}:{name}", "Datasheet": "",
            "Description": p["note"], "LCSC": p["lcsc"]})
        assert set(pins) == set(p["nets"]), (ref, set(pins) ^ set(p["nets"]))
        done = set()
        for num, (dx, dy, a) in pins.items():
            px, py = round(x + dx, 2), round(y + dy, 2)
            if (px, py) in done:
                continue
            done.add((px, py))
            n = p["nets"][num]
            if n:
                label(n, px, py, a)
            else:
                body.append(f'(no_connect (at {px} {py}) (uuid '
                            f'"{uid(f"nc{ref}{num}")}"))')
    for i, (t_, x, y) in enumerate((
            ("CHARGER AND 5 V BOOST", 25, 27), ("BATTERY: PROTECTION", 25, 100),
            ("SWITCH, RAILS, ESP32-C3", 25, 165),
            ("SOCKETS, PORTS, KEYS", 25, 235))):
        body.append(f'(text {q(t_)} (exclude_from_sim no) (at {snap(x)} '
                    f'{snap(y)} 0) (effects (font (size 2.2 2.2) (bold yes)) '
                    f'(justify left bottom)) (uuid "{uid(f"t{i}")}"))')
    # the supplies that ERC cannot see: through the connectors, FETs, diode
    for i, n in enumerate(("GND", "5V", "VBUS")):
        x, y = snap(190 + i * 18), snap(278)
        symbol("power", "PWR_FLAG", f"#FLG0{i + 1}", x, y, "PWR_FLAG",
               {"Footprint": ""}, True)
        label(n, x, y, 270)
    out = ['(kicad_sch (version 20250114) (generator "eeschema") '
           f'(generator_version "9.0") (uuid "{ROOT}") (paper "A3")',
           f'(title_block (title {q(TITLE)}) (company "powered by '
           'workshop-diy.org") (comment 1 "Generated by build_base.py"))',
           "(lib_symbols", *libs.values(), ")", *body,
           '(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)", ")"]
    open(SCH, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    for kind, tail in (("sym", "symbols/oled_boards.kicad_sym"),
                       ("fp", "footprints/oled_boards.pretty")):
        with open(os.path.join(DIR, kind + "-lib-table"), "w", newline="\n") as f:
            f.write(f'({kind}_lib_table\n  (version 7)\n  (lib (name "oled_boards'
                    f'")(type "KiCad")(uri "${{KIPRJMOD}}/../{tail}")(options "")'
                    '(descr "OLED boards"))\n)\n')
    print("schematic", SCH)

if mode == "update":
    tmp = tempfile.mktemp(suffix=".net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                    "kicadsexpr", "-o", tmp, SCH], check=True,
                   stdout=subprocess.DEVNULL)
    t = open(tmp, encoding="utf-8").read()
    os.unlink(tmp)
    want = {}
    for n in re.split(r"\n\s*\(net\s", t.split("(nets")[1])[1:]:
        nm = re.search(r'\(name "([^"]*)"', n)[1]
        for r_, p_ in re.findall(
                r'\(node\s+\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', n):
            want[(r_, p_)] = nm
    assert {k[0] for k in want} == set(PARTS)
    board = pcbnew.LoadBoard(PCB)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H"):
            fp.SetBoardOnly(True)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
            continue
        fp.SetPath(pcbnew.KIID_PATH("/" + uid(ref)))
        fp.SetSheetname("/")
        fp.SetSheetfile(os.path.basename(SCH))
        fp.SetField("Description", PARTS[ref]["note"])
        fp.GetFieldByName("Description").SetVisible(False)
        for p_ in fp.Pads():
            num = p_.GetNumber()
            if not num or (ref, num) not in want:
                continue
            nm = want[(ref, num)]
            if p_.GetNetname() == nm:
                continue
            if p_.GetNetname() and not p_.GetNetname().startswith("unconn"):
                raise SystemExit(f"{ref}.{num}: PCB {p_.GetNetname()} != {nm}")
            ni = board.FindNet(nm)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(board, nm)
                board.Add(ni)
            p_.SetNet(ni)
    board.Save(PCB)
    print("update PCB base:", len(PARTS), "parts linked")
