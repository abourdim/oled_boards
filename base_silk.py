# The print on the base board; run by build_base.py, which holds the helpers.
S, B_ = pcbnew.F_SilkS, pcbnew.B_SilkS
T_ = lambda s, x, y, size=.9, bold=True, **k: text(s, x, y, size, bold=bold, **k)


def group(name, x1, y1, x2, y2, top=True, size=1.0, at="bottom", c=1.2,
          skip="", tx=None, bottom=True):
    """Outline round the parts of one function, 45 degree corners, its name in
    a gap of the line. top=False, skip="L" or "R": open at the board edge."""
    half = len(name) * size * .46 + .5
    mx = tx or (x1 + x2) / 2
    ly = y2 if at == "bottom" else y1
    line_ = lambda *a: line(*a, S, .2)
    if skip != "L":
        line_(x1, y1 + (c if top else 0), x1, y2 - c)
        if bottom:
            line_(x1, y2 - c, x1 + c, y2)
    if skip != "R":
        line_(x2, y1 + (c if top else 0), x2, y2 - c)
        if bottom:
            line_(x2, y2 - c, x2 - c, y2)
    for y in (y1, y2):
        if y == y1 and not top or y == y2 and not bottom:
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


group("CHARGER + 5V BOOST", 4.4, 6.0, 27.0, 25.2, top=False)
group("BATTERY GUARD", 27.5, .6, 44.0, 25.2, top=False)
group("ON/OFF + 3V3", 44.5, .6, 62.2, 25.2, top=False)
group("BRAIN", 62.7, 3.2, W - 2.4, 25.2, skip="R")
group("SCREENS", 26.4, 26.5, 68.6, 32.1)
for x1, x2, skip, key in ((-.6, 14.2, "L", "KEY A"), (W - 13.9, W + .6, "R", "KEY B")):
    group("PORT", x1, 26.3, x2, 35.4, size=.8, at="top", skip=skip,
          tx=10.9 if skip == "L" else W - 11.0)
    xa, xb = (.6, 13.4) if skip == "L" else (W - 13.4, W - .6)
    group(key, xa, 36.1, xb, 43.6, size=.9, at="top", c=.8)
group("POWER OUT", 7.3, 58.9, 17.4, H - .5, size=.8, at="top", c=1.0, bottom=False)
group("SERIAL", 70.3, 59.8, 80.85, 67.4, size=.8, at="top", c=1.0, skip="L")

T_("USB-C", 22.8, 2.6)
T_("CHARGE", 22.8, 4.1)
T_("+", 32.6, 9.1, 1.1)
T_("-", 30.6, 9.1, 1.1)
T_("-", 37.76, 7.9, 1.1)
T_("+", 40.3, 7.9, 1.1)
T_("LiPo", 35.3, 9.1)
T_("OFF", 47.0, 7.2)
T_("ON", 53.0, 7.2)
T_("KEY", 58.4, 5.6)
T_("ESP32-C3", W - 11.8, 11.4, 1.2)
T_("SuperMini", W - 11.8, 13.3, 1.0)
T_("USB >", W - 11.8, 15.4, 1.0)
for x0, names in ((CX - 6.35, "GND VCC SCL SDA"), (CX + 6.35, "VCC GND SCL SDA")):
    for i, n in enumerate(names.split()):
        T_(n, x0 + (i - 1.5) * 2.54, 30.8, .8, False)
T_("OLED", CX - 14, SOCKET_Y)
T_("SENS", CX + 14, SOCKET_Y)
for n, y in (("GND", 28.7), ("3V3", 30.7), ("IO4", 32.7)):
    T_(n, 11.3, y, .85)
for n, y in (("IO10", 28.7), ("5V", 30.7), ("GND", 32.7)):
    T_(n, W - 11.4, y, .85)
for n, x in (("5V", 9.5), ("GND", 12.04), ("3V3", 14.58)):
    T_(n, x, 60.2, .8)
for n, x in (("GND", 71.6), ("3V3", 74.04), ("RX", 76.58), ("TX", 79.12)):
    T_(n, x, 61.9, .8)
T_("CABLE", 4.9, 48.0, .8, angle=90)
T_("ON", W - 4.9, 48.0, .8, angle=90)
logo = os.path.join(HERE, "assets", "logo_wdiy.svg")
svg_logo(logo, 6.9, 56.1, 7.0)
T_("powered by", 80.6, 56.0, .85)
T_("workshop-diy.org", 80.9, 57.6, .8)
# ---- the battery's place, on top
bx1, by1, bx2, by2 = BATTERY
rect(bx1, by1, bx2, by2, S, .25)
T_("LiPo", CX, 40.0, 3.2)
for i, s_ in enumerate(("1 cell, 3.7 V, 34 x 52 mm at most, 10 mm thick",
                        "2000 mAh or more: it charges at 2 A",
                        "foam tape + a strap through the two slots",
                        "check + and - on the plug before plugging in")):
    T_(s_, CX, 46.0 + i * 2.4, 1.05, i == 1)
svg_logo(logo, CX, 60.0, 14.0)
# ---- back: the 18650 holder, what is on which pin
text("18650 instead of the LiPo, NEVER BOTH", CX, 48.3, 1.3, layer=B_, bold=True)
text("holder A1AJ006 or A1BJ033", CX, 51.0, 1.1, layer=B_)
text("+", 20.0, 44.0, 3.0, layer=B_, bold=True)
text("-", 68.0, 44.0, 3.0, layer=B_, bold=True)
text("powered by workshop-diy.org", CX, 64.5, 1.1, layer=B_, bold=True)
text(TITLE, 37.0, 12.0, 1.4, layer=B_, bold=True)
for i, s_ in enumerate(("screens: SDA 8  SCL 9     IP5306: SDA 6  SCL 7  @0x75",
                        "keys: A = 1  B = 3  (0 = pressed)     battery / 2 = 0",
                        "ports: IO4  IO10     serial: RX 20  TX 21",
                        "SuperMini USB = program, other USB = charge")):
    text(s_, 37.0, 14.8 + i * 1.9, .9, layer=B_)
REFS = {"Q3": (47.6, 8.55), "C6": (28.6, 19.25), "C7": (32.3, 18.4), "R7": (28.85, 23.95),
        "C8": (30.9, 23.95), "R8": (34.4, 19.3), "R10": (36.4, 19.3), "R11": (38.55, 19.3),
        "C10": (40.75, 19.3), "R9": (43, 18.6), "R2": (9, 12.3), "C1": (12, 10.1),
        "C9": (34.4, 14.55), "Q1": (28.75, 11.6), "L1": (23.4, 19.9), "D1": (48.4, 17.3),
        "R13": (63.6, 31.0), "R14": (66.6, 31.0)}
