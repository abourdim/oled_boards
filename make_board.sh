#!/bin/bash
# make_board.sh NAME : build, autoroute (Freerouting), pour GND, schematic, ERC, DRC.
# One CPU core, low priority. Set FR to your freerouting jar if it lives elsewhere.
cd "$(dirname "$0")"
N=$1
FR=${FR:-$HOME/.local/share/kicad/9.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-2.6.0.jar}
CORE=${CORE:-2}
Q() { python3 build_boards.py "$@" 2>&1 | grep -v -E "Debug|leak|destructor"; }
Q $N build
read D B < <(python3 build_boards.py $N paths 2>/dev/null | tail -1)
D=${D#$PWD/}; B=${B#$PWD/}
nice -n 19 taskset -c $CORE java -Xmx1g -jar $FR -de $B.dsn -do $B.ses -mp ${PASSES:-60} --gui.enabled=false > $D/fr.log 2>&1
grep -o "incomplete connections: [0-9]*, clearance violations: [0-9]*" $D/fr.log | tail -1
Q $N finish
Q $N solid
# schematic, then "Update PCB from Schematic"; ERC and DRC with parity below
S2() { python3 make_schematic.py "$@" 2>&1 | grep -v -E "Debug|leak|destructor"; }
S2 $N sch
S2 $N update
kicad-cli sch erc --severity-all -o $D/erc.rpt $B.kicad_sch >/dev/null
# DRC; pads with too few thermal spokes get a solid connection, then check again
for try in 1 2 3 4; do
  kicad-cli pcb drc --schematic-parity --severity-all -o $D/drc.rpt $B.kicad_pcb >/dev/null
  S=$(grep -A3 '^\[starved_thermal' $D/drc.rpt | grep -io 'pad [0-9]* \[GND\] of [A-Z0-9]*' | awk '{print $5":"$2}' | sort -u)
  [ -z "$S" ] && break
  Q $N solid $S
done
grep -q filled_polygon $B.kicad_pcb || echo "WARNING $N: the GND zones are not filled"
echo "DRC $N: $(grep -o 'Found [0-9]* DRC violations' $D/drc.rpt), $(grep -o 'Found [0-9]* unconnected pads' $D/drc.rpt), $(grep -o 'Found [0-9]* Footprint errors' $D/drc.rpt)$(grep -o 'ERC messages: [0-9]*' $D/erc.rpt | sed 's/^/, /')"
rm -f $B.dsn $B.ses $B.vias
