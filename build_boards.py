#!/usr/bin/env python3
"""Multi-OLED boards for 0.96" 128x64 SSD1306 I2C modules (KiCad 9, pcbnew).

Every board runs all its displays (each at 0x3C) from ONE host I2C bus through
NXP PCA9546A 4-channel I2C switches. Write one byte to a switch to open one
channel: ch0 = 0x01, ch1 = 0x02, ch2 = 0x04, ch3 = 0x08, none = 0x00.

Boards (LAYOUTS below):
    face3    two eyes + nose
    face4    two eyes + nose + mouth
    grid4    2x2 big display, 256x128 (bottom row upside down: rotate it)
    banner   1x4 strip, 512x64
    clock    4 big digits HH:MM + SET / + / - buttons (PCF8574 at 0x20)
    dash     4 gauges, 2x2 spaced, a write-on label box under each
    macro    4 screens, a 12 mm key under each (PCF8574 at 0x20)
    robot8   brows, eyes, cheeks, nose, mouth: 8 screens, switches 0x70 + 0x72
    duo      two screens side by side, one plug: turns one OLED socket into two,
             with a socket for a VL53L0X on top
    hands    robot with hands: eyes, mouth, two hands, switches 0x70 + 0x72

Every board stands upright like the VL53L0X riser, on right-angle male headers
(C91552) at the middle of the bottom edge, on the front with the screens. Their
pins point down into a straight 4-pin socket on the host. Two plugs, same bus:
    P1  OLED order    GND VCC SCL SDA  -> any OLED socket (richa, micro:bit robot)
    P2  sensor order  VCC GND SCL SDA  -> a VL53L0X / GY-521 style socket

Switches sit at 0x70 (and 0x72), never 0x71: the micro:bit robot's own
PCA9546A is at 0x71, so these boards can hang off it.

Usage (make_board.sh runs all of it):
    python3 build_boards.py NAME build    place parts, save, write the DSN
    java -jar freerouting.jar -de X.dsn -do X.ses ...
    python3 build_boards.py NAME finish   import routes, add GND zones
    python3 build_boards.py NAME solid    fill the zones
"""
import csv
import math
import os
import re
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
FP = "/usr/share/kicad/footprints"
OX, OY = 100.0, 100.0

# 0.96" OLED module (typical): 27.3 x 27.8 mm, M2 holes inset 1.9 mm,
# 4-pin header centred on one short edge, pin row 1.5 mm in from that edge.
MOD_W, MOD_H, HOLE_INSET, PIN_ROW = 27.3, 27.8, 1.9, 1.5
# The screens stay where they were on the first boards (git tag TAG_V1), to the
# same KiCad coordinates: only the board around them shrinks. Each layout starts
# at its own corner, MARGIN from the first screen; "shift" is that corner on the
# first board.
MARGIN = 1.2
TRIM = 0.5                              # shaved off the outline all round
THICK = 1.0                             # board thickness, to save weight


def under(x, y):
    """Centre of the PCA9546A under the screen at x, y: one tight row of parts
    just below the header, so that a window fits under it."""
    return x + 10.85, y + 10.1


def row(x0, y, labels, gap=1.5, chip=0):
    return [(lab, round(x0 + i * (MOD_W + gap), 3), y, i, False, chip)
            for i, lab in enumerate(labels)]


def m3(x, y, right=False, bottom=False):
    """M3 hole under the screen at x, y: as near its corner as the M2 allows."""
    return (round(x + (MOD_W - 4.7 if right else 4.7), 3),
            round(y + (20.6 if bottom else 7.2), 3))


FACE_W = 60.4                           # two screens wide
EYE_L, EYE_R, NOSE_X = (1.2, 1.2), (31.9, 1.2), 16.55
FL, FR = NOSE_X - MARGIN, NOSE_X + MOD_W + MARGIN       # the nose column


def face(bottom):
    """Visor: two screens wide, sweeping down at 45 degrees to the nose column."""
    y, d = 30.2, NOSE_X - MARGIN
    return [(0, 0), (FACE_W, 0), (FACE_W, y), (FR, y + d), (FR, bottom - 3),
            (FR - 3, bottom), (FL + 3, bottom), (FL, bottom - 3), (FL, y + d),
            (0, y)]


def tab(w, edge, bottom, x1, x2):
    """Board that ends at edge, with a tapered tab below it for the plugs."""
    c = (bottom - edge) / 2
    return [(0, 0), (w, 0), (w, edge), (x2 + c, edge), (x2 - c, bottom),
            (x1 + c, bottom), (x1 - c, edge), (0, edge)]


NECK = 20.0                             # the duo's plug: this far below the screens


def neck(w, edge, bottom, half, bump=None):
    """Board that ends at edge, on a neck 2 x half wide with the plug at its
    foot, to stand clear of the parts around the socket.
    bump: (height, half width) of a bump on the top edge, for a sensor."""
    m = w / 2
    top = []
    if bump:
        h, b = bump
        top = [(m - b - h, 0), (m - b, -h), (m + b, -h), (m + b + h, 0)]
    return [(0, 0), *top, (w, 0), (w, edge), (m + half + 5, edge), (m + half, edge + 5),
            (m + half, bottom - 2), (m + half - 2, bottom), (m - half + 2, bottom),
            (m - half, bottom - 2), (m - half, edge + 5), (m - half - 5, edge),
            (0, edge)]


def cut(w, h, c):
    """Rectangle with its two bottom corners cut at 45 degrees."""
    return [(0, 0), (w, 0), (w, h - c), (w - c, h), (c, h), (0, h - c)]


HEAD = [(0, 0), (29.7, 0), (29.7, 45.0), (35.2, 50.5), (55.1, 50.5),
        (60.6, 45.0), (60.6, 0), (90.3, 0), (90.3, 91.8), (66.0, 91.8),
        (60.0, 97.8), (60.0, 125.0), (57.0, 128.0), (33.3, 128.0),
        (30.3, 125.0), (30.3, 97.8), (24.3, 91.8), (0, 91.8)]


HANDS = [(23.2, 0), (83.6, 0), (83.6, 25.8), (88.6, 30.8), (106.8, 30.8),
         (106.8, 61.0), (81.15, 61.0), (75.75, 66.4), (31.05, 66.4),
         (25.65, 61.0), (0, 61.0), (0, 30.8), (18.2, 30.8), (23.2, 25.8)]


# mods: (label, x, y, channel, flipped, chip)  flipped = header at the bottom
# blocks: (x, y, address, with_pullups)   chip centre of each PCA9546A
# H includes the band at the bottom for the plugs, centred at W / 2
# m3: mounting holes; those under a screen are reached with the screen unplugged
# key_labels: where the key names go; words_up: "powered by" reads upwards
# logo: (x, y, width) on the front; words: where "powered by" goes if not below
# back: corner of the screen behind which the address table is printed
# chip_window: top of the window under a chip, lower = more room for tracks;
# chip_side: same on its left
# tags_above: OLED / SENS above the plugs, where there is no room beside them
# outline: polygon to round off (default: the W x H rectangle)
# shift: where this layout's corner was on the first board
# tof: (x, y) of the middle of the socket of a VL53L0X module, pins down, VIN left
# top: how far the board rises above y = 0
# cuts: extra weight-saving windows (x1, y1, x2, y2)
LAYOUTS = {
    "face3": dict(
        folder="face3_eyes_nose", W=FACE_W, H=67.4, shift=(5.8, 2.8),
        title="OLED FACE 3  eyes + nose",
        mods=[("LEFT EYE", *EYE_L, 1, False, 0),
              ("RIGHT EYE", *EYE_R, 0, False, 0),
              ("NOSE", NOSE_X, 33.0, 2, False, 0)],
        blocks=[(*under(*EYE_R), 0x70, True)],
        m3=[m3(*EYE_L), m3(*EYE_R, True)],
        outline=face(67.4), logo=(10.5, 31.9, 9.2), words=(50.6, 31.6),
        back=EYE_R),
    "face4": dict(
        folder="face4_eyes_nose_mouth", W=FACE_W, H=98.2, shift=(5.8, 2.8),
        title="OLED FACE 4  eyes + nose + mouth",
        mods=[("LEFT EYE", *EYE_L, 1, False, 0),
              ("RIGHT EYE", *EYE_R, 0, False, 0),
              ("NOSE", NOSE_X, 33.0, 2, False, 0),
              ("MOUTH", NOSE_X, 63.8, 3, False, 0)],
        blocks=[(*under(*EYE_R), 0x70, True)],
        m3=[m3(*EYE_L), m3(*EYE_R, True)],
        outline=face(98.2), logo=(10.5, 31.9, 9.2), words=(50.6, 31.6),
        back=EYE_R),
    "grid4": dict(
        folder="grid4_big_display", W=58.5, H=65.0, shift=(6.3, 2.8),
        title="OLED 2x2 BIG DISPLAY 256x128",
        mods=[("TOP LEFT", 1.2, 1.2, 0, False, 0),
              ("TOP RIGHT", 30.0, 1.2, 1, False, 0),
              ("BOTTOM LEFT", 1.2, 30.5, 2, True, 0),
              ("BOTTOM RIGHT", 30.0, 30.5, 3, True, 0)],
        blocks=[(*under(30.0, 1.2), 0x70, True)],
        m3=[m3(1.2, 1.2), m3(30.0, 1.2, True)],
        outline=cut(58.5, 65.0, 5.0),
        logo=(10.9, 61.3, 9.0), words=(47.6, 61.3),
        back=(30.0, 1.2)),
    "banner": dict(
        folder="banner_1x4", W=116.1, H=35.6, shift=(21.8, 2.8),
        title="OLED BANNER 1x4  512x64",
        mods=row(1.2, 1.2, ["PART 1", "PART 2", "PART 3", "PART 4"]),
        blocks=[(*under(58.8, 1.2), 0x70, True)],
        m3=[m3(1.2, 1.2), m3(87.6, 1.2, True)],
        outline=tab(116.1, 30.2, 35.6, 33.0, 83.1),
        logo=(40.6, 31.9, 9.0), words=(76.4, 31.6),
        back=(58.8, 1.2)),
    "clock": dict(
        folder="clock_4digit", W=123.1, H=38.2, shift=(21.8, 2.8),
        title="OLED BIG-DIGIT CLOCK  HH:MM",
        mods=row(1.2, 1.2, ["HOURS 1", "HOURS 2"]) +
        [("MINUTES 1", 65.8, 1.2, 2, False, 0),
         ("MINUTES 2", 94.6, 1.2, 3, False, 0)],
        colon=(61.55, 10.2, 19.2),
        keys=[("SET", 78.4, 33.6, 6), ("+", 90.0, 33.6, 6),
              ("-", 100.8, 33.6, 6)],
        expander=(30.0 + 22.5, 12.9, 0), c5=(30.0 + 22.5, 19.4),
        blocks=[(*under(30.0, 1.2), 0x70, True)], tags_above=True,
        m3=[m3(1.2, 1.2), m3(94.6, 1.2, True)],
        outline=tab(123.1, 30.2, 38.2, 34.6, 108.9),
        logo=(44.1, 31.9, 9.6), words=(44.4, 36.1),
        back=(30.0, 1.2)),
    "dash": dict(
        folder="dashboard_4gauge", W=60.5, H=76.4, shift=(6.3, 2.8),
        title="OLED DASHBOARD  4 gauges",
        mods=[("GAUGE 1", 1.2, 1.2, 0, False, 0),
              ("GAUGE 2", 32.0, 1.2, 1, False, 0),
              ("GAUGE 3", 1.2, 37.7, 2, False, 0),
              ("GAUGE 4", 32.0, 37.7, 3, False, 0)],
        boxes=True,
        blocks=[(*under(32.0, 1.2), 0x70, True)],
        m3=[m3(1.2, 1.2), m3(32.0, 1.2, True)],
        cuts=[(3.4, 34.0, 26.4, 36.7), (34.1, 34.0, 57.1, 36.7)],
        outline=cut(60.5, 76.4, 5.0),
        logo=(11.3, 72.6, 9.0), words=(48.9, 72.6),
        back=(32.0, 1.2)),
    "macro": dict(
        folder="macropad_4key", W=120.6, H=44.0, shift=(6.3, 2.8),
        title="OLED MACRO PAD  4 keys", chip_window=17.0,
        chip_side=2.0,
        mods=row(1.2, 1.2, ["KEY 1", "KEY 2", "KEY 3", "KEY 4"], gap=3.0),
        keys=[("K1", 14.85, 36.95, 12), ("K2", 39.8, 36.95, 12),
              ("K3", 80.8, 36.95, 12), ("K4", 105.75, 36.95, 12)],
        key_labels=[(24.5, 31.2), (30.2, 31.2), (90.4, 31.2), (96.1, 31.2)],
        expander=(61.8 + 22.5, 12.9, 0), c5=(61.8 + 22.5, 19.4),
        blocks=[(*under(61.8, 1.2), 0x70, True)], tags_above=True,
        m3=[m3(1.2, 1.2), m3(92.1, 1.2, True), (27.33, 37.9), (93.27, 37.9)],
        logo=(60.3, 32.1, 10.0), words=(3.6, 35.8), words_up=True,
        back=(61.8, 1.2)),
    "robot8": dict(
        folder="robot_head_8", W=90.3, H=128.0, shift=(6.3, 2.8),
        title="OLED ROBOT HEAD  8 screens",
        mods=[("LEFT BROW", 1.2, 1.2, 0, False, 0),
              ("RIGHT BROW", 61.8, 1.2, 1, False, 0),
              ("LEFT EYE", 1.2, 32.0, 2, False, 0),
              ("RIGHT EYE", 61.8, 32.0, 3, False, 0),
              ("LEFT CHEEK", 1.2, 62.8, 0, False, 1),
              ("NOSE", 31.5, 62.8, 1, False, 1),
              ("RIGHT CHEEK", 61.8, 62.8, 2, False, 1),
              ("MOUTH", 31.5, 93.6, 3, False, 1)],
        blocks=[(*under(1.2, 32.0), 0x70, True),
                (*under(31.5, 62.8), 0x72, False)],
        m3=[m3(1.2, 1.2), m3(61.8, 1.2, True)],
        outline=HEAD, logo=(45.15, 55.0, 14.0),
        back=(31.5, 62.8)),
    "duo": dict(
        folder="duo_2_screens", W=FACE_W, H=30.2 + NECK, shift=(6.3, 2.8),
        title="OLED DUO  1 socket, 2 screens", one_plug=True,
        mods=[("LEFT", *EYE_L, 1, False, 0), ("RIGHT", *EYE_R, 0, False, 0)],
        blocks=[(*under(*EYE_R), 0x70, True)],
        m3=[m3(*EYE_L), m3(*EYE_R, True)],
        outline=neck(FACE_W, 30.2, 30.2 + NECK, 8.0, (4.6, 8.0)),
        tof=(FACE_W / 2, -1.9), top=4.6,
        logo=(FACE_W / 2, 34.0, 10.5), words=(FACE_W / 2, 40.4), back=EYE_R),
    "hands": dict(
        folder="robot_hands_5", W=106.8, H=66.4, shift=(6.3, 2.8),
        title="OLED ROBOT WITH HANDS  5 screens",
        mods=[("LEFT EYE", 24.4, 1.2, 1, False, 0),
              ("RIGHT EYE", 55.1, 1.2, 0, False, 0),
              ("MOUTH", 39.75, 32.0, 2, False, 0),
              ("LEFT HAND", 1.2, 32.0, 0, False, 1),
              ("RIGHT HAND", 78.3, 32.0, 1, False, 1)],
        blocks=[(*under(55.1, 1.2), 0x70, True),
                (*under(39.75, 32.0), 0x72, False)],
        m3=[m3(24.4, 1.2), m3(55.1, 1.2, True), m3(1.2, 32.0),
            m3(78.3, 32.0, True)],
        cuts=[(30.7, 42.0, 37.5, 57.4), (69.3, 42.0, 76.1, 57.4)],
        outline=HANDS, logo=(35.5, 62.7, 9.0), words=(72.1, 62.4),
        back=(39.75, 32.0)),
}


name = sys.argv[1]
mode = sys.argv[2]
L = LAYOUTS[name]
OX, OY = OX + L["shift"][0], OY + L["shift"][1]
W, H = L["W"], L["H"]
DIR = os.path.join(HERE, L["folder"])
OUT = os.path.join(DIR, f"oled_{name}.kicad_pcb")
BASE = OUT[:-len(".kicad_pcb")]
if mode == "paths":
    print(DIR, BASE)
    sys.exit(0)
os.makedirs(DIR, exist_ok=True)


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ============================================================================
if mode == "finish":
    board = pcbnew.LoadBoard(OUT)
    print("ses import", pcbnew.ImportSpecctraSES(board, BASE + ".ses"))
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        ol = z.Outline()
        ol.NewOutline()
        y0 = 0.3 - L.get("top", 0)
        for x, y in [(0.3, y0), (W - 0.3, y0), (W - 0.3, H - 0.3),
                     (0.3, H - 0.3)]:
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    with open(BASE + ".vias") as f:         # tie the gold frames to GND
        for xy in f:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(*[mm(float(q)) for q in xy.split()]))
            v.SetWidth(mm(0.5))
            v.SetDrill(mm(0.3))
            v.SetNet(gnd)
            board.Add(v)
    # router keep-outs: job done. Last, as Remove() upsets later SWIG calls.
    for old in [z for z in board.Zones() if z.GetIsRuleArea()]:
        board.Remove(old)
    board.Save(OUT)
    print("finished", OUT, "- now run: solid")
    sys.exit(0)

if mode == "solid":       # fill the zones (own process: Remove() above upsets
    # SWIG); arguments REF:PAD are pads whose thermal relief lands on an island
    board = pcbnew.LoadBoard(OUT)
    for item in sys.argv[3:]:
        ref, num = item.split(":")
        pad = board.FindFootprintByReference(ref).FindPadByNumber(num)
        pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        print("solid", ref, num)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(OUT)
    sys.exit(0)

# ============================================================================
board = pcbnew.NewBoard(OUT)
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.SetBoardThickness(mm(THICK))
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(mm(0.25))
nc.SetClearance(mm(0.2))
nc.SetViaDiameter(mm(0.8))
nc.SetViaDrill(mm(0.4))
BOM = []
nets = {}


def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni)
        nets[n] = ni
    return nets[n]


def pad_xy(fp, num):
    p = fp.FindPadByNumber(num).GetPosition()
    return (round(pcbnew.ToMM(p.x) - OX, 4), round(pcbnew.ToMM(p.y) - OY, 4))


def place(lib, fpname, ref, value, x, y, rot=0, pad_nets=None,
          hide_ref=False, lcsc=None, note="", centre=False):
    fp = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), fpname)
    fp.SetReference(ref)
    fp.SetValue(value)
    if hide_ref:
        fp.Reference().SetVisible(False)
    board.Add(fp)
    fp.SetPosition(pt(x, y))
    if rot:
        fp.SetOrientationDegrees(rot)
    if centre:          # put the middle of the pads on (x, y)
        ps = [p.GetPosition() for p in fp.Pads()]
        mx = (min(p.x for p in ps) + max(p.x for p in ps)) / 2
        my = (min(p.y for p in ps) + max(p.y for p in ps)) / 2
        q = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(int(q.x + mm(OX + x) - mx),
                                       int(q.y + mm(OY + y) - my)))
    for pad in fp.Pads():
        if pad_nets and pad.GetNumber() in pad_nets:
            pad.SetNet(net(pad_nets[pad.GetNumber()]))
    if lcsc is not None:
        fp.SetField("LCSC", lcsc)
        fp.GetFieldByName("LCSC").SetVisible(False)
        BOM.append((ref, value, fpname, lcsc, note))
    return fp


def ref_at(fp, x, y, size=0.8):
    """Small horizontal reference at (x, y)."""
    r = fp.Reference()
    r.SetTextAngleDegrees(0)
    r.SetPosition(pt(x, y))
    r.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    r.SetTextThickness(mm(0.12))


def line(x1, y1, x2, y2, layer, width=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1))
    s.SetEnd(pt(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)


def rect(x1, y1, x2, y2, layer, width=0.12):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)),
                 ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        line(*a, *b, layer, width)


def dot(x, y, r):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(pt(x, y))
    s.SetEnd(pt(x + r, y))
    s.SetFilled(True)
    s.SetWidth(mm(0.1))
    s.SetLayer(pcbnew.F_SilkS)
    board.Add(s)


def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False, angle=0,
         left=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    if angle:
        t.SetTextAngleDegrees(angle)
    if left:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


# ---- Outline: rounded polygon, weight-saving windows, M3 holes ---------------
R_OUT, R_IN, R_WIN = 4.0, 3.0, 2.5      # outer corners, inside corners, windows


def arc(s, m, e, layer=pcbnew.Edge_Cuts, width=0.1):
    a = pcbnew.PCB_SHAPE(board)
    a.SetShape(pcbnew.SHAPE_T_ARC)
    a.SetArcGeometry(pt(*s), pt(*m), pt(*e))
    a.SetLayer(layer)
    a.SetWidth(mm(width))
    board.Add(a)


def corners(poly, r_convex, r_concave):
    """Fillet of every corner of a clockwise polygon, any angle:
    (start, middle, end, centre, radius, is_convex)."""
    n, out = len(poly), []
    for i, (x, y) in enumerate(poly):
        ax, ay = poly[i - 1]
        bx, by = poly[(i + 1) % n]
        la, lb = math.hypot(x - ax, y - ay), math.hypot(bx - x, by - y)
        ux, uy = (x - ax) / la, (y - ay) / la
        vx, vy = (bx - x) / lb, (by - y) / lb
        convex = ux * vy - uy * vx > 0
        half = math.acos(max(-1, min(1, ux * vx + uy * vy))) / 2
        t = min((r_convex if convex else r_concave) * math.tan(half),
                la / 2, lb / 2)
        r = t / math.tan(half)
        k = math.hypot(vx - ux, vy - uy)
        nx, ny = (vx - ux) / k, (vy - uy) / k       # towards the centre
        cx, cy = x + nx * r / math.cos(half), y + ny * r / math.cos(half)
        out.append(((x - ux * t, y - uy * t), (cx - nx * r, cy - ny * r),
                    (x + vx * t, y + vy * t), (cx, cy), r, convex))
    return out


def rounded(poly, r_convex, r_concave):
    """Clockwise polygon -> Edge.Cuts lines and corner arcs."""
    cs = corners(poly, r_convex, r_concave)
    for i, (s, m, e, *_) in enumerate(cs):
        arc(s, m, e)
        nxt = cs[(i + 1) % len(cs)][0]
        if math.hypot(nxt[0] - e[0], nxt[1] - e[1]) > 0.001:
            line(*e, *nxt, pcbnew.Edge_Cuts, 0.1)


def offset(poly, d):
    """Clockwise polygon moved d mm outwards, corners kept sharp."""
    out = []
    for i, (x, y) in enumerate(poly):
        ax, ay = poly[i - 1]
        bx, by = poly[(i + 1) % len(poly)]
        la, lb = math.hypot(x - ax, y - ay), math.hypot(bx - x, by - y)
        n1 = ((y - ay) / la, -(x - ax) / la)
        n2 = ((by - y) / lb, -(bx - x) / lb)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((x + (n1[0] + n2[0]) * k, y + (n1[1] + n2[1]) * k))
    return out


def keepout(pts):
    """Area without tracks and vias, for the router only (see finish)."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName("window")
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


def edge_keepouts(poly, d=0.55):
    """Keep the router d mm inside the board edge, rounded corners included."""
    for i, (x, y) in enumerate(poly):
        bx, by = poly[(i + 1) % len(poly)]
        k = math.hypot(bx - x, by - y)
        vx, vy = (bx - x) / k, (by - y) / k
        keepout([(x, y), (bx, by), (bx - vy * d, by + vx * d),
                 (x - vy * d, y + vx * d)])
    for (x, y), (s, m, e, (cx, cy), r, convex) in zip(
            poly, corners(poly, R_OUT, R_IN)):
        a0 = math.atan2(s[1] - cy, s[0] - cx)
        da = math.atan2(e[1] - cy, e[0] - cx) - a0
        da = (da + math.pi) % (2 * math.pi) - math.pi
        q = r - d if convex else r + d
        pts = [(cx + q * math.cos(a0 + da * t / 8),
                cy + q * math.sin(a0 + da * t / 8)) for t in range(9)]
        keepout([(x, y)] + pts if convex else [s] + pts + [e])


VIAS = []           # GND stitching vias, added after routing (see finish)


def window(x1, y1, x2, y2, c=None, frame=True):
    """Milled window with 45 degree corners, framed in bare gold.
    c: cut of the corners TL, TR, BR, BL."""
    a, b, e, g = c or (3.0, 3.0, 3.0, 3.0)
    w = [(x1, y1 + a), (x1 + a, y1), (x2 - b, y1), (x2, y1 + b),
         (x2, y2 - e), (x2 - e, y2), (x1 + g, y2), (x1, y2 - g)]
    rounded(w, 0.8, 0.8)
    keepout(offset(w, 1.3 if frame else 0.5))
    if not frame:
        return
    o = offset(w, 0.8)          # 0.4 mm line of bare GND copper, 0.6 mm away
    for i, p in enumerate(o):
        q = o[(i + 1) % len(o)]
        for layer in (pcbnew.F_Mask, pcbnew.B_Mask):
            line(*p, *q, layer, 0.4)
        if (abs(p[0] - q[0]) < 0.01 or abs(p[1] - q[1]) < 0.01) and \
                math.hypot(q[0] - p[0], q[1] - p[1]) > 2.5:
            VIAS.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))


poly = list(L.get("outline") or [(0, 0), (W, 0), (W, H), (0, H)])
poly = offset(poly, -TRIM)
H -= TRIM                               # the real bottom edge from here on
rounded(poly, R_OUT, R_IN)
edge_keepouts(poly)
for i, (x, y) in enumerate(L["m3"], 1):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", x, y,
          hide_ref=True)
for c in L.get("cuts", []):
    window(*c, c=(0.9,) * 4, frame=False)


def hosts(mx, my):
    """True if a chip sits under the screen at (mx, my): no window there."""
    spots = [(b[0], b[1]) for b in L["blocks"]]
    if L.get("expander"):
        spots.append(L["expander"][:2])
    return any(mx < x < mx + MOD_W and my < y < my + MOD_H for x, y in spots)


def ch_net(chip, ch, sig):
    return f"{sig}{chip * 4 + ch}"


def addr_txt(chip):
    return f"0x{L['blocks'][chip][2]:02X}"


# ---- OLED sockets + M2 standoff holes ---------------------------------------
for idx, (label, mx, my, ch, flipped, chip) in enumerate(L["mods"], 1):
    cx = mx + MOD_W / 2
    sy = my + MOD_H - PIN_ROW if flipped else my + PIN_ROW
    fp = place("Connector_PinSocket_2.54mm",
               "PinSocket_1x04_P2.54mm_Vertical", f"J{idx}",
               f"OLED{idx}", cx, sy, rot=90,
               pad_nets={"1": "GND", "2": "VCC",
                         "3": ch_net(chip, ch, "SC"),
                         "4": ch_net(chip, ch, "SD")},
               lcsc="C2718488", note="female header 1x4, 2.54 mm")
    p1, p4 = pad_xy(fp, "1"), pad_xy(fp, "4")
    if (p1[0] > p4[0]) != flipped:      # GND on the left (right if flipped)
        fp.SetOrientationDegrees(270)
    p1, p4 = pad_xy(fp, "1"), pad_xy(fp, "4")
    q = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(q.x + mm(cx - (p1[0] + p4[0]) / 2), q.y))
    k = 1
    for y in (my + HOLE_INSET, my + MOD_H - HOLE_INSET):
        for x in (mx + HOLE_INSET, mx + MOD_W - HOLE_INSET):
            place("MountingHole", "MountingHole_2.2mm_M2", f"H{idx}{k}",
                  "M2", x, y, hide_ref=True)
            k += 1
    for hx, dx_ in ((mx, 1), (mx + MOD_W, -1)):      # head-up display brackets
        for hy, dy_ in ((my, 1), (my + MOD_H, -1)):
            p = [(hx + dx_ * 6, hy), (hx + dx_ * 1.4, hy), (hx, hy + dy_ * 1.4),
                 (hx, hy + dy_ * 6)]
            for k in range(3):
                line(*p[k], *p[k + 1], pcbnew.F_SilkS, 0.15)
        line(hx, my + MOD_H / 2 - 1, hx, my + MOD_H / 2 + 1, pcbnew.F_SilkS,
             0.15)

    def fy(d):              # d mm from the header edge of the module
        return my + (MOD_H - d if flipped else d)
    chip_here = hosts(mx, my)
    val = f"0x{1 << ch:02X}"            # byte that selects this screen
    if len(L["blocks"]) > 1:
        val = f"{L['blocks'][chip][2]:02X}:{1 << ch:02X}"
    text(f"{label}  {val}", cx, fy(5.6), 0.9, bold=True)
    if flipped:
        text("UPSIDE DOWN", cx, fy(MOD_H - 1.4), 0.8)
    x1, x2, d1 = mx + 2.8, mx + MOD_W - 2.8, 7.3
    if chip_here:           # smaller window, below the row of parts
        d1, x1 = L.get("chip_window", 15.8), x1 + L.get("chip_side", 0)
        if L.get("expander"):
            x2 = mx + 17.0
    y1, y2 = sorted((fy(d1), fy(24.6 if flipped else 25.4)))
    c = {"TL": 3.4, "TR": 3.4, "BR": 3.4, "BL": 3.4}
    for hx, hy in L["m3"]:
        if mx < hx < mx + MOD_W and my < hy < my + MOD_H and not chip_here:
            top, lft = hy < (y1 + y2) / 2, hx < cx
            # 45 degree cut, 3.3 mm from the centre of the hole
            u = (hx - x1 if lft else x2 - hx) + \
                (hy - y1 if top else y2 - hy) + 4.67
            c[("T" if top else "B") + ("L" if lft else "R")] = \
                max(3.4, min(u, (x2 - x1) / 2 - 0.4))
    window(x1, y1, x2, y2, [c[k] for k in ("TL", "TR", "BR", "BL")])
    text("SDA SCL VCC GND" if flipped else "GND VCC SCL SDA",
         cx, sy + (-2.6 if flipped else 2.6), 0.8)
    if L.get("boxes"):                  # write-on label box under the screen
        rect(mx + 1.0, my + MOD_H + 0.5, mx + MOD_W - 1.0, my + MOD_H + 4.3,
             pcbnew.F_SilkS, 0.15)

# ---- VL53L0X distance sensor: on the host bus, not behind the switch ---------
# GY-VL53L0XV2 module, 25 x 10.7 mm, in the same plane as the screens: its pins
# are on its lower edge, so that it rises above the board and looks forward.
if L.get("tof"):
    tx, ty = L["tof"]
    fp = place("Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical",
               f"J{len(L['mods']) + 1}", "VL53L0X", tx, ty, rot=90,
               pad_nets={"1": "VCC", "2": "GND", "3": "SCL", "4": "SDA"},
               lcsc="C40877", hide_ref=True, centre=True,
               note="female header 1x6, 2.54 mm: VIN GND SCL SDA GPIO1 XSHUT")
    assert pad_xy(fp, "1")[0] < pad_xy(fp, "6")[0], "VIN must be on the left"
    for i, s_ in enumerate(["VIN", "GND", "SCL", "SDA"]):
        for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            text(s_, tx + (i - 2.5) * 2.54, ty + 2.2, 0.8, layer=layer)
    text("VL53L0X  0x29", tx, 15.1, 0.9, bold=True, angle=90)

# ---- PCA9546A blocks ---------------------------------------------------------
used = {(m[5], m[3]) for m in L["mods"]}
for chip, (ux, uy, addr, pullups) in enumerate(L["blocks"]):
    a = addr - 0x70
    u_nets = {"1": "VCC" if a & 1 else "GND", "2": "VCC" if a & 2 else "GND",
              "13": "VCC" if a & 4 else "GND", "3": f"RST{chip}",
              "8": "GND", "14": "SCL", "15": "SDA", "16": "VCC"}
    for ch, (sd, sc) in enumerate([("4", "5"), ("6", "7"), ("9", "10"),
                                   ("11", "12")]):
        if (chip, ch) in used:          # an unused channel stays floating
            u_nets[sd] = ch_net(chip, ch, "SD")
            u_nets[sc] = ch_net(chip, ch, "SC")
    n = 1 + chip
    u = place("Package_SO", "TSSOP-16_4.4x5mm_P0.65mm", f"U{n}", "PCA9546APW",
              ux, uy, pad_nets=u_nets, lcsc="C149507",
              note=f"NXP PCA9546APW,118 4-ch I2C switch @0x{addr:02X}")
    ref_at(u, ux, uy - 3.4)
    text(f"PCA9546A @0x{addr:02X}", ux, uy + 3.5, 0.8)
    parts = [("R", f"R{10 + chip}", "10k", -4.85, 2.3, f"RST{chip}", "VCC",
              "C2930231", "RESET pull-up"),
             ("C", f"C{10 + 2 * chip}", "100nF", 4.85, -2.3, "VCC", "GND",
              "C314285", ""),
             ("C", f"C{11 + 2 * chip}", "10uF", 6.85, 2.3, "VCC", "GND",
              "C386085", "")]
    if pullups:
        why = "optional: fit only if the host has no I2C pull-ups"
        parts += [("R", "R1", "4k7", -8.85, -2.3, "VCC", "SCL", "C17673", why),
                  ("R", "R2", "4k7", -6.85, -2.3, "VCC", "SDA", "C17673", why)]
    for kind, ref, val, dx_, ty, n1, n2, lc, why in parts:
        lib = "Resistor_SMD" if kind == "R" else "Capacitor_SMD"
        q = place(lib, f"{kind}_0805_2012Metric", ref, val, ux + dx_, uy,
                  rot=90, pad_nets={"1": n1, "2": n2}, lcsc=lc, note=why)
        ref_at(q, ux + dx_, uy + ty)

# ---- Plugs: right-angle headers on the bottom edge --------------------------
# Like the VL53L0X riser: pad row 3.54 mm above the edge, plastic body on the
# front (screen side) resting on the host socket, pins pointing down past the
# edge. Order read left to right seen from the front.
py = H - 3.54
PLUGS = [("P1", W / 2 - 6.35, ["GND", "VCC", "SCL", "SDA"], "OLED"),
         ("P2", W / 2 + 6.35, ["VCC", "GND", "SCL", "SDA"], "SENS")]
if L.get("one_plug"):
    PLUGS = [("P1", W / 2, ["GND", "VCC", "SCL", "SDA"], "OLED")]
for ref, xc, order, tag in PLUGS:
    j = place("Connector_PinHeader_2.54mm",
              "PinHeader_1x04_P2.54mm_Horizontal", ref, f"PLUG {tag}",
              xc, py, rot=270, hide_ref=True,      # pin 1 lands right
              pad_nets={str(4 - i): s for i, s in enumerate(order)},
              lcsc="C91552",
              note=f"right-angle male header 1x4, pins down ({tag} order)")
    p1, p4 = pad_xy(j, "1"), pad_xy(j, "4")
    assert abs(p1[1] - p4[1]) < 0.01, "pads not in a row"
    cy = j.GetCourtyard(pcbnew.F_CrtYd).BBox()
    assert pcbnew.ToMM(cy.GetBottom()) - OY > H + 3, "pins not down"
    if p1[0] < p4[0]:   # nets were assigned from the right-hand end
        raise SystemExit("pin 1 is on the left: fix the net order")
    q = j.GetPosition()
    j.SetPosition(pcbnew.VECTOR2I(q.x + mm(xc - (p1[0] + p4[0]) / 2),
                                  q.y))
    for g in list(j.GraphicalItems()):      # its outline crosses the edge
        if g.GetLayer() == pcbnew.F_SilkS:
            j.Remove(g)
    for i, s_ in enumerate(order):
        text(s_, xc + (i - 1.5) * 2.54,
             py - (2.3 if L.get("tags_above") else 1.6), 0.8)
    if L.get("tags_above"):
        text(tag, xc, py - 3.6, 0.8, bold=True)
    else:
        text(tag, xc + (-5.95 if tag == "OLED" else 5.95), py, 0.8,
             bold=True, angle=90)
text("screens out" if L.get("one_plug") else "plug ONE in, screens out", W / 2, H - 1.5, 0.8, layer=pcbnew.B_SilkS)

# ---- Keys on a PCF8574 (0x20) ------------------------------------------------
if L.get("keys"):
    ex, ey, erot = L["expander"]
    e_nets = {"1": "GND", "2": "GND", "3": "GND", "8": "GND", "16": "VCC",
              "14": "SCL", "15": "SDA"}
    for i, (lab, kx, ky, size) in enumerate(L["keys"]):
        e_nets[str(4 + i)] = f"KEY{i + 1}"
        if size == 12:
            place("Button_Switch_THT", "SW_PUSH-12mm", f"SW{i + 1}", lab,
                  kx, ky, pad_nets={"1": f"KEY{i + 1}", "2": "GND"},
                  hide_ref=True, lcsc="C10861", centre=True,
                  note="tactile switch 12x12x7.3 THT (caps in stock)")
        else:
            place("Button_Switch_THT", "SW_PUSH_6mm", f"SW{i + 1}", lab,
                  kx, ky, pad_nets={"1": f"KEY{i + 1}", "2": "GND"},
                  hide_ref=True, lcsc="C141873", centre=True,
                  note="tactile switch 6.2x6.2 THT")
        lx_, ly_ = L["key_labels"][i] if "key_labels" in L else (kx + 5.7, ky)
        text(lab, lx_, ly_, 1.2 if size == 12 else 1.0, bold=True)
    place("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U5", "PCF8574M",
          ex, ey, rot=erot, pad_nets=e_nets, lcsc="C5310792",
          note="8-bit I2C I/O expander @0x20 (keys P0..P3 to GND)")
    q = place("Capacitor_SMD", "C_0805_2012Metric", "C5", "100nF",
              *L["c5"], pad_nets={"1": "VCC", "2": "GND"}, lcsc="C314285")
    ref_at(q, L["c5"][0], L["c5"][1] + 1.6)
if L.get("colon"):
    cx, y1, y2 = L["colon"]
    dot(cx, y1, 1.1)
    dot(cx, y2, 1.1)

# ---- workshop-diy.org logo ---------------------------------------------------
def svg_logo(path, cx, cy, width, layer=pcbnew.F_SilkS, steps=10,
             mirror=False):
    """Filled SVG logo (absolute M/L/C/Z paths, even-odd fill) as silkscreen
    polygons, centred on (cx, cy), `width` mm wide. Returns its height."""
    svg = open(path, encoding="utf-8").read()
    vx, vy, vw, vh = map(float, re.search(r'viewBox="([^"]+)"', svg)
                         .group(1).split())
    k = width / vw

    def P(x, y):
        return pcbnew.VECTOR2I(mm(OX + cx + (x - vx - vw / 2) *
                                  (-k if mirror else k)),
                               mm(OY + cy + (y - vy - vh / 2) * k))

    def close(shape, pts):
        if len(pts) > 2:
            sub = pcbnew.SHAPE_POLY_SET()
            sub.NewOutline()
            for q in pts:
                sub.Append(P(*q))
            shape.BooleanXor(sub)               # even-odd fill

    for d in re.findall(r'\sd="([^"]+)"', svg):
        tokens = re.findall(r"[MLCZmlcz]|-?[\d.]+(?:e-?\d+)?", d)
        shape = pcbnew.SHAPE_POLY_SET()
        pts, cur, i, cmd = [], (0.0, 0.0), 0, None
        while i < len(tokens):
            if tokens[i] in "MLCZmlcz":
                cmd = tokens[i]
                i += 1
                if cmd in "Zz":
                    close(shape, pts)
                    pts = []
                continue
            n = 6 if cmd == "C" else 2
            v = [float(t) for t in tokens[i:i + n]]
            i += n
            if cmd == "M":
                close(shape, pts)
                pts, cur, cmd = [tuple(v)], tuple(v), "L"
            elif cmd == "L":
                cur = tuple(v)
                pts.append(cur)
            elif cmd == "C":
                x0, y0 = cur
                for s_ in range(1, steps + 1):
                    t = s_ / steps
                    a, b, c_, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, \
                        3 * (1 - t) * t ** 2, t ** 3
                    pts.append((a * x0 + b * v[0] + c_ * v[2] + e * v[4],
                                a * y0 + b * v[1] + c_ * v[3] + e * v[5]))
                cur = (v[4], v[5])
        close(shape, pts)
        shape.Fracture()
        for o in range(shape.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(shape.Outline(o))
            g = pcbnew.PCB_SHAPE(board)
            g.SetShape(pcbnew.SHAPE_T_POLY)
            g.SetPolyShape(one)
            g.SetFilled(True)
            g.SetWidth(0)
            g.SetLayer(layer)
            board.Add(g)
    return vh * k

LOGO = os.path.join(HERE, "assets", "logo_wdiy.svg")
lx, ly, lw = L["logo"]
lh = svg_logo(LOGO, lx, ly, lw)
wx, wy = L.get("words", (lx, ly + lh / 2 + 1.7))
if L.get("words_up"):
    text("powered by", wx - 0.7, wy, 0.8, bold=True, angle=90)
    text("workshop-diy.org", wx + 0.7, wy, 0.8, bold=True, angle=90)
else:
    text("powered by", wx, wy - 0.7, 0.8, bold=True)
    text("workshop-diy.org", wx, wy + 0.7, 0.8, bold=True)

# ---- Back: title and address table behind a chip, logo as on the front ---------
B = pcbnew.B_SilkS
bx, by = L["back"][0] + MOD_W / 2, L["back"][1]
text(L["title"], bx, by + 4.0, 0.8, layer=B, bold=True)
hw = len(L["title"]) * 0.35 + 0.6                # circuit style underline
line(bx - hw, by + 4.9, bx + hw, by + 4.9, B, 0.15)
for side_ in (-1, 1):
    line(bx + side_ * hw, by + 4.9, bx + side_ * (hw + 0.8), by + 4.1, B, 0.15)
table = []
for i, b in enumerate(L["blocks"]):
    table.append(f"write 1 byte to 0x{b[2]:02X}:")
    entries = [f"0x{1 << m[3]:02X} {m[0].lower()}"
               for m in sorted(L["mods"], key=lambda m: m[3]) if m[5] == i]
    table += ["  ".join(entries[k:k + 2]) for k in range(0, len(entries), 2)]
if len(L["blocks"]) > 1:
    table.append("write 0x00 to the other one")
if L.get("tof"):
    table.append("VL53L0X @0x29, always on")
if L.get("keys"):
    table.append("keys: PCF8574 @0x20, 0 = pressed")
if len(table) > 5:
    rows_ = [6.1 + 1.25 * k for k in range(len(table))]
else:                                   # step over the M3 hole on the right
    rows_ = [7.0, 9.6, 11.0, 12.4]
for d, line_ in zip(rows_, table):
    text(line_, bx - (1.2 if d == 7.0 else 0), by + d, 0.8, layer=B)
svg_logo(LOGO, lx, ly, lw, layer=B, mirror=True)
if L.get("words_up"):
    text("powered by", wx - 0.7, wy, 0.8, layer=B, bold=True, angle=90)
    text("workshop-diy.org", wx + 0.7, wy, 0.8, layer=B, bold=True, angle=90)
else:
    text("powered by", wx, wy - 0.7, 0.8, layer=B, bold=True)
    text("workshop-diy.org", wx, wy + 0.7, 0.8, layer=B, bold=True)
with open(BASE + ".vias", "w") as f:
    for x, y in VIAS:
        f.write(f"{OX + x} {OY + y}\n")
board.Save(OUT)
# black solder mask, white print, gold finish (python has no call for it)
MASK = '(layer "{0}.Mask" (type "{1} Solder Mask") (color "Black") ' \
       '(thickness 0.01))'
with open(OUT, encoding="utf-8") as f:
    t = f.read()
t = t.replace("(setup\n", "(setup\n\t\t(stackup " + " ".join([
    '(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
    '(layer "F.Paste" (type "Top Solder Paste"))', MASK.format("F", "Top"),
    '(layer "F.Cu" (type "copper") (thickness 0.035))',
    '(layer "dielectric 1" (type "core") (color "FR4 natural") '
    f'(thickness {THICK - 0.09:.2f}) (material "FR4") (epsilon_r 4.5) '
    '(loss_tangent 0.02))',
    '(layer "B.Cu" (type "copper") (thickness 0.035))',
    MASK.format("B", "Bottom"),
    '(layer "B.Paste" (type "Bottom Solder Paste"))',
    '(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
    '(copper_finish "ENIG") (dielectric_constraints no))']) + "\n", 1)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(t)
board = pcbnew.LoadBoard(OUT)
print("dsn", pcbnew.ExportSpecctraDSN(board, BASE + ".dsn"))
with open(os.path.join(DIR, "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "Footprint", "LCSC", "Note"])
    w.writerows(BOM)
print("saved", OUT)
