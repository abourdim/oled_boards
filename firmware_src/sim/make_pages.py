#!/usr/bin/env python3
"""Makes firmware/features.html for every board: a replay of the REAL firmware.

Each demo (demos/<board>.cpp) is compiled for the PC with stand-ins for the
Arduino core, the I2C bus and the SSD1306 driver (stubs/) and the real
Adafruit GFX library, then run by its script (scripts/<board>.txt) with a
simulated clock. Every picture the screens get and every line printed on
Serial is recorded and packed into one self-contained HTML page.

    python3 make_pages.py            all boards
    python3 make_pages.py clock      one board
Needs g++, and one board built once with PlatformIO (for the GFX library).
"""
import base64
import glob
import gzip
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)

ns = {"__file__": os.path.join(ROOT, "build_boards.py")}
exec(open(ns["__file__"], encoding="utf-8").read().split("name = sys.argv[1]")[0], ns)
LAYOUTS = ns["LAYOUTS"]
fw = {"__name__": "fw", "__file__": os.path.join(SRC, "make_firmware.py")}
exec(open(fw["__file__"], encoding="utf-8").read(), fw)
BOARDS = fw["BOARDS"]

# Chapters read from the serial log (boards that tell a story).
def log_chapter(bid, text, prev):
    if bid == "face3":
        m = re.match(r"^\[\s*[\d.]+ s\] (.*)", text)
        return m.group(1) if m and not text.endswith("fly...") else None
    if bid == "duo":
        m = re.match(r"^\[(\w+)\]$", text)
        return m.group(1).capitalize() if m else None
    if bid in ("robot8", "hands"):
        m = re.match(r"^\[(\w+)\] (.*)", text)
        return f"{m.group(1).capitalize()}: {m.group(2)}" if m else None
    if bid == "face4":
        if text.startswith("JOKE BOT: ") and prev == "":
            return "Joke: " + text[10:]
        if "TOUGH CROWD" in text:
            return "Joke flops: TOUGH CROWD!"
    return None


GAP = 80   # ms of playback for a fast-forward (a skip in the script)


SCRIPTS = {"macro": ["macro", "macro_board"]}

# Measured with PlatformIO (ESP32-C3): RAM bytes, flash bytes.
BUILD = {"face3": (15460, 335703), "face4": (15468, 336799), "robot8": (15468, 339175),
         "grid4": (33972, 336601), "banner": (15724, 332135), "clock": (20688, 407249),
         "dash": (15708, 336357), "macro": (15452, 340011),
         "hands": (15596, 340643), "duo": (15508, 337457)}

NOTES = {"clock": "With Wi-Fi time (include/secrets.h): RAM 40,020 bytes (12.2 %), flash 1,051,039 bytes (80.2 %).",
         "grid4": "The extra RAM is the 256x128 picture the four screens share."}

ESPHOME = {
    "face3": [("select", "Mood", "neutral, happy, sad, angry, surprised, sleepy, love, dizzy, silly, suspicious"),
              ("switch", "Auto drama", "a random mood every 5 s"), ("button", "Sneeze", "surprised, dizzy, happy")],
    "face4": [("select", "Mood", "10 moods"), ("switch", "Auto drama", "a random mood every 5 s"),
              ("button", "Sneeze", "surprised, dizzy, happy"),
              ("text", "Say", "type a sentence: it scrolls over the mouth while it talks")],
    "robot8": [("select", "Mood", "10 moods on 8 screens"), ("switch", "Auto drama", "a random mood every 5 s"),
               ("button", "Sneeze", "surprised, dizzy, happy")],
    "duo": [("select", "Mood", "10 moods"), ("switch", "Auto drama", "a random mood every 5 s"),
            ("sensor", "Distance", "m, if a VL53L0X is fitted"),
            ("button", "Sneeze", "surprised, dizzy, happy")],
    "hands": [("select", "Mood", "10 moods"), ("select", "Left hand / Right hand", "rock, paper, scissors, 1 to 5, thumbs up"),
              ("button", "Wave", "both hands wave for 3 s"),
              ("button", "Play rock / paper / scissors", "you against the robot's right hand"),
              ("switch", "Auto drama", "a random mood every 5 s"), ("button", "Sneeze", "surprised, dizzy, happy")],
    "grid4": [("select", "Scene", "Starfield, Bounce, Life"), ("text", "Bounce text", "up to 7 letters")],
    "banner": [("select", "Scene", "Ticker, Disco"),
               ("text", "Message", "scrolls over the 4 screens; Home Assistant can send one")],
    "clock": [("time", "SNTP time", "the time from the internet, in your time zone"),
              ("binary_sensor", "Key SET / plus / minus", "the 3 buttons, also usable in Home Assistant")],
    "dash": [("sensor", "Chip temperature", "°C"), ("sensor", "Wi-Fi signal", "dBm, shown as 4 bars"),
             ("sensor", "Free memory", "bytes"), ("sensor", "Boredom", "%, rises by itself"),
             ("button", "Entertain the robot", "boredom back to 0")],
    "macro": [("binary_sensor", "Key 1..4", "each press toggles its screen ON/OFF"),
              ("event", "esphome.oled_macro_key", "sent to Home Assistant with key: 1..4"),
              ("text", "Key 1..4 label", "the word on each screen (LAMP, MUSIC...)")],
}

AX, AY, AW, AH, MW, MH = 2.78, 7.0, 21.74, 10.87, 27.3, 27.8


def gfx_dir():
    hits = glob.glob(os.path.join(ROOT, "*", "firmware", ".pio", "libdeps", "*", "Adafruit GFX Library"))
    hits = [os.path.dirname(f) for h in hits
            for f in glob.glob(os.path.join(h, "**", "Adafruit_GFX.cpp"), recursive=True)]
    if not hits:
        sys.exit("Build one board once with PlatformIO first (./launch.sh build): the GFX library is needed.")
    return hits[0]


def simulate(bid, tmp):
    exe = os.path.join(tmp, bid)
    g = gfx_dir()
    subprocess.run(["g++", "-std=gnu++17", "-O2", "-w", "-I" + os.path.join(HERE, "stubs"), "-I" + g,
                    "-I" + os.path.join(SRC, "lib", "OledBoards", "src"),
                    "-I" + os.path.join(SRC, "lib", "Hands", "src"), "-o", exe,
                    os.path.join(HERE, "sim_main.cpp"), os.path.join(SRC, "demos", bid + ".cpp"),
                    *glob.glob(os.path.join(SRC, "lib", "OledBoards", "src", "*.cpp")),
                    os.path.join(g, "Adafruit_GFX.cpp")], check=True)
    frames, log, chapters, play = [], [], [], 0
    for sc in SCRIPTS.get(bid, [bid]):
        fb, lf = os.path.join(tmp, sc + ".bin"), os.path.join(tmp, sc + ".log")
        subprocess.run([exe, os.path.join(HERE, "scripts", sc + ".txt"), fb, lf], check=True,
                       stderr=subprocess.DEVNULL)
        n = len(LAYOUTS[bid]["mods"])
        data = open(fb, "rb").read()
        size = 6 + n * 1024
        run, prev_t = [], None
        for k in range(0, len(data), size):
            t, inv, keys = struct.unpack_from("<IBB", data, k)
            if prev_t is not None:
                play += (t - prev_t) if t - prev_t <= 500 else GAP
            prev_t = t
            run.append((t, play, inv, keys, data[k + 6:k + size]))
        frames += [(p, inv, keys, px) for t, p, inv, keys, px in run]

        def to_play(r):   # firmware time -> playback time (first frame at or after it)
            for t, p, *_ in run:
                if t >= r:
                    return p
            return run[-1][1]
        prev = None
        for line in open(lf, encoding="utf-8", errors="replace"):
            t, _, text = line.rstrip("\n").partition("\t")
            p = to_play(int(t))
            if text.startswith("@chapter "):
                chapters.append((p, text[9:]))
                continue
            c = log_chapter(bid, text, prev)
            if c:
                chapters.append((p, c))
            log.append((p, round(int(t) / 1000, 1), text))
            prev = text
        play += 1000
    return frames, log, chapters


def pack(frames, n):
    """XOR each screen with the previous frame (still parts become zeros), then gzip."""
    out = bytearray()
    prev = bytes(n * 1024)
    for t, inv, keys, px in frames:
        out += struct.pack("<IBB", t, inv, keys)
        out += bytes(a ^ b for a, b in zip(px, prev))
        prev = px
    return base64.b64encode(gzip.compress(bytes(out), 9)).decode()


def outline(L, d):
    """Board outline moved d mm inwards (TRIM in build_boards.py)."""
    p = L.get("outline") or [(0, 0), (L["W"], 0), (L["W"], L["H"]), (0, L["H"])]
    out = []
    for i, (x, y) in enumerate(p):
        (ax, ay), (bx, by) = p[i - 1], p[(i + 1) % len(p)]
        la, lb = math.hypot(x - ax, y - ay), math.hypot(bx - x, by - y)
        n1, n2 = ((y - ay) / la, (ax - x) / la), ((by - y) / lb, (x - bx) / lb)
        k = -d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append([round(x + (n1[0] + n2[0]) * k, 2), round(y + (n1[1] + n2[1]) * k, 2)])
    return out


def layout(bid):
    L = LAYOUTS[bid]
    mods = []
    for label, mx, my, ch, flipped, chip in L["mods"]:
        ay = my + MH - AY - AH if flipped else my + AY
        mods.append({"label": label, "x": mx, "y": my, "ax": mx + AX, "ay": ay, "flip": flipped,
                     "addr": "0x%02X" % L["blocks"][chip][2], "ch": ch})
    keys = [{"label": k[0], "x": k[1], "y": k[2], "size": k[3]} for k in L.get("keys", [])]
    return {"W": L["W"], "H": L["H"], "mods": mods, "keys": keys, "colon": L.get("colon"),
            "outline": outline(L, ns["TRIM"]), "cuts": L.get("cuts", []),
            "mw": MW, "mh": MH, "aw": AW, "ah": AH}


def main():
    want = sys.argv[1:] or list(BOARDS)
    tpl = open(os.path.join(HERE, "page_template.html"), encoding="utf-8").read()
    with tempfile.TemporaryDirectory() as tmp:
        for bid in want:
            folder, label, anim, what = BOARDS[bid]
            frames, log, chapters = simulate(bid, tmp)
            n = len(LAYOUTS[bid]["mods"])
            data = pack(frames, n)
            ram, flash = BUILD[bid]
            page = {
                "id": bid, "folder": folder, "label": label, "what": what, "anim": anim, "n": n,
                "layout": layout(bid), "frames": data, "nframes": len(frames),
                "chapters": chapters, "log": log, "esphome": ESPHOME[bid],
                "ram": ram, "flash": flash, "buildnote": NOTES.get(bid, ""),
                "switches": sorted({m["addr"] for m in layout(bid)["mods"]}),
            }
            html = tpl.replace("/*PAGE*/null", json.dumps(page, ensure_ascii=False, separators=(",", ":")))
            html = html.replace("@TITLE@", label.split(" ", 1)[1] + " - firmware features")
            out = os.path.join(ROOT, folder, "firmware", "features.html")
            open(out, "w", encoding="utf-8").write(html)
            print(f"{bid}: {len(frames)} frames, {len(chapters)} chapters, {len(log)} log lines, "
                  f"{len(html) // 1024} KB -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
