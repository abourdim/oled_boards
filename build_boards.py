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

Every board has two input plugs on the same bus:
    P1  OLED order    GND VCC SCL SDA  -> any OLED socket (richa, micro:bit robot)
    P2  sensor order  VCC GND SCL SDA  -> a VL53L0X / GY-521 style socket
Plug-in version (NAME-plug, e.g. face3-plug): the board stands upright like the
VL53L0X riser. P1/P2 become right-angle male headers (C91552) on the bottom
edge, on the front with the screens; their pins point down into a straight
4-pin socket on the host. The board is BAND mm taller; files go to
<folder>/plug_in/.

Switches sit at 0x70 (and 0x72), never 0x71: the micro:bit robot's own
PCA9546A is at 0x71, so these boards can hang off it.

Usage (make_board.sh runs all of it):
    python3 build_boards.py NAME build    place parts, save, write the DSN
    java -jar freerouting.jar -de X.dsn -do X.ses ...
    python3 build_boards.py NAME finish   import routes, pour GND
"""
import csv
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
NOSE_X = (72 - MOD_W) / 2


def row(x0, y, labels, gap=1.5, chip=0):
    return [(lab, x0 + i * (MOD_W + gap), y, i, False, chip)
            for i, lab in enumerate(labels)]


# mods: (label, x, y, channel, flipped, chip)  flipped = header at the bottom
# blocks: (x, y, address, with_plugs)   chip centre of each PCA9546A
LAYOUTS = {
    "face3": dict(
        folder="face3_eyes_nose", W=72, H=68,
        title="OLED FACE 3  eyes + nose",
        mods=[("LEFT EYE", 7.0, 4.0, 1, False, 0),
              ("RIGHT EYE", 37.7, 4.0, 0, False, 0),
              ("NOSE", NOSE_X, 35.8, 2, False, 0)],
        blocks=[(61.0, 41.5, 0x70, True)], logo=(11.2, 45.5, 17.0)),
    "face4": dict(
        folder="face4_eyes_nose_mouth", W=72, H=99,
        title="OLED FACE 4  eyes + nose + mouth",
        mods=[("LEFT EYE", 7.0, 4.0, 1, False, 0),
              ("RIGHT EYE", 37.7, 4.0, 0, False, 0),
              ("NOSE", NOSE_X, 35.8, 2, False, 0),
              ("MOUTH", NOSE_X, 66.6, 3, False, 0)],
        blocks=[(61.0, 41.5, 0x70, True)], logo=(11.2, 45.5, 17.0)),
    "grid4": dict(
        folder="grid4_big_display", W=87, H=65.5,
        title="OLED 2x2 BIG DISPLAY 256x128",
        mods=[("TOP LEFT", 7.5, 4.0, 0, False, 0),
              ("TOP RIGHT", 36.3, 4.0, 1, False, 0),
              ("BOTTOM LEFT", 7.5, 33.3, 2, True, 0),
              ("BOTTOM RIGHT", 36.3, 33.3, 3, True, 0)],
        blocks=[(75.0, 17.0, 0x70, True)], logo=(75.0, 46.0, 15.0)),
    "banner": dict(
        folder="banner_1x4", W=159, H=38,
        title="OLED BANNER 1x4  512x64",
        mods=row(23.0, 4.0, ["PART 1", "PART 2", "PART 3", "PART 4"]),
        blocks=[(148.0, 13.0, 0x70, True)], logo=(11.5, 13.0, 16.0)),
    "clock": dict(
        folder="clock_4digit", W=166, H=48,
        title="OLED BIG-DIGIT CLOCK  HH:MM",
        mods=row(23.0, 4.0, ["HOURS 1", "HOURS 2"]) +
        [(lab, 87.6 + i * (MOD_W + 1.5), 4.0, 2 + i, False, 0)
         for i, lab in enumerate(["MINUTES 1", "MINUTES 2"])],
        colon=(83.35, 13.0, 22.0),
        keys=[("SET", 63.35, 40.5, 6), ("+", 83.35, 40.5, 6),
              ("-", 103.35, 40.5, 6)],
        expander=(126.0, 40.5, 90),
        blocks=[(154.5, 13.0, 0x70, True)], logo=(11.5, 13.0, 16.0)),
    "dash": dict(
        folder="dashboard_4gauge", W=88, H=78,
        title="OLED DASHBOARD  4 gauges",
        mods=[("GAUGE 1", 7.5, 4.0, 0, False, 0),
              ("GAUGE 2", 38.3, 4.0, 1, False, 0),
              ("GAUGE 3", 7.5, 40.5, 2, False, 0),
              ("GAUGE 4", 38.3, 40.5, 3, False, 0)],
        boxes=True,
        blocks=[(76.8, 20.0, 0x70, True)], logo=(76.8, 52.0, 15.0)),
    "macro": dict(
        folder="macropad_4key", W=148, H=52,
        title="OLED MACRO PAD  4 keys",
        mods=row(7.5, 4.0, ["KEY 1", "KEY 2", "KEY 3", "KEY 4"], gap=3.0),
        keys=[(f"K{i + 1}", 7.5 + MOD_W / 2 + i * 30.3, 41.5, 12)
              for i in range(4)],
        expander=(66.6, 41.5, 0),
        blocks=[(137.0, 13.0, 0x70, True)], logo=(137.0, 41.5, 14.0)),
    "robot8": dict(
        folder="robot_head_8", W=103, H=128.5,
        title="OLED ROBOT HEAD  8 screens",
        mods=[("LEFT BROW", 7.5, 4.0, 0, False, 0),
              ("RIGHT BROW", 68.1, 4.0, 1, False, 0),
              ("LEFT EYE", 7.5, 34.8, 2, False, 0),
              ("RIGHT EYE", 68.1, 34.8, 3, False, 0),
              ("LEFT CHEEK", 7.5, 65.6, 0, False, 1),
              ("NOSE", 37.8, 65.6, 1, False, 1),
              ("RIGHT CHEEK", 68.1, 65.6, 2, False, 1),
              ("MOUTH", 37.8, 96.4, 3, False, 1)],
        blocks=[(51.5, 43.8, 0x70, True), (20.5, 108.0, 0x72, False)],
        logo=(51.5, 13.0, 20.0),
        table=(84.0, 101.0, [
            "SELECT: write 1 byte",
            "0x70: 01 L brow  02 R brow",
            "      04 L eye   08 R eye",
            "0x72: 01 L cheek 02 nose",
            "      04 R cheek 08 mouth",
            "write 0x00 to the other one"])),
}

name = sys.argv[1]
mode = sys.argv[2]
base, _, variant = name.partition("-")
PLUG = variant == "plug"
L = LAYOUTS[base]
BAND = 7.0                  # plug strip added under the plug-in version
W, H = L["W"], L["H"]
H0 = H                      # bottom of the wired version's layout
if PLUG:
    H = H0 + BAND
DIR = os.path.join(HERE, L["folder"], "plug_in" if PLUG else "")
DIR = DIR.rstrip("/")
OUT = os.path.join(DIR, f"oled_{base}{'_plug' if PLUG else ''}.kicad_pcb")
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
        for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3),
                     (0.3, H - 0.3)]:
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    board.Save(OUT)
    board = pcbnew.LoadBoard(OUT)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(OUT)
    print("finished", OUT)
    sys.exit(0)

if mode == "solid":       # pads whose thermal relief lands on an island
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


# ---- Outline, 3 mm rounded corners, M3 holes --------------------------------
R = 3.0
D = R * (1 - 0.70710678)
for a, b in [((R, 0), (W - R, 0)), ((W, R), (W, H - R)),
             ((W - R, H), (R, H)), ((0, H - R), (0, R))]:
    line(*a, *b, pcbnew.Edge_Cuts, 0.1)
for s, m, e in [((0, R), (D, D), (R, 0)),
                ((W - R, 0), (W - D, D), (W, R)),
                ((W, H - R), (W - D, H - D), (W - R, H)),
                ((R, H), (D, H - D), (0, H - R))]:
    arc = pcbnew.PCB_SHAPE(board)
    arc.SetShape(pcbnew.SHAPE_T_ARC)
    arc.SetArcGeometry(pt(*s), pt(*m), pt(*e))
    arc.SetLayer(pcbnew.Edge_Cuts)
    arc.SetWidth(mm(0.1))
    board.Add(arc)
for i, (x, y) in enumerate([(3.5, 3.5), (W - 3.5, 3.5),
                            (3.5, H - 3.5), (W - 3.5, H - 3.5)], 1):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", x, y,
          hide_ref=True)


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
    rect(mx, my, mx + MOD_W, my + MOD_H, pcbnew.F_SilkS)
    mid = my + MOD_H / 2 + (-1.5 if flipped else 1.5)
    text(label, cx, mid - 2.6, 1.5, bold=True)
    text(f"{addr_txt(chip)} <- 0x{1 << ch:02X}", cx, mid, 1.0, bold=True)
    text("128x64 0.96in @0x3C" + ("  UPSIDE DOWN" if flipped else ""),
         cx, mid + 2.2, 0.8)
    text("SDA SCL VCC GND" if flipped else "GND VCC SCL SDA",
         cx, sy + (-2.6 if flipped else 2.6), 0.8)
    if L.get("boxes"):                  # write-on label box under the screen
        rect(mx + 1.0, my + MOD_H + 0.8, mx + MOD_W - 1.0, my + MOD_H + 5.3,
             pcbnew.F_SilkS, 0.15)

# ---- PCA9546A blocks ---------------------------------------------------------
used = {(m[5], m[3]) for m in L["mods"]}
for chip, (ux, uy, addr, plugs) in enumerate(L["blocks"]):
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
    place("Package_SO", "TSSOP-16_4.4x5mm_P0.65mm", f"U{n}", "PCA9546APW",
          ux, uy, pad_nets=u_nets, lcsc="C149507",
          note=f"NXP PCA9546APW,118 4-ch I2C switch @0x{addr:02X}")
    text(f"PCA9546A @0x{addr:02X}", ux, uy - 9.0, 0.8)
    place("Resistor_SMD", "R_0805_2012Metric", f"R{10 + chip}", "10k", ux,
          uy - 5.3, pad_nets={"1": f"RST{chip}", "2": "VCC"},
          lcsc="C2930231", note="RESET pull-up")
    for ref, val, cx_, lc in [(f"C{10 + 2 * chip}", "100nF", ux + 6.6,
                               "C314285"),
                              (f"C{11 + 2 * chip}", "10uF", ux + 8.8,
                               "C386085")]:
        c = place("Capacitor_SMD", "C_0805_2012Metric", ref, val, cx_,
                  uy - 1.4, rot=90, pad_nets={"1": "VCC", "2": "GND"},
                  lcsc=lc)
        c.Reference().SetTextAngleDegrees(90)
        c.Reference().SetPosition(pt(cx_, uy + 2.8))
        c.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        c.Reference().SetTextThickness(mm(0.12))
    if not plugs:
        continue
    for ref, rx, sig in [("R1", ux - 3.2, "SCL"), ("R2", ux + 3.2, "SDA")]:
        place("Resistor_SMD", "R_0805_2012Metric", ref, "4k7", rx, uy + 5.0,
              rot=90, pad_nets={"1": "VCC", "2": sig}, lcsc="C17673",
              note="optional: fit only if the host has no I2C pull-ups")
    if PLUG:
        continue
    for ref, py, order, tag in [
            ("P1", uy + 9.5, ["GND", "VCC", "SCL", "SDA"], "OLED"),
            ("P2", uy + 15.5, ["VCC", "GND", "SCL", "SDA"], "SENS")]:
        j = place("Connector_PinHeader_2.54mm",
                  "PinHeader_1x04_P2.54mm_Vertical", ref, f"IN {tag}",
                  ux, py, rot=90, hide_ref=True,
                  pad_nets={str(i + 1): s for i, s in enumerate(order)},
                  lcsc="C429959",
                  note=f"pin header, cut 4 from a 1x40 strip ({tag} order)")
        p1, p4 = pad_xy(j, "1"), pad_xy(j, "4")
        if p1[0] > p4[0]:
            j.SetOrientationDegrees(270)
        p1, p4 = pad_xy(j, "1"), pad_xy(j, "4")
        q = j.GetPosition()
        j.SetPosition(pcbnew.VECTOR2I(q.x + mm(ux - (p1[0] + p4[0]) / 2),
                                      q.y))
        for i, s in enumerate(order):
            text(s, ux + (i - 1.5) * 2.54, py + 2.4, 0.8)
        text(tag, ux - 6.4, py, 0.8, bold=True, angle=90)

# ---- Plug-in version: right-angle plugs on the bottom edge -----------------
# Like the VL53L0X riser: pad row 3.54 mm above the edge, plastic body on the
# front (screen side) resting on the host socket, pins pointing down past the
# edge. Order read left to right seen from the front.
if PLUG:
    py = H - 3.54
    for ref, xc, order, tag in [
            ("P1", W / 2 - 6.35, ["GND", "VCC", "SCL", "SDA"], "OLED"),
            ("P2", W / 2 + 6.35, ["VCC", "GND", "SCL", "SDA"], "SENS")]:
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
            text(s_, xc + (i - 1.5) * 2.54, py - 2.3, 0.8)
        text(tag, xc, py - 3.6, 0.8, bold=True)
    text("plug ONE into a straight 4-pin socket, screens facing out",
         W / 2, H - 1.5, 0.8, layer=pcbnew.B_SilkS)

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
        text(lab, kx, ky + (7.6 if size == 12 else 4.6),
             1.2 if size == 12 else 1.0, bold=True)
    place("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U5", "PCF8574M",
          ex, ey, rot=erot, pad_nets=e_nets, lcsc="C5310792",
          note="8-bit I2C I/O expander @0x20 (keys P0..P3 to GND)")
    place("Capacitor_SMD", "C_0805_2012Metric", "C5", "100nF",
          ex + (0 if erot == 0 else 7.8), ey + (7.8 if erot == 0 else 0),
          rot=0 if erot == 0 else 90, pad_nets={"1": "VCC", "2": "GND"},
          lcsc="C314285")
if L.get("colon"):
    cx, y1, y2 = L["colon"]
    dot(cx, y1, 1.2)
    dot(cx, y2, 1.2)

# ---- workshop-diy.org logo ---------------------------------------------------
def svg_logo(path, cx, cy, width, layer=pcbnew.F_SilkS, steps=10):
    """Filled SVG logo (absolute M/L/C/Z paths, even-odd fill) as silkscreen
    polygons, centred on (cx, cy), `width` mm wide. Returns its height."""
    svg = open(path, encoding="utf-8").read()
    vx, vy, vw, vh = map(float, re.search(r'viewBox="([^"]+)"', svg)
                         .group(1).split())
    k = width / vw

    def P(x, y):
        return pcbnew.VECTOR2I(mm(OX + cx + (x - vx - vw / 2) * k),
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

lx, ly, lw = L["logo"]
lh = svg_logo(os.path.join(HERE, "assets", "logo_wdiy.svg"), lx, ly, lw)
text("powered by", lx, ly + lh / 2 + 1.6, 0.9, bold=True)
text("workshop-diy.org", lx, ly + lh / 2 + 3.0, 0.9, bold=True)

# ---- Labels ------------------------------------------------------------------
text(L["title"] + ("  (plug-in)" if PLUG else ""), W / 2, 1.6, 1.0,
     bold=True)
if L.get("table"):
    tx, ty, lines = L["table"]
    for i, s in enumerate(lines):
        text(s, tx - 10.0, ty + i * 1.6, 0.8, left=True)
else:
    a = addr_txt(0)
    sel = "  ".join(f"0x{1 << m[3]:02X} {m[0].lower()}"
                    for m in sorted(L["mods"], key=lambda m: m[3]))
    text(f"write {a} <- " + sel, W / 2, H0 - 1.6, 0.8, layer=pcbnew.B_SilkS)
    if L.get("keys"):
        text("keys: PCF8574 @0x20, read P0..P3, 0 = pressed",
             W / 2, H0 - 3.2, 0.8, layer=pcbnew.B_SilkS)

board.Save(OUT)
board = pcbnew.LoadBoard(OUT)
print("dsn", pcbnew.ExportSpecctraDSN(board, BASE + ".dsn"))
with open(os.path.join(DIR, "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "Footprint", "LCSC", "Note"])
    w.writerows(BOM)
print("saved", OUT)
