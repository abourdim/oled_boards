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
# Compact layout: MARGIN from a screen to the board edge, GAP between screens.
MARGIN, GAP = 1.2, 1.2
PX, PY = MOD_W + GAP, MOD_H + GAP       # pitch: 28.5 x 29.0 mm
THICK = 1.2                             # board thickness, to save weight


def col(i):
    return round(MARGIN + i * PX, 3)


def lin(i):
    return round(MARGIN + i * PY, 3)


def under(x, y):
    """Chip centre for a PCA9546A block that hides under the screen at x, y."""
    return x + 10.9, y + 18.2


def row(x0, y, labels, gap=GAP, chip=0):
    return [(lab, round(x0 + i * (MOD_W + gap), 3), y, i, False, chip)
            for i, lab in enumerate(labels)]


def m3(x, y, right=False, bottom=False):
    """M3 hole under the screen at x, y: as near its corner as the M2 allows."""
    return (round(x + (MOD_W - 4.7 if right else 4.7), 3),
            round(y + (20.6 if bottom else 7.2), 3))


FACE_W = 58.2                           # two screens wide
NOSE_X = (FACE_W - MOD_W) / 2
FL, FR = NOSE_X - MARGIN, NOSE_X + MOD_W + MARGIN       # the nose column


def face(bottom, shoulder):
    """T outline: two screens wide at the top, one screen wide below."""
    return [(0, 0), (FACE_W, 0), (FACE_W, shoulder), (FR, shoulder),
            (FR, bottom), (FL, bottom), (FL, shoulder), (0, shoulder)]


def head(notch):
    """Robot head: notch between the brows, chin around the mouth."""
    return [(0, 0), (29.7, 0), (29.7, notch), (57.0, notch), (57.0, 0),
            (86.7, 0), (86.7, 88.2), (58.2, 88.2), (58.2, 117.2),
            (28.5, 117.2), (28.5, 88.2), (0, 88.2)]


# mods: (label, x, y, channel, flipped, chip)  flipped = header at the bottom
# blocks: (x, y, address, with_plugs)   chip centre of each PCA9546A
# plugs: centres of P1 and P2 (wired version); tags: "below" or left of them
# m3: mounting holes; those under a screen are reached with the screen unplugged
# logo: (x, y, width) on the front; words: where "powered by" goes if not below
# back: (x, first text line y, logo width) title + address table + logo
# back_logo: (x, top y, width) when the logo is not under the table
# outline: polygon to round off (default: the W x H rectangle)
# cuts: extra weight-saving windows (x1, y1, x2, y2)
# plug: what changes in the plug-in version (H without the 7 mm plug band)
LAYOUTS = {
    "face3": dict(
        folder="face3_eyes_nose", W=FACE_W, H=59.2,
        title="OLED FACE 3  eyes + nose",
        mods=[("LEFT EYE", col(0), lin(0), 1, False, 0),
              ("RIGHT EYE", col(1), lin(0), 0, False, 0),
              ("NOSE", NOSE_X, lin(1), 2, False, 0)],
        blocks=[(*under(col(1), lin(0)), 0x70, True)],
        plugs=[(51.1, 31.4), (51.1, 36.4)],
        m3=[m3(col(0), lin(0)), m3(col(1), lin(0), True),
            m3(NOSE_X, lin(1), False, True), m3(NOSE_X, lin(1), True, True)],
        outline=face(59.2, 40.1), logo=(7.5, 32.8, 11.8), words=(7.6, 37.6),
        back=(col(1) + MOD_W / 2, 10.8, 13.0),
        plug=dict(outline=face(59.2, 36.7), logo=(7.9, 32.7, 11.0),
                  words=(50.6, 32.7))),
    "face4": dict(
        folder="face4_eyes_nose_mouth", W=FACE_W, H=88.2,
        title="OLED FACE 4  eyes + nose + mouth",
        mods=[("LEFT EYE", col(0), lin(0), 1, False, 0),
              ("RIGHT EYE", col(1), lin(0), 0, False, 0),
              ("NOSE", NOSE_X, lin(1), 2, False, 0),
              ("MOUTH", NOSE_X, lin(2), 3, False, 0)],
        blocks=[(*under(col(1), lin(0)), 0x70, True)],
        plugs=[(51.1, 31.4), (51.1, 36.4)],
        m3=[m3(col(0), lin(0)), m3(col(1), lin(0), True),
            m3(NOSE_X, lin(2), False, True), m3(NOSE_X, lin(2), True, True)],
        outline=face(88.2, 40.1), logo=(7.5, 32.8, 11.8), words=(7.6, 37.6),
        back=(col(1) + MOD_W / 2, 10.8, 13.0),
        plug=dict(outline=face(88.2, 36.7), logo=(7.9, 32.7, 11.0),
                  words=(50.6, 32.7))),
    "grid4": dict(
        folder="grid4_big_display", W=FACE_W, H=63.9,
        title="OLED 2x2 BIG DISPLAY 256x128",
        mods=[("TOP LEFT", col(0), lin(0), 0, False, 0),
              ("TOP RIGHT", col(1), lin(0), 1, False, 0),
              ("BOTTOM LEFT", col(0), lin(1), 2, True, 0),
              ("BOTTOM RIGHT", col(1), lin(1), 3, True, 0)],
        blocks=[(*under(col(1), lin(0)), 0x70, True)],
        plugs=[(34.4, 60.45), (47.6, 60.45)],
        m3=[m3(col(0), lin(0)), m3(col(1), lin(0), True),
            m3(col(0), lin(1), False, True), m3(col(1), lin(1), True, True)],
        logo=(8.9, 61.0, 10.0), words=(20.6, 61.0),
        back=(col(1) + MOD_W / 2, 10.8, 13.0),
        plug=dict(H=59.2, logo=(9.0, 62.5, 11.4), words=(49.2, 62.5))),
    "banner": dict(
        folder="banner_1x4", W=126.3, H=30.2,
        title="OLED BANNER 1x4  512x64",
        mods=row(MARGIN, MARGIN, ["PART 1", "PART 2", "PART 3", "PART 4"]),
        blocks=[(*under(col(2), lin(0)), 0x70, True)],
        plugs=[(120.2, 17.2), (120.2, 23.8)], tags="below",
        m3=[m3(col(0), lin(0)), m3(col(3), lin(0), True),
            m3(col(0), lin(0), False, True), m3(col(3), lin(0), True, True)],
        logo=(119.9, 6.6, 10.4), words=(119.9, 12.3),
        back=(col(2) + MOD_W / 2, lin(0) + 6.0, 16.0),
        plug=dict(W=115.2, logo=(12.0, 33.4, 11.4), words=(26.0, 33.4))),
    "clock": dict(
        folder="clock_4digit", W=119.0, H=37.8,
        title="OLED BIG-DIGIT CLOCK  HH:MM",
        mods=row(MARGIN, MARGIN, ["HOURS 1", "HOURS 2"]) +
        [(lab, 62.0 + i * PX, MARGIN, 2 + i, False, 0)
         for i, lab in enumerate(["MINUTES 1", "MINUTES 2"])],
        colon=(59.5, 10.5, 19.5),
        keys=[("SET", 41.5, 33.4, 6), ("+", 59.5, 33.4, 6),
              ("-", 77.5, 33.4, 6)],
        expander=(col(1) + 22.05, 16.1, 0), c5=(col(1) + 20.0, 24.3),
        blocks=[(col(1) + 8.45, 19.4, 0x70, True)],
        plugs=[(92.0, 31.4), (105.2, 31.4)],
        m3=[m3(col(0), lin(0)), m3(90.5, lin(0), True),
            (4.2, 33.5), (114.8, 33.5)],
        logo=(14.2, 32.9, 10.4), words=(26.6, 32.9), keys_note=(97.4, 36.2),
        back=(col(1) + MOD_W / 2, lin(0) + 6.0, 16.0),
        plug=dict(H=31.2, keys=[("SET", 81.0, 33.5, 6), ("+", 92.5, 33.5, 6),
                                ("-", 104.0, 33.5, 6)],
                  keys_note=(23.5, 36.6))),
    "dash": dict(
        folder="dashboard_4gauge", W=FACE_W, H=73.2,
        title="OLED DASHBOARD  4 gauges",
        mods=[("GAUGE 1", col(0), 1.2, 0, False, 0),
              ("GAUGE 2", col(1), 1.2, 1, False, 0),
              ("GAUGE 3", col(0), 34.5, 2, False, 0),
              ("GAUGE 4", col(1), 34.5, 3, False, 0)],
        boxes=True,
        blocks=[(*under(col(1), 1.2), 0x70, True)],
        plugs=[(34.4, 69.4), (47.6, 69.4)],
        m3=[m3(col(0), 1.2), m3(col(1), 1.2, True),
            m3(col(0), 34.5, False, True), m3(col(1), 34.5, True, True)],
        logo=(8.9, 70.3, 10.0), words=(20.6, 70.3),
        back=(col(1) + MOD_W / 2, 10.8, 13.0),
        plug=dict(H=68.2, logo=(9.0, 71.3, 11.4), words=(49.2, 71.3))),
    "macro": dict(
        folder="macropad_4key", W=126.3, H=42.2,
        title="OLED MACRO PAD  4 keys",
        mods=row(MARGIN, MARGIN, ["KEY 1", "KEY 2", "KEY 3", "KEY 4"]),
        keys=[(f"K{i + 1}", col(i) + MOD_W / 2, 35.6, 12)
              for i in range(4)],
        expander=(col(2) + 22.05, 16.1, 0), c5=(col(2) + 20.0, 24.3),
        blocks=[(col(2) + 8.45, 19.4, 0x70, True)],
        plugs=[(120.2, 17.2), (120.2, 23.8)], tags="below",
        m3=[m3(col(0), lin(0)), m3(col(3), lin(0), True),
            (29.1, 37.6), (86.1, 37.6)],
        cuts=[(53.0, 33.2, 62.2, 39.4)],
        outline=[(0, 0), (126.3, 0), (126.3, 30.2), (115.2, 30.2),
                 (115.2, 42.2), (0, 42.2)],
        logo=(119.9, 6.6, 10.4), words=(119.9, 12.3), keys_note=(57.6, 40.9),
        back=(col(2) + MOD_W / 2, lin(0) + 6.0, 16.0),
        plug=dict(W=115.2, outline=None, logo=(12.0, 45.6, 11.4),
                  words=(26.0, 45.6))),
    "robot8": dict(
        folder="robot_head_8", W=86.7, H=117.2,
        title="OLED ROBOT HEAD  8 screens",
        mods=[("LEFT BROW", col(0), lin(0), 0, False, 0),
              ("RIGHT BROW", col(2), lin(0), 1, False, 0),
              ("LEFT EYE", col(0), lin(1), 2, False, 0),
              ("RIGHT EYE", col(2), lin(1), 3, False, 0),
              ("LEFT CHEEK", col(0), lin(2), 0, False, 1),
              ("NOSE", col(1), lin(2), 1, False, 1),
              ("RIGHT CHEEK", col(2), lin(2), 2, False, 1),
              ("MOUTH", col(1), lin(3), 3, False, 1)],
        blocks=[(*under(col(0), lin(1)), 0x70, True),
                (*under(col(1), lin(2)), 0x72, False)],
        plugs=[(43.35, 48.4), (43.35, 53.7)],
        m3=[m3(col(0), lin(0)), m3(col(2), lin(0), True),
            m3(col(0), lin(2), False, True), m3(col(2), lin(2), True, True)],
        outline=head(31.5), logo=(43.35, 37.4, 19.0),
        back=(43.35, lin(2) + 6.0, 0), back_logo=(43.35, 32.5, 18.0),
        plug=dict(outline=head(41.0), logo=(43.35, 47.2, 19.0),
                  back_logo=(43.35, 42.2, 18.0))),
}


def layout(base, plug=False):
    """The layout of one board; the plug-in version overrides some of it."""
    d = dict(LAYOUTS[base])
    over = d.pop("plug", {})
    if plug:
        d.update(over)
    return d


name = sys.argv[1]
mode = sys.argv[2]
base, _, variant = name.partition("-")
PLUG = variant == "plug"
L = layout(base, PLUG)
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
R_OUT, R_IN, R_WIN = 5.0, 3.0, 2.5      # outer corners, inside corners, windows


def arc(s, m, e, layer=pcbnew.Edge_Cuts, width=0.1):
    a = pcbnew.PCB_SHAPE(board)
    a.SetShape(pcbnew.SHAPE_T_ARC)
    a.SetArcGeometry(pt(*s), pt(*m), pt(*e))
    a.SetLayer(layer)
    a.SetWidth(mm(width))
    board.Add(a)


def rounded(poly, r_convex, r_concave):
    """Clockwise right-angled polygon -> Edge.Cuts lines and corner arcs."""
    n, corners = len(poly), []
    for i, (x, y) in enumerate(poly):
        ax, ay = poly[i - 1]
        bx, by = poly[(i + 1) % n]
        la, lb = abs(x - ax) + abs(y - ay), abs(bx - x) + abs(by - y)
        ux_, uy_ = (x - ax) / la, (y - ay) / la
        vx_, vy_ = (bx - x) / lb, (by - y) / lb
        r = r_convex if ux_ * vy_ - uy_ * vx_ > 0 else r_concave
        r = min(r, la / 2, lb / 2)
        k = r * (1 - 0.70710678)
        corners.append(((x - ux_ * r, y - uy_ * r),
                        (x - ux_ * k + vx_ * k, y - uy_ * k + vy_ * k),
                        (x + vx_ * r, y + vy_ * r)))
    for i, (s, m, e) in enumerate(corners):
        arc(s, m, e)
        nxt = corners[(i + 1) % n][0]
        if abs(nxt[0] - e[0]) + abs(nxt[1] - e[1]) > 0.001:
            line(*e, *nxt, pcbnew.Edge_Cuts, 0.1)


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
    n = len(poly)
    for i, (x, y) in enumerate(poly):
        bx, by = poly[(i + 1) % n]
        ax, ay = poly[i - 1]
        lb, la = abs(bx - x) + abs(by - y), abs(x - ax) + abs(y - ay)
        vx, vy = (bx - x) / lb, (by - y) / lb
        ux, uy = (x - ax) / la, (y - ay) / la
        keepout([(x, y), (bx, by), (bx - vy * d, by + vx * d),
                 (x - vy * d, y + vx * d)])
        if ux * vy - uy * vx > 0:               # outer corner: follow the arc
            r = min(R_OUT, la / 2, lb / 2)
            cx, cy = x - ux * r + vx * r, y - uy * r + vy * r
            keepout([(x, y)] + [
                (cx + (r - d) * (-vx * math.cos(t) + ux * math.sin(t)),
                 cy + (r - d) * (-vy * math.cos(t) + uy * math.sin(t)))
                for t in [math.pi / 2 * q / 8 for q in range(9)]])
        else:                                   # inside corner
            r = min(R_IN, la / 2, lb / 2)
            keepout([(x - ux * r, y - uy * r), (x + vx * r, y + vy * r),
                     (x + vx * r - vy * d, y + vy * r + vx * d),
                     (x - ux * r - uy * d, y - uy * r + ux * d)])


def window(x1, y1, x2, y2, notch=None):
    """Milled window + a temporary keep-out so the router stays clear of it.
    notch: corner ("TL" "TR" "BR" "BL") -> (w, h) left standing, for a screw."""
    n = notch or {}
    w = []
    a, b = n.get("TL", (0, 0))
    w += [(x1, y1 + b), (x1 + a, y1 + b), (x1 + a, y1)] if a else [(x1, y1)]
    a, b = n.get("TR", (0, 0))
    w += [(x2 - a, y1), (x2 - a, y1 + b), (x2, y1 + b)] if a else [(x2, y1)]
    a, b = n.get("BR", (0, 0))
    w += [(x2, y2 - b), (x2 - a, y2 - b), (x2 - a, y2)] if a else [(x2, y2)]
    a, b = n.get("BL", (0, 0))
    w += [(x1 + a, y2), (x1 + a, y2 - b), (x1, y2 - b)] if a else [(x1, y2)]
    rounded(w, R_WIN, 2.0)
    pts = []
    for i, (x, y) in enumerate(w):      # 0.5 mm outwards on both edges
        (ax, ay), (bx, by) = w[i - 1], w[(i + 1) % len(w)]
        for dx, dy in ((x - ax, y - ay), (bx - x, by - y)):
            d = abs(dx) + abs(dy)
            x, y = x + 0.5 * dy / d, y - 0.5 * dx / d
        pts.append((x, y))
    keepout(pts)


poly = list(L.get("outline") or [(0, 0), (W, 0), (W, H0), (0, H0)])
if PLUG:                                # stretch the bottom edge by the band
    poly = [(x, H if y == H0 else y) for x, y in poly]
BOTTOM_W = max(x for x, y in poly if y == H) - \
    min(x for x, y in poly if y == H)
rounded(poly, R_OUT, R_IN)
edge_keepouts(poly)
for i, (x, y) in enumerate(L["m3"], 1):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", x, y,
          hide_ref=True)
for c in L.get("cuts", []):
    window(*c)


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
    c, x2, y2 = 1.4, mx + MOD_W, my + MOD_H     # corners cut: board is rounded
    o = [(mx + c, my), (x2 - c, my), (x2, my + c), (x2, y2 - c),
         (x2 - c, y2), (mx + c, y2), (mx, y2 - c), (mx, my + c)]
    for k in range(8):
        line(*o[k], *o[(k + 1) % 8], pcbnew.F_SilkS, 0.12)

    def fy(d):              # d mm from the header edge of the module
        return my + (MOD_H - d if flipped else d)
    chip_here = hosts(mx, my)
    rows_ = (5.9, 7.9) if chip_here else (5.5, 7.1)
    if flipped:
        rows_ = rows_[::-1]
    size = 1.2
    text(label, cx, fy(rows_[0]), size, bold=True)
    text(f"{addr_txt(chip)} <- 0x{1 << ch:02X}", cx, fy(rows_[1]), 0.9,
         bold=True)
    text("0.96in @0x3C  UPSIDE DOWN" if flipped else "128x64 0.96in @0x3C",
         cx, fy(MOD_H - 1.4), 0.8)
    if not chip_here:       # window behind the screen, clear of the M3 holes
        x1, x2 = mx + 3.6, mx + MOD_W - 3.6
        y1, y2 = sorted((fy(8.1), fy(25.2)))
        keep = {}
        for hx, hy in L["m3"]:
            if mx < hx < mx + MOD_W and my < hy < my + MOD_H:
                top, lft = hy < (y1 + y2) / 2, hx < cx
                w_ = hx + 3.3 - x1 if lft else x2 - hx + 3.3
                h_ = hy + 3.3 - y1 if top else y2 - hy + 3.3
                if h_ > 0.5:
                    keep[("T" if top else "B") + ("L" if lft else "R")] = \
                        (w_, max(h_, 2.0))
        window(x1, y1, x2, y2, keep)
    text("SDA SCL VCC GND" if flipped else "GND VCC SCL SDA",
         cx, sy + (-2.6 if flipped else 2.6), 0.8)
    if L.get("boxes"):                  # write-on label box under the screen
        rect(mx + 1.0, my + MOD_H + 0.5, mx + MOD_W - 1.0, my + MOD_H + 5.0,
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
    text(f"PCA9546A @0x{addr:02X}", ux + 2.75, uy - 8.7, 0.8)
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
    for ref, (px, py), order, tag in [
            ("P1", L["plugs"][0], ["GND", "VCC", "SCL", "SDA"], "OLED"),
            ("P2", L["plugs"][1], ["VCC", "GND", "SCL", "SDA"], "SENS")]:
        j = place("Connector_PinHeader_2.54mm",
                  "PinHeader_1x04_P2.54mm_Vertical", ref, f"IN {tag}",
                  px, py, rot=90, hide_ref=True,
                  pad_nets={str(i + 1): s for i, s in enumerate(order)},
                  lcsc="C429959",
                  note=f"pin header, cut 4 from a 1x40 strip ({tag} order)")
        p1, p4 = pad_xy(j, "1"), pad_xy(j, "4")
        if p1[0] > p4[0]:
            j.SetOrientationDegrees(270)
        p1, p4 = pad_xy(j, "1"), pad_xy(j, "4")
        q = j.GetPosition()
        j.SetPosition(pcbnew.VECTOR2I(q.x + mm(px - (p1[0] + p4[0]) / 2),
                                      q.y))
        for i, s in enumerate(order):
            text(s, px + (i - 1.5) * 2.54, py + 2.3, 0.8)
        if L.get("tags") == "below":
            text(tag, px, py + 3.5, 0.8, bold=True)
        else:
            text(tag, px - 6.1, py, 0.8, bold=True, angle=90)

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
    text("plug ONE into a 4-pin socket, screens out"
         if BOTTOM_W > 50 else "plug ONE in, screens out",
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
        text(lab, kx + (9.6 if size == 12 else 5.7),
             ky - (4.3 if size == 12 else 0), 1.2 if size == 12 else 1.0,
             bold=True)
    place("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U5", "PCF8574M",
          ex, ey, rot=erot, pad_nets=e_nets, lcsc="C5310792",
          note="8-bit I2C I/O expander @0x20 (keys P0..P3 to GND)")
    place("Capacitor_SMD", "C_0805_2012Metric", "C5", "100nF",
          *L["c5"], pad_nets={"1": "VCC", "2": "GND"},
          lcsc="C314285")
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
text("powered by", wx, wy - 0.7, 0.8, bold=True)
text("workshop-diy.org", wx, wy + 0.7, 0.8, bold=True)

# ---- Back: title, address table, big logo --------------------------------------
B = pcbnew.B_SilkS
bx, by, bw = L["back"]
text(L["title"], bx, by, 0.8, layer=B, bold=True)
for i, b in enumerate(L["blocks"]):
    by += 1.5
    text(f"write 1 byte to 0x{b[2]:02X}:", bx, by, 0.8, layer=B)
    entries = [f"0x{1 << m[3]:02X} {m[0].lower()}"
               for m in sorted(L["mods"], key=lambda m: m[3]) if m[5] == i]
    for k in range(0, len(entries), 2):
        by += 1.4
        text("  ".join(entries[k:k + 2]), bx, by, 0.8, layer=B)
if len(L["blocks"]) > 1:
    by += 1.5
    text("write 0x00 to the other one", bx, by, 0.8, layer=B)
if L.get("back_logo"):
    bx, by, bw = L["back_logo"]
    by -= 1.2
bh = svg_logo(LOGO, bx, by + 1.2 + bw * 0.5365 / 2, bw, layer=B, mirror=True)
by += 1.2 + bh
text("powered by", bx, by + 1.3, 0.9, layer=B, bold=True)
text("workshop-diy.org", bx, by + 2.7, 0.9, layer=B, bold=True)
if L.get("keys"):
    text("keys: PCF8574 @0x20, read P0..P3, 0 = pressed",
         *L["keys_note"], 0.8, layer=B)

board.Save(OUT)
board = pcbnew.LoadBoard(OUT)
print("dsn", pcbnew.ExportSpecctraDSN(board, BASE + ".dsn"))
with open(os.path.join(DIR, "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "Footprint", "LCSC", "Note"])
    w.writerows(BOM)
print("saved", OUT)
