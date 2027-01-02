#!/usr/bin/env bash
# launch.sh - a friendly helper to build and flash this board's demo:
#   ✋ Robot with hands - Rock Paper Robot
#
#   ./launch.sh              show the menu
#   ./launch.sh <step>       run one step, for example: ./launch.sh flash
#
# Steps: check install builder wifi build ports flash monitor sim (features page) clean help
#
# Two ways to build the demo:
#   PlatformIO  (Arduino C++, src/main.cpp)   - the full fun demo, no Wi-Fi needed
#   ESPHome     (esphome/hands.yaml)        - controlled from a phone or Home Assistant
#
# Every command is printed (after a ▶) before it runs, so you can see
# exactly what the computer is doing.
# Overrides: BUILDER=pio|esphome PORT=/dev/ttyACM0 JOBS=2
#            PIO=/path/to/pio ESPHOME=/path/to/esphome

set -u
cd "$(dirname "$0")" || exit 1

# ---------------------------------------------------------------- Settings
BOARD="hands"
LABEL="✋ Robot with hands - Rock Paper Robot"
CONF=".launch.conf"                                  # remembers your last choices
[ -f "$CONF" ] && . "./$CONF"
BUILDER="${BUILDER:-${SAVED_BUILDER:-pio}}"
PORT="${PORT:-}"
JOBS="${JOBS:-1}"                                    # 1 = gentle on hot laptops; try 4 on a desktop
PIO_MIN="6.2.0"                                      # the pioarduino platform needs this
PENV="$HOME/.platformio/penv"
ESPHOME_VERSION="${ESPHOME_VERSION:-2026.7.3}"
EVENV="$HOME/esphome-venv"
NEED_GB=8                                            # first ESP32 build unpacks about 6 GB
SIM_URL="https://abourdim.github.io/oled_boards/animation/"

# ---------------------------------------------------------------- Colours
if [ -t 1 ]; then
  OFF=$'\e[0m'; BOLD=$'\e[1m'; DIM=$'\e[2m'
  RED=$'\e[31m'; GREEN=$'\e[32m'; YELLOW=$'\e[33m'; BLUE=$'\e[34m'
  MAGENTA=$'\e[35m'; CYAN=$'\e[36m'; WHITE=$'\e[97m'
else
  OFF=""; BOLD=""; DIM=""; RED=""; GREEN=""; YELLOW=""; BLUE=""; MAGENTA=""; CYAN=""; WHITE=""
fi
ok()    { printf '%s  ✅ %s%s\n' "$GREEN$BOLD" "$*" "$OFF"; }
bad()   { printf '%s  ❌ %s%s\n' "$RED$BOLD" "$*" "$OFF"; }
warn()  { printf '%s  ⚠️  %s%s\n' "$YELLOW$BOLD" "$*" "$OFF"; }
info()  { printf '%s  👉 %s%s\n' "$CYAN" "$*" "$OFF"; }
title() { printf '\n%s%s %s %s\n\n' "$MAGENTA$BOLD" "━━━" "$*" "━━━$OFF"; }

show_cmd() {   # print a command in bright colours
  local s="" a
  for a in "$@"; do case "$a" in *" "*) s+=" \"$a\"" ;; *) s+=" $a" ;; esac; done
  printf '%s  ▶%s%s\n' "$BOLD$YELLOW" "$WHITE${s//$HOME/\~}" "$OFF"
}
run() {        # show a command, then run it
  show_cmd "$@"
  "$@"
  local rc=$?
  [ $rc -ne 0 ] && bad "That command failed (code $rc)"
  return $rc
}
ask_yes() { local a; read -r -p "${BOLD}${BLUE}  ❓ $1 [y/N] ${OFF}" a; [[ "$a" =~ ^[yYoO] ]]; }
pause() { read -r -p "${DIM}  Press Enter to go back to the menu...${OFF}" _; }
save_conf() { printf 'SAVED_BUILDER=%s\n' "$BUILDER" > "$CONF"; }

# ---------------------------------------------------------------- Tools
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) WINDOWS=1; BIN=Scripts; EXE=".exe" ;;
  *) WINDOWS=0; BIN=bin; EXE="" ;;
esac
version_ge() { [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | head -n1)" = "$2" ]; }
tool_version() { "$1" --version 2>/dev/null | sed 's/.*version //; s/^Version: //' | tr -d '\r' | head -n1; }

find_pio() {   # $PIO, PlatformIO's own folder, then the PATH; old ones are skipped
  local c v
  for c in "${PIO:-}" "$PENV/$BIN/pio$EXE" "$(command -v pio 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    v="$(tool_version "$c")"
    [ -n "$v" ] && version_ge "$v" "$PIO_MIN" && { echo "$c"; return 0; }
  done
  return 1
}
find_esphome() {
  local c
  for c in "${ESPHOME:-}" "$EVENV/$BIN/esphome$EXE" "$(command -v esphome 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c" ] && [ -n "$(tool_version "$c")" ] && { echo "$c"; return 0; }
  done
  return 1
}
PIO_BIN="$(find_pio || true)"
ESPHOME_BIN="$(find_esphome || true)"
free_gb() { df -Pk "$HOME" | awk 'NR==2 {print int($4 / 1048576)}'; }

builder_name() { [ "$BUILDER" = esphome ] && echo "ESPHome" || echo "PlatformIO"; }
need_tool() {
  if [ "$BUILDER" = esphome ] && [ -z "$ESPHOME_BIN" ]; then bad "ESPHome is not installed (choose Install)"; return 1; fi
  if [ "$BUILDER" = pio ] && [ -z "$PIO_BIN" ]; then bad "PlatformIO $PIO_MIN+ is not installed (choose Install)"; return 1; fi
}
app_file() {
  local f=".pio/build/$BOARD/firmware.bin"
  [ "$BUILDER" = esphome ] && f="esphome/.esphome/build/oled-$BOARD/.pioenvs/oled-$BOARD/firmware.bin"
  [ -f "$f" ] && echo "$f"
}

# ---------------------------------------------------------------- USB ports
usb_ports() {   # one "port<TAB>description" line per USB serial port
  if [ -n "$PIO_BIN" ]; then
    "$PIO_BIN" device list --serial --json-output 2>/dev/null | python3 -c '
import json, sys
try:
    for p in json.load(sys.stdin):
        if p.get("hwid", "n/a") != "n/a":
            print(p["port"] + "\t" + p.get("description", ""))
except Exception:
    pass' 2>/dev/null
  else
    local p
    for p in /dev/ttyACM* /dev/ttyUSB* /dev/cu.usbmodem* /dev/cu.usbserial*; do
      [ -e "$p" ] && printf '%s\tUSB serial\n' "$p"
    done
  fi
}
pick_port() {   # sets PORT, asks when there are several boards
  [ -n "$PORT" ] && return 0
  local lines
  mapfile -t lines < <(usb_ports)
  if [ ${#lines[@]} -eq 0 ]; then
    bad "No USB board found"
    info "Check the cable (some cables only charge!). Still nothing? Hold BOOT on the ESP32-C3,"
    info "plug the USB-C in, then let go of BOOT: it starts in download mode."
    return 1
  elif [ ${#lines[@]} -eq 1 ]; then PORT="${lines[0]}"
  else
    info "Several USB boards found, pick one:"
    select PORT in "${lines[@]}"; do [ -n "$PORT" ] && break; done
  fi
  PORT="${PORT%%$'\t'*}"
  ok "Using $PORT"
}

# ---------------------------------------------------------------- Steps
do_check() {
  title "🔍 Check install"
  local problems=0 gb ports bin
  printf '%s  OS: %s · board: %s · builder: %s%s\n' "$DIM" "$(uname -sr)" "$BOARD" "$(builder_name)" "$OFF"
  if command -v python3 >/dev/null 2>&1; then ok "Python: $(python3 --version 2>&1)"
  else bad "No python3 (install it from python.org or: sudo apt install python3 python3-venv)"; problems=$((problems + 1)); fi
  if [ -n "$PIO_BIN" ]; then ok "PlatformIO $(tool_version "$PIO_BIN") (${PIO_BIN/$HOME/\~})"
  else bad "No PlatformIO $PIO_MIN or newer (choose Install)"; [ "$BUILDER" = pio ] && problems=$((problems + 1)); fi
  if [ -n "$ESPHOME_BIN" ]; then
    local v; v="$(tool_version "$ESPHOME_BIN")"
    if [ "$v" = "$ESPHOME_VERSION" ]; then ok "ESPHome $v (${ESPHOME_BIN/$HOME/\~})"
    else warn "ESPHome $v found, these configs were written for $ESPHOME_VERSION"; fi
  else
    if [ "$BUILDER" = esphome ]; then bad "No ESPHome (choose Install)"; problems=$((problems + 1))
    else info "No ESPHome (only needed for the ESPHome builder)"; fi
  fi
  if [ "$WINDOWS" = 1 ] || [ "$(uname -s)" = Darwin ] || id -nG | grep -qw dialout; then ok "You may use USB ports"
  else bad "You are not in the dialout group yet (Install can fix it)"; problems=$((problems + 1)); fi
  gb="$(free_gb)"
  if [ "$gb" -lt 2 ] || { [ ! -d "$HOME/.platformio/packages/framework-arduinoespressif32-libs" ] && [ "$gb" -lt "$NEED_GB" ]; }; then
    bad "Only $gb GB free: the first ESP32 build needs about $NEED_GB GB"; problems=$((problems + 1))
  else ok "Free disk space: $gb GB"; fi
  if [ "$BUILDER" = esphome ]; then
    [ -f esphome/secrets.yaml ] && ok "Wi-Fi settings: esphome/secrets.yaml" || { bad "No Wi-Fi settings yet (choose Wi-Fi)"; problems=$((problems + 1)); }
  elif [ "$BOARD" = clock ]; then
    [ -f include/secrets.h ] && ok "Wi-Fi settings for the clock: include/secrets.h" || info "No Wi-Fi for the clock: set the time with its buttons, or choose Wi-Fi"
  fi
  ports="$(usb_ports)"
  if [ -n "$ports" ]; then ok "USB board found:"; printf '%s\n' "$ports" | sed 's/^/        /'
  else warn "No USB board plugged in (only needed to flash and watch)"; fi
  bin="$(app_file)"
  if [ -n "$bin" ]; then ok "Built: $bin ($(( $(wc -c < "$bin") / 1024 )) kB)"
  else info "$LABEL is not built yet with $(builder_name) (choose Build)"; fi
  echo
  if [ $problems -eq 0 ]; then ok "Everything is ready! 🎉"; else warn "$problems thing(s) to fix"; fi
}

venv_ok() { [ -x "$1/$BIN/python$EXE" ] && "$1/$BIN/python$EXE" -m pip --version >/dev/null 2>&1; }
do_install() {
  title "📦 Install"
  command -v python3 >/dev/null 2>&1 || { bad "Install Python 3 first (python.org, or: sudo apt install python3 python3-venv)"; return 1; }
  if [ -n "$PIO_BIN" ]; then ok "PlatformIO $(tool_version "$PIO_BIN") is already there"
  else
    info "PlatformIO goes in its own folder: ${PENV/$HOME/\~}"
    venv_ok "$PENV" || run python3 -m venv "$PENV" || { info "Try: sudo apt install python3-venv"; return 1; }
    run "$PENV/$BIN/python$EXE" -m pip install -U platformio || return 1
    PIO_BIN="$(find_pio || true)"
    [ -n "$PIO_BIN" ] && ok "PlatformIO $(tool_version "$PIO_BIN") installed"
  fi
  if [ -n "$ESPHOME_BIN" ]; then ok "ESPHome $(tool_version "$ESPHOME_BIN") is already there"
  elif ask_yes "Also install ESPHome $ESPHOME_VERSION (for the phone / Home Assistant versions)?"; then
    venv_ok "$EVENV" || run python3 -m venv "$EVENV" || return 1
    run "$EVENV/$BIN/python$EXE" -m pip install "esphome==$ESPHOME_VERSION" || return 1
    ESPHOME_BIN="$(find_esphome || true)"
  fi
  if [ "$WINDOWS" = 0 ] && [ "$(uname -s)" != Darwin ] && ! id -nG | grep -qw dialout; then
    if ask_yes "Allow your user to use USB ports (adds you to the dialout group, needs sudo)?"; then
      run sudo usermod -aG dialout "$USER" && warn "Log out and back in for it to work"
    fi
  fi
}


do_builder() {
  title "🔧 Pick a builder"
  echo "  ${BOLD}1)${OFF} PlatformIO - the full fun demos (Arduino C++), work without Wi-Fi"
  echo "  ${BOLD}2)${OFF} ESPHome    - control it from your phone or Home Assistant (needs Wi-Fi)"
  local c; read -r -p "${BOLD}  Pick a number: ${OFF}" c
  case "$c" in 1) BUILDER=pio ;; 2) BUILDER=esphome ;; *) return ;; esac
  save_conf; ok "Builder: $(builder_name)"
}

do_wifi() {
  title "📶 Wi-Fi settings"
  info "Used by the clock (PlatformIO, for the time) and by every ESPHome version."
  local ssid pass ota
  read -r -p "${BOLD}  Wi-Fi name: ${OFF}" ssid
  [ -z "$ssid" ] && return
  read -r -s -p "${BOLD}  Wi-Fi password: ${OFF}" pass; echo
  mkdir -p include esphome
  SSID="$ssid" PASS="$pass" python3 - <<'PY'
import json, os, secrets
s, p = os.environ["SSID"], os.environ["PASS"]
q = json.dumps                     # "..." with \ and " escaped: valid C and YAML
open("include/secrets.h", "w").write(
    f'#define WIFI_SSID {q(s)}\n#define WIFI_PASS {q(p)}\n#define TZ_INFO "CET-1CEST,M3.5.0,M10.5.0/3"\n')
open("esphome/secrets.yaml", "w").write(
    f"wifi_ssid: {q(s)}\nwifi_password: {q(p)}\nota_password: {q(secrets.token_hex(8))}\n")
PY
  chmod 600 include/secrets.h esphome/secrets.yaml
  ok "Saved in include/secrets.h and esphome/secrets.yaml (they never go to GitHub)"
}

do_build() {
  title "🛠️  Build: $LABEL with $(builder_name)"
  need_tool || return 1
  if [ "$BUILDER" = pio ]; then
    run nice -n 10 "$PIO_BIN" run -e "$BOARD" -j "$JOBS" || return 1
  else
    [ -f esphome/secrets.yaml ] || { bad "Set the Wi-Fi first (choose Wi-Fi)"; return 1; }
    run nice -n 10 "$ESPHOME_BIN" compile "esphome/$BOARD.yaml" || return 1
  fi
  ok "Built! Now plug in the board and choose Flash."
}

do_ports() {
  title "🔌 Serial ports"
  local ports; ports="$(usb_ports)"
  if [ -n "$ports" ]; then printf '%s\n' "$ports" | sed 's/^/  /'
  else warn "No USB board found. Plug it in with a data cable."; fi
}

do_flash() {
  title "⚡ Flash: $LABEL with $(builder_name)"
  need_tool || return 1
  pick_port || return 1
  if [ "$BUILDER" = pio ]; then
    run nice -n 10 "$PIO_BIN" run -e "$BOARD" -j "$JOBS" -t upload --upload-port "$PORT" || return 1
  else
    [ -f esphome/secrets.yaml ] || { bad "Set the Wi-Fi first (choose Wi-Fi)"; return 1; }
    run "$ESPHOME_BIN" run "esphome/$BOARD.yaml" --device "$PORT" --no-logs || return 1
    info "Open http://oled-$BOARD.local on a phone on the same Wi-Fi to control it."
  fi
  ok "Flashed! Choose Monitor to see what it says."
}

do_monitor() {
  title "👀 Monitor (Ctrl+C to stop)"
  need_tool || return 1
  pick_port || return 1
  if [ "$BUILDER" = pio ]; then run "$PIO_BIN" device monitor -p "$PORT" -b 115200
  else run "$ESPHOME_BIN" logs "esphome/$BOARD.yaml" --device "$PORT"; fi
}


do_sim() {
  title "🌐 Features"
  local u="$SIM_URL#robot-head"
  if [ -f features.html ]; then
    u="$PWD/features.html"
    info "Opening features.html: every feature, replayed from the real firmware"
    info "Live, all boards: $SIM_URL#robot-head"
  else
    info "$u (see this board animated, no hardware needed)"
  fi
  if [ "$WINDOWS" = 1 ]; then start "" "$u"
  elif [ "$(uname -s)" = Darwin ]; then open "$u"
  else xdg-open "$u" >/dev/null 2>&1 & fi
}

do_clean() {
  title "🧹 Clean"
  ask_yes "Delete the build folders (.pio and esphome/.esphome)?" && run rm -rf .pio esphome/.esphome
}

do_help() {
  sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
}

menu() {
  while true; do
    printf '\n%s╭──────────────────────────────────────────────╮%s\n' "$CYAN$BOLD" "$OFF"
    printf '%s│   📺  OLED boards - demo firmware launcher   │%s\n' "$CYAN$BOLD" "$OFF"
    printf '%s╰──────────────────────────────────────────────╯%s\n' "$CYAN$BOLD" "$OFF"
    printf '  %s%s%s\n  Builder: %s%s%s\n\n' "$BOLD" "$LABEL" "$OFF" "$BOLD" "$(builder_name)" "$OFF"
    cat <<EOF
  ${BOLD} 1)${OFF} 🔍 Check install           ${BOLD} 6)${OFF} 🔌 List serial ports
  ${BOLD} 2)${OFF} 📦 Install                 ${BOLD} 7)${OFF} ⚡ Flash (build + upload)
  ${BOLD} 3)${OFF} 🔧 Pick a builder          ${BOLD} 8)${OFF} 👀 Monitor (see what it says)
  ${BOLD} 4)${OFF} 📶 Wi-Fi settings          ${BOLD} 9)${OFF} 🌐 Features (browser)
  ${BOLD} 5)${OFF} 🛠️  Build                   ${BOLD}10)${OFF} 🧹 Clean
                                ${BOLD} 0)${OFF} 👋 Quit
EOF
    local c; read -r -p "${BOLD}  Pick a number: ${OFF}" c
    case "$c" in
      1) do_check ;;   2) do_install ;; 3) do_builder ;;  4) do_wifi ;;
      5) do_build ;;   6) do_ports ;;   7) do_flash ;;    8) do_monitor ;;
      9) do_sim ;;     10) do_clean ;;
      0|q|Q) echo "  Bye! 👋"; exit 0 ;;
      *) continue ;;
    esac
    pause
  done
}

# ---------------------------------------------------------------- Main
case "${1:-menu}" in
  menu) menu ;;
  check) do_check ;;   install) do_install ;; builder) do_builder ;; wifi) do_wifi ;;
  build) do_build ;;   ports) do_ports ;;     flash) do_flash ;;     monitor) do_monitor ;;
  sim) do_sim ;;       clean) do_clean ;;
  help|-h|--help) do_help ;;
  *) bad "Unknown step: $1"; do_help; exit 1 ;;
esac
