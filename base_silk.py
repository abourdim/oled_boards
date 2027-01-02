# The print on the base board; run by build_base.py, which holds the helpers.
S, B_ = pcbnew.F_SilkS, pcbnew.B_SilkS
T_ = lambda s, x, y, size=.9, bold=True, **k: text(s, x, y, size, bold=bold, **k)
T_("USB-C", 22.6, 2.6)
T_("CHARGE", 22.6, 4.1)
T_("+", 32.6, 9.1, 1.1)
T_("-", 30.6, 9.1, 1.1)
T_("-", 37.76, 7.9, 1.1)
T_("+", 40.3, 7.9, 1.1)
T_("LiPo", 35.3, 9.1)
T_("OFF", 46.2, 7.2)
T_("ON", 51.6, 7.2)
T_("KEY", 58.6, 5.6)
T_("ESP32-C3", 78.2, 11.4, 1.2)
T_("SuperMini", 78.2, 13.3, 1.0)
T_("USB >", 78.2, 15.4, 1.0)
for x0, names in ((CX - 6.35, "GND VCC SCL SDA"), (CX + 6.35, "VCC GND SCL SDA")):
    for i, n in enumerate(names.split()):
        T_(n, x0 + (i - 1.5) * 2.54, 29.3, .8, False)
T_("OLED", CX - 14.3, SOCKET_Y, 1.0)
T_("SENS", CX + 14.3, SOCKET_Y, 1.0)
for n, y in (("5V", 36.0), ("GND", 38.54), ("3V3", 41.08)):
    T_(n, 9.4, y)
T_("OUT", 9.4, 33.6)
for n, y in (("IO4", 36.0), ("3V3", 38.0), ("GND", 40.0)):
    T_(n, 79.2, y)
for n, y in (("IO10", 47.5), ("5V", 49.5), ("GND", 51.5)):
    T_(n, 78.9, y)
for n, y in (("GND", 48.0), ("3V3", 50.54), ("RX20", 53.08), ("TX21", 55.62)):
    T_(n, 7.9, y)
T_("A", 27.0, 51.2, 1.4)
T_("B", 63.0, 51.2, 1.4)
T_("CABLE", 34.9, 57.5, .8)
T_("ON", 56.1, 57.5, .8)
logo = os.path.join(HERE, "assets", "logo_wdiy.svg")
lh = svg_logo(logo, CX, 42.0, 21.0)
T_("powered by", CX, 42.0 + lh / 2 + 1.8, .9)
T_("workshop-diy.org", CX, 42.0 + lh / 2 + 3.4, 1.1)
# ---- back: where the battery goes, and what is on which pin
bx1, by1, bx2, by2 = BATTERY
rect(bx1, by1, bx2, by2, B_, .2)
mx = (bx1 + bx2) / 2
text("LiPo HERE", mx, 36.0, 2.4, layer=B_, bold=True)
for i, s_ in enumerate(("1 cell, 3.7 V, 34 x 52 mm at most", "2000 mAh or more: it charges at 2 A",
                        "foam tape + a strap through the slots",
                        "check + and - on the plug before plugging in")):
    text(s_, mx, 40.5 + i * 2.2, 1.1, layer=B_, bold=i == 1)
svg_logo(logo, mx, 56.5, 13.0, layer=B_, mirror=True)
text(TITLE, 36.5, 10.5, 1.3, layer=B_, bold=True)
for i, s_ in enumerate(("screens: SDA 8  SCL 9     IP5306: SDA 6  SCL 7  @0x75",
                        "keys: A = 1  B = 3  (0 = pressed)     battery / 2 = 0",
                        "ports: IO4  IO10     UART: RX 20  TX 21",
                        "SuperMini USB = program, other USB = charge")):
    text(s_, 36.5, 13.2 + i * 1.9, .9, layer=B_)
