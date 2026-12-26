#!/bin/bash
# make_board.sh NAME : build, autoroute (Freerouting), pour GND, DRC.
# One CPU core, low priority. Set FR to your freerouting jar if it lives elsewhere.
cd "$(dirname "$0")"
N=$1
FR=${FR:-$HOME/.local/share/kicad/9.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-2.6.0.jar}
CORE=${CORE:-2}
Q() { python3 build_boards.py "$@" 2>&1 | grep -v -E "Debug|leak|destructor"; }
Q $N build
D=$(python3 -c "import re;print(re.search(r'\"$N\": dict\(\s*folder=\"([^\"]+)\"',open('build_boards.py').read()).group(1))")
B=$D/oled_$N
nice -n 19 taskset -c $CORE java -Xmx1g -jar $FR -de $B.dsn -do $B.ses -mp 20 --gui.enabled=false > $D/fr.log 2>&1
grep -o "incomplete connections: [0-9]*, clearance violations: [0-9]*" $D/fr.log | tail -1
Q $N finish
kicad-cli pcb drc --severity-all -o $D/drc.rpt $B.kicad_pcb >/dev/null
S=$(grep -A3 '^\[starved_thermal' $D/drc.rpt | grep -o 'pad [0-9]* \[GND\] of [A-Z0-9]*' | awk '{print $5":"$2}' | sort -u)
if [ -n "$S" ]; then Q $N solid $S; kicad-cli pcb drc --severity-all -o $D/drc.rpt $B.kicad_pcb >/dev/null; fi
echo "DRC $N: $(grep -o 'Found [0-9]* DRC violations' $D/drc.rpt), $(grep -o 'Found [0-9]* unconnected pads' $D/drc.rpt)"
rm -f $B.dsn $B.ses
