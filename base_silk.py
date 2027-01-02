# The print on the base board; run by build_base.py, which holds the helpers.
S, B_ = pcbnew.F_SilkS, pcbnew.B_SilkS
T_ = lambda s, x, y, size=.9, bold=True, **k: text(s, x, y, size, bold=bold, **k)


def group(name, x1, y1, x2, y2, top=True, size=1.0, at="bottom", c=1.2,
          skip=""):
    """Outline round the parts of one function, 45 degree corners, its name in
    a gap of the line. top=False, skip="L" or "R": open at the board edge."""
    half = len(name) * size * .46 + .5
    mx = (x1 + x2) / 2
    ly = y2 if at == "bottom" else y1
    line_ = lambda *a: line(*a, S, .2)
    if skip != "L":
        line_(x1, y1 + (c if top else 0), x1, y2 - c)
        line_(x1, y2 - c, x1 + c, y2)
    if skip != "R":
        line_(x2, y1 + (c if top else 0), x2, y2 - c)
        line_(x2, y2 - c, x2 - c, y2)
    for y in (y1, y2):
        if y == y1 and not top:
            continue
        if y == ly:
            line_(x1 + c, y, mx - half, y)
            line_(mx + half, y, x2 - c, y)
        else:
            line_(x1 + c, y, x2 - c, y)
    if top and skip != "L":
        line_(x1, y1 + c, x1 + c, y1)
    if top and skip != "R":
        line_(x2, y1 + c, x2 - c, y1)
    T_(name, mx, ly, size)


group("CHARGER + 5V BOOST", 8.4, 6.0, 31.0, 25.2, top=False)
group("BATTERY GUARD", 31.5, .6, 48.0, 25.2, top=False)
group("ON/OFF + 3V3", 48.5, .6, 66.2, 25.2, top=False)
group("BRAIN", 74.8, 3.2, 97.6, 25.2, skip="R")
group("SCREENS", CX - 17.5, 26.4, CX + 24.4, 32.0)
group("POWER OUT", -.6, 32.6, 11.8, 46.6, size=.9, skip="L")
group("SERIAL", .6, 48.0, 11.8, 61.6, size=.9)
group("PORTS", 88.1, 32.8, 100.6, 59.6, skip="R")
group("KEYS + LIGHTS", 14.0, 67.8, 86.0, 76.4, at="top")

T_("USB-C", 26.8, 2.6)
T_("CHARGE", 26.8, 4.1)
T_("+", 36.6, 9.1, 1.1)
T_("-", 34.6, 9.1, 1.1)
T_("-", 41.76, 7.9, 1.1)
T_("+", 44.3, 7.9, 1.1)
T_("LiPo", 39.3, 9.1)
T_("OFF", 51.0, 7.2)
T_("ON", 57.0, 7.2)
T_("KEY", 62.4, 5.6)
T_("ESP32-C3", 88.2, 11.4, 1.2)
T_("SuperMini", 88.2, 13.3, 1.0)
T_("USB >", 88.2, 15.4, 1.0)
for x0, names in ((CX - 6.35, "GND VCC SCL SDA"), (CX + 6.35, "VCC GND SCL SDA")):
    for i, n in enumerate(names.split()):
        T_(n, x0 + (i - 1.5) * 2.54, 30.7, .8, False)
T_("OLED", CX - 14, SOCKET_Y)
T_("SENS", CX + 14, SOCKET_Y)
for n, y in (("5V", 37.0), ("GND", 39.54), ("3V3", 42.08)):
    T_(n, 9.3, y)
for n, y in (("IO4", 38.0), ("3V3", 40.0), ("GND", 42.0)):
    T_(n, 90.1, y)
for n, y in (("IO10", 49.5), ("5V", 51.5), ("GND", 53.5)):
    T_(n, 90.1, y)
for n, y in (("GND", 51.0), ("3V3", 53.54), ("RX20", 56.08), ("TX21", 58.62)):
    T_(n, 8.2, y)
T_("A", 26.6, 70.4, 1.4)
T_("B", 73.4, 70.4, 1.4)
T_("CABLE", 36.0, 71.6, .8)
T_("ON", 64.0, 71.6, .8)
logo = os.path.join(HERE, "assets", "logo_wdiy.svg")
svg_logo(logo, 44.4, 71.9, 9.0)
T_("powered by", 55.3, 71.2)
T_("workshop-diy.org", 55.3, 72.8)
# ---- the battery's place, on top
bx1, by1, bx2, by2 = BATTERY
rect(bx1, by1, bx2, by2, S, .25)
mx = (bx1 + bx2) / 2
T_("LiPo", mx, 40.0, 3.2)
for i, s_ in enumerate(("1 cell, 3.7 V, 34 x 52 mm at most, 10 mm thick",
                        "2000 mAh or more: it charges at 2 A",
                        "foam tape + a strap through the two slots",
                        "check + and - on the plug before plugging in")):
    T_(s_, mx, 46.0 + i * 2.4, 1.1, i == 1)
# ---- back: the 18650 holder, what is on which pin
text("18650 instead of the LiPo, NEVER BOTH", CX, 52.5, 1.5, layer=B_, bold=True)
text("holder A1AJ006 or A1BJ033", CX, 55.5, 1.2, layer=B_)
text("+", 25.0, 48.0, 3.0, layer=B_, bold=True)
text("-", 75.0, 48.0, 3.0, layer=B_, bold=True)
svg_logo(logo, 37.0, 71.0, 10.0, layer=B_, mirror=True)
text("powered by workshop-diy.org", 58.0, 71.0, 1.0, layer=B_, bold=True)
text(TITLE, 41.0, 12.0, 1.4, layer=B_, bold=True)
for i, s_ in enumerate(("screens: SDA 8  SCL 9     IP5306: SDA 6  SCL 7  @0x75",
                        "keys: A = 1  B = 3  (0 = pressed)     battery / 2 = 0",
                        "ports: IO4  IO10     serial: RX 20  TX 21",
                        "SuperMini USB = program, other USB = charge")):
    text(s_, 41.0, 14.8 + i * 1.9, .9, layer=B_)
REFS = {"Q3": (51.6, 8.55), "C6": (32.6, 19.25), "C7": (36.3, 18.4), "R7": (32.85, 23.95),
        "C8": (34.9, 23.95), "R8": (38.4, 19.3), "R10": (40.4, 19.3), "R11": (42.55, 19.3),
        "C10": (44.75, 19.3), "R9": (47, 18.6), "R2": (13, 12.3), "C1": (16, 10.1),
        "C9": (38.4, 14.55), "Q1": (32.75, 11.6), "L1": (27.4, 19.9), "D1": (52.4, 17.3),
        "R13": (69.6, 31.0), "R14": (72.5, 31.0)}
