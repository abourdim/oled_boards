#!/usr/bin/env python3
"""KiCad 9 schematics for the OLED boards, linked to their PCBs.

    python3 make_schematic.py NAME sch      write oled_NAME.kicad_sch
    python3 make_schematic.py NAME update   "Update PCB from Schematic": link the
                                            footprints, set values, fields, nets
    python3 make_schematic.py lib           write symbols/oled_boards.kicad_sym
                                            and footprints/oled_boards.pretty

NAME is as in make_board.sh (face3, clock ...), which runs both steps.
References come from build_boards.py and UUIDs are fixed per reference, so
running this again never re-annotates or unlinks a board.
"""
import csv
import os
import re
import subprocess
import sys
import tempfile
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
SYMS = os.environ.get("KICAD9_SYMBOL_DIR", "/usr/share/kicad/symbols")
FPS = os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
G = 1.27
# footprint name -> library nickname
FPLIB = {
    "PinSocket_1x04_P2.54mm_Vertical": "Connector_PinSocket_2.54mm",
    "PinSocket_1x06_P2.54mm_Vertical": "Connector_PinSocket_2.54mm",
    "PinHeader_1x04_P2.54mm_Vertical": "Connector_PinHeader_2.54mm",
    "PinHeader_1x04_P2.54mm_Horizontal": "oled_boards",   # no silk past the edge
    "TSSOP-16_4.4x5mm_P0.65mm": "Package_SO",
    "SOIC-16_3.9x9.9mm_P1.27mm": "Package_SO",
    "R_0805_2012Metric": "Resistor_SMD",
    "C_0805_2012Metric": "Capacitor_SMD",
    "SW_PUSH-12mm": "Button_Switch_THT",
    "SW_PUSH_6mm": "Button_Switch_THT",
    "MountingHole_3.2mm_M3": "MountingHole",
    "MountingHole_2.2mm_M2": "MountingHole",
}
# Pin tables (number, name, type), left side then right side, None = gap.
# PCA9546A: NXP data sheet, TSSOP16. PCF8574: SO16.
CHIPS = {
    "PCA9546APW": (
        [("16", "VDD", "power_in"), None, ("14", "SCL", "input"),
         ("15", "SDA", "bidirectional"), None, ("3", "~{RESET}", "input"),
         None, ("1", "A0", "input"), ("2", "A1", "input"),
         ("13", "A2", "input"), None, ("8", "VSS", "power_in")],
        [("5", "SC0", "bidirectional"), ("4", "SD0", "bidirectional"), None,
         ("7", "SC1", "bidirectional"), ("6", "SD1", "bidirectional"), None,
         ("10", "SC2", "bidirectional"), ("9", "SD2", "bidirectional"), None,
         ("12", "SC3", "bidirectional"), ("11", "SD3", "bidirectional"),
         None],
        "4-channel I2C switch with reset, TSSOP-16"),
    "PCF8574M": (
        [("16", "VDD", "power_in"), None, ("14", "SCL", "input"),
         ("15", "SDA", "bidirectional"), ("13", "~{INT}", "open_collector"),
         None, ("1", "A0", "input"), ("2", "A1", "input"),
         ("3", "A2", "input"), None, ("8", "VSS", "power_in")],
        [("4", "P0", "bidirectional"), ("5", "P1", "bidirectional"),
         ("6", "P2", "bidirectional"), ("7", "P3", "bidirectional"),
         ("9", "P4", "bidirectional"), ("10", "P5", "bidirectional"),
         ("11", "P6", "bidirectional"), ("12", "P7", "bidirectional"),
         None, None, None],
        "8-bit I2C I/O expander, SO-16"),
}


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def chip_symbol(name, prefix=""):
    left, right, desc = CHIPS[name]
    n, w = len(left), 7.62
    top = round((n - 1) / 2) * 2.54
    pins = []
    for side, x, a in ((left, -w - 2.54, 0), (right, w + 2.54, 180)):
        for i, p in enumerate(side):
            if p:
                pins.append(
                    f'(pin {p[2]} line (at {x:.2f} {top - i * 2.54:.2f} {a}) '
                    f'(length 2.54) (name {q(p[1])} (effects (font (size 1.27 '
                    f'1.27)))) (number {q(p[0])} (effects (font (size 1.27 '
                    f'1.27)))))')
    bot = top - (n - 1) * 2.54
    ef = "(effects (font (size 1.27 1.27)))"
    hid = "(effects (font (size 1.27 1.27)) (hide yes))"
    return (f'(symbol {q(prefix + name)} (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes)\n (property "Reference" "U" (at -7.62 '
            f'{top + 3.81:.2f} 0) {ef})\n (property "Value" {q(name)} (at 2.54 '
            f'{top + 3.81:.2f} 0) {ef})\n (property "Footprint" "" (at 0 0 0) '
            f'{hid})\n (property "Datasheet" "" (at 0 0 0) {hid})\n (property '
            f'"Description" {q(desc)} (at 0 0 0) {hid})\n (symbol '
            f'{q(name + "_0_1")} (rectangle (start {-w} {top + 2.54:.2f}) (end '
            f'{w} {bot - 2.54:.2f}) (stroke (width 0.254) (type default)) '
            f'(fill (type background))))\n (symbol {q(name + "_1_1")} '
            + "\n  ".join(pins) + ")\n (embedded_fonts no))")


def lib_symbol(lib, name):
    """A stock symbol, copied from the KiCad library and given its full id."""
    if lib == "oled_boards":
        return chip_symbol(name, "oled_boards:")
    t = open(f"{SYMS}/{lib}.kicad_sym", encoding="utf-8").read()
    i = t.index(f'\n\t(symbol "{name}"') + 2
    depth, quoted = 0, False
    for j in range(i, len(t)):
        c = t[j]
        if c == '"' and t[j - 1] != "\\":
            quoted = not quoted
        if not quoted:
            depth += (c == "(") - (c == ")")
            if depth == 0:
                break
    return t[i:j + 1].replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


if sys.argv[1] == "lib":
    os.makedirs(os.path.join(HERE, "symbols"), exist_ok=True)
    with open(os.path.join(HERE, "symbols", "oled_boards.kicad_sym"), "w",
              newline="\n") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator '
                '"make_schematic") (generator_version "9.0")\n'
                + "\n".join(chip_symbol(c) for c in CHIPS) + "\n)\n")
    # the plug: stock right-angle header without the silk that crosses the edge
    part_ = "PinHeader_1x04_P2.54mm_Horizontal"
    t = open(f"{FPS}/Connector_PinHeader_2.54mm.pretty/{part_}.kicad_mod",
             encoding="utf-8").read()
    t = re.sub(r"\n\t\(fp_(?:line|poly|circle|arc|rect)\n(?:\t\t.*\n)*?"
               r"\t\t\(layer \"F\.SilkS\"\)\n(?:\t\t.*\n)*?\t\)", "", t)
    pretty = os.path.join(HERE, "footprints", "oled_boards.pretty")
    os.makedirs(pretty, exist_ok=True)
    with open(os.path.join(pretty, part_ + ".kicad_mod"), "w",
              newline="\n") as f:
        f.write(t)
    sys.exit(0)

import pcbnew                                                    # noqa: E402

name, mode = sys.argv[1:3]
src = open(os.path.join(HERE, "build_boards.py"), encoding="utf-8").read()
ns = {"__file__": os.path.join(HERE, "build_boards.py")}
exec(src.split("name = sys.argv[1]")[0], ns)
L = ns["LAYOUTS"][name]
DIR = os.path.join(HERE, L["folder"])
PROJECT = f"oled_{name}"
PCB = os.path.join(DIR, PROJECT + ".kicad_pcb")
SCH = os.path.join(DIR, PROJECT + ".kicad_sch")


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"oled_boards/{name}/{key}"))


ROOT = uid("root")

# ============================================================================
if mode == "sch":
    board = pcbnew.LoadBoard(PCB)
    notes = {r["Ref"]: r for r in csv.DictReader(
        open(os.path.join(DIR, "bom.csv"), encoding="utf-8"))}
    parts = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H"):                 # mounting holes: board only
            continue
        nets = {p.GetNumber(): p.GetNetname() for p in fp.Pads()
                if p.GetNumber()}
        parts[ref] = dict(value=fp.GetValue(), nets=nets,
                          fp=str(fp.GetFPID().GetLibItemName()))
    body, used = [], {}

    def snap(v):
        return round(round(v / G) * G, 2)

    def text(s, x, y, size=1.8, bold=False):
        body.append(f'(text {q(s)} (exclude_from_sim no) (at {snap(x)} '
                    f'{snap(y)} 0) (effects (font (size {size} {size})'
                    f'{" (bold yes)" if bold else ""}) (justify left bottom)) '
                    f'(uuid "{uid(f"t{len(body)}")}"))')

    def label(net, x, y, a):
        just = "right" if a in (180, 270) else "left"
        body.append(f'(global_label {q(net)} (shape bidirectional) (at {x} {y} '
                    f'{a}) (fields_autoplaced yes) (effects (font (size 1.27 '
                    f'1.27)) (justify {just})) (uuid '
                    f'"{uid(f"l{len(body)}")}"))')

    def symbol(lib, sym, ref, x, y, value, refpos, valpos, extra=None,
               hide_ref=False):
        x, y = snap(x), snap(y)
        used[(lib, sym)] = 1
        extra = extra or {}
        power = lib == "power"

        def prop(k, v, dx, dy, hide=False, just=""):
            return (f'(property {q(k)} {q(v)} (at {round(x + dx, 2)} '
                    f'{round(y + dy, 2)} 0) (effects (font (size 1.27 1.27))'
                    f'{just}{" (hide yes)" if hide else ""}))')
        left = " (justify left)"
        s = [f'(symbol (lib_id "{lib}:{sym}") (at {x} {y} 0) (unit 1) '
             f'(exclude_from_sim no) (in_bom {"no" if power else "yes"}) '
             f'(on_board yes) (dnp no) (uuid "{uid(ref)}")',
             prop("Reference", ref, *refpos, hide=hide_ref,
                  just="" if power else left),
             prop("Value", value, *valpos, just="" if power else left),
             prop("Footprint", extra.get("Footprint", ""), 0, 0, True),
             prop("Datasheet", "", 0, 0, True),
             prop("Description", extra.get("Description", ""), 0, 0, True)]
        if "LCSC" in extra:
            s.append(prop("LCSC", extra["LCSC"], 0, 0, True))
        s.append(f'(instances (project {q(PROJECT)} (path "/{ROOT}" '
                 f'(reference {q(ref)}) (unit 1)))))')
        body.append("\n  ".join(s))
        return x, y

    def part(ref, lib, sym, x, y, pins, refpos, valpos):
        """pins: number -> (dx, dy, label angle), sheet axes (y down)."""
        p = parts.pop(ref)
        assert set(p["nets"]) == set(pins), (ref, p["nets"], pins)
        n = notes[ref]
        assert n["Value"] == p["value"], ref
        x, y = symbol(lib, sym, ref, x, y, p["value"], refpos, valpos,
                      dict(Footprint=f'{FPLIB[p["fp"]]}:{p["fp"]}',
                           LCSC=n["LCSC"], Description=n["Note"]))
        for num, (dx, dy, a) in pins.items():
            net_ = p["nets"][num]
            px, py = round(x + dx, 2), round(y + dy, 2)
            if net_ and not net_.startswith("unconnected-"):
                label(net_, px, py, a)
            else:
                body.append(f'(no_connect (at {px} {py}) (uuid '
                            f'"{uid(f"nc-{ref}-{num}")}"))')

    CONN = {str(i + 1): (-5.08, -2.54 + 2.54 * i, 180) for i in range(4)}
    TWO = {"1": (0, -3.81, 90), "2": (0, 3.81, 270)}
    KEY = {"1": (-5.08, 0, 180), "2": (5.08, 0, 0)}

    def chip_pins(sym):
        left, right, _ = CHIPS[sym]
        top = round((len(left) - 1) / 2) * 2.54
        out = {}
        for side, dx, a in ((left, -10.16, 180), (right, 10.16, 0)):
            for i, p in enumerate(side):
                if p:
                    out[p[0]] = (dx, round(i * 2.54 - top, 2), a)
        return out

    def chip(ref, x, y):
        sym = parts[ref]["value"]
        part(ref, "oled_boards", sym, x, y, chip_pins(sym), (-7.62, -20.3),
             (0, -20.3))

    big = len(L["mods"]) > 4
    text("I2C input" if L.get("one_plug") else
         "I2C input: use P1 or P2, same bus", 25, 27, 1.8, True)
    for ref, y in (("P1", 40), ("P2", 62)):
        if ref not in parts:
            continue
        part(ref, "Connector_Generic", "Conn_01x04", 48, y, CONN,
             (3.2, -1.0), (3.2, 1.6))
    text("I2C switches: write 1 << channel", 88, 27, 1.8, True)
    for i, b in enumerate(L["blocks"]):
        text(f"address 0x{b[2]:02X}", 100, 78 + i * 55, 1.5)
        chip(f"U{i + 1}", 108, 55 + i * 55)
    text("Screens (each at 0x3C)", 165, 27, 1.8, True)
    for i, m in enumerate(L["mods"]):
        x, y = 190 + (i // 4) * 62, 40 + (i % 4) * 22
        part(f"J{i + 1}", "Connector_Generic", "Conn_01x04", x, y, CONN,
             (3.2, -1.0), (3.2, 1.6))
        text(f"{m[0]}  0x{L['blocks'][m[5]][2]:02X} <- 0x{1 << m[3]:02X}",
             x - 17, y - 5.5, 1.3)
    if L.get("tof"):
        text("Distance sensor, always on the bus", 25, 87, 1.8, True)
        text("VL53L0X module  0x29", 31, 95, 1.3)
        part(f"J{len(L['mods']) + 1}", "Connector_Generic", "Conn_01x06", 48,
             104, {str(i + 1): (-5.08, -5.08 + 2.54 * i, 180)
                   for i in range(6)}, (3.2, -1.0), (3.2, 1.6))
    if L.get("keys"):
        text("Keys: pressed = 0", 25, 87, 1.8, True)
        for i, k in enumerate(L["keys"]):
            part(f"SW{i + 1}", "Switch", "SW_Push", 46, 96 + i * 11.5, KEY,
                 (-3.8, -3.6), (2.6, -3.6))
        text("address 0x20", 100, 135, 1.5)
        chip("U5", 108, 112)
    ry = 185 if big else 155
    text("Pull-ups (R1, R2 optional) and decoupling", 25, ry - 14, 1.8, True)
    for i, ref in enumerate(sorted(parts, key=lambda r: (r[0] != "R",
                                                         int(r[1:])))):
        part(ref, "Device", ref[0], 30 + i * 17, ry, TWO, (2.3, -1.2),
             (2.3, 1.6))
    assert not parts, parts
    # power symbols and flags: the supply comes in through P1 / P2
    fx = 215
    for i, (net_, dy) in enumerate((("VCC", 0), ("GND", 0))):
        x = snap(fx + i * 25)
        y = snap(ry - 18 if not big else ry)
        symbol("power", net_, f"#PWR0{i + 1}", x, y, net_,
               (0, 3.8), (0, -4.2 if net_ == "VCC" else 4.6), hide_ref=True)
        symbol("power", "PWR_FLAG", f"#FLG0{i + 1}", x + 10.16, y,
               "PWR_FLAG", (0, 2), (0, -4.2), hide_ref=True)
        body.append(f'(wire (pts (xy {x} {y}) (xy {snap(x + 10.16)} {y})) '
                    f'(stroke (width 0) (type default)) (uuid '
                    f'"{uid(f"w{i}")}"))')
    title = L["title"]
    out = [f'(kicad_sch (version 20250114) (generator "eeschema") '
           f'(generator_version "9.0") (uuid "{ROOT}") '
           f'(paper "{"A3" if big else "A4"}")',
           f'(title_block (title {q(title)}) (company "powered by '
           f'workshop-diy.org") (comment 1 "Generated by make_schematic.py"))',
           "(lib_symbols", *[lib_symbol(*k) for k in used], ")", *body,
           '(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)",
           ")"]
    with open(SCH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(DIR, "sym-lib-table"), "w", newline="\n") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "oled_boards")'
                f'(type "KiCad")(uri "${{KIPRJMOD}}/../symbols/oled_boards'
                '.kicad_sym")(options "")(descr "OLED boards chips"))\n)\n')
    with open(os.path.join(DIR, "fp-lib-table"), "w", newline="\n") as f:
        f.write('(fp_lib_table\n  (version 7)\n  (lib (name "oled_boards")'
                '(type "KiCad")(uri "${KIPRJMOD}/../footprints/'
                'oled_boards.pretty")(options "")(descr "OLED boards '
                'plug"))\n)\n')
    print("schematic", SCH)

# ============================================================================
if mode == "update":
    tmp = tempfile.mktemp(suffix=".net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                    "kicadsexpr", "-o", tmp, SCH], check=True,
                   stdout=subprocess.DEVNULL)
    t = open(tmp, encoding="utf-8").read()
    os.unlink(tmp)
    comps = {}
    for c in re.split(r"\n\s*\(comp\s", t.split("(libparts")[0])[1:]:
        g = {}
        for k, v in re.findall(r'\((ref|value|footprint|description) '
                               r'"((?:[^"\\]|\\.)*)"', c):
            g.setdefault(k, v)          # first one: later ones are properties
        g["uuid"] = [u for u in re.findall(r'\(tstamps "([^"]+)"', c)
                     if u != "/"][-1]
        comps[g["ref"]] = g
    want = {}
    for n in re.split(r"\n\s*\(net\s", t.split("(nets")[1])[1:]:
        nm = re.search(r'\(name "([^"]*)"', n)[1]
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',
                               n):
            want[(r, p)] = nm
    board = pcbnew.LoadBoard(PCB)
    changed, seen = 0, set()
    for fp in board.GetFootprints():
        ref, item = fp.GetReference(), str(fp.GetFPID().GetLibItemName())
        fp.SetFPID(pcbnew.LIB_ID(FPLIB[item], item))
        if ref.startswith("H"):                 # holes are not in the schematic
            fp.SetBoardOnly(True)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
            continue
        c = comps[ref]
        seen.add(ref)
        assert c["footprint"] == f"{FPLIB[item]}:{item}", (ref, c)
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        fp.SetSheetname("/")
        fp.SetSheetfile(os.path.basename(SCH))
        fp.SetValue(c["value"])
        fp.SetField("Description", c.get("description", ""))
        fp.GetFieldByName("Description").SetVisible(False)
        for p in fp.Pads():
            if not p.GetNumber():
                continue
            nm = want[(ref, p.GetNumber())]
            if p.GetNetname() == nm:
                continue
            if p.GetNetname() and not p.GetNetname().startswith("unconn"):
                raise SystemExit(f"{ref}.{p.GetNumber()}: PCB "
                                 f"{p.GetNetname()} != schematic {nm}")
            ni = board.FindNet(nm)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(board, nm)
                board.Add(ni)
            p.SetNet(ni)
            changed += 1
    assert seen == set(comps), seen ^ set(comps)
    board.Save(PCB)
    print(f"update PCB {name}: {len(seen)} parts linked, "
          f"{changed} no-connect nets added")
