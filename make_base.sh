#!/bin/bash
# make_base.sh : build, autoroute, power copper, GND, schematic, ERC, DRC of the base board.
cd "$(dirname "$0")"
FR=${FR:-$HOME/.local/share/kicad/9.0/3rdparty/plugins/app_freerouting_kicad-plugin/jar/freerouting-2.6.0.jar}
CORE=${CORE:-2}; B=base_c3_lipo/oled_base
Q() { python3 build_base.py "$@" 2>&1 | grep -v -E "Debug|leak|destructor"; }
Q lib; Q build
nice -n 19 taskset -c $CORE java -Xmx1g -jar $FR -de $B.dsn -do $B.ses -mp ${PASSES:-60} --gui.enabled=false > base_c3_lipo/fr.log 2>&1
grep -o "incomplete connections: [0-9]*, clearance violations: [0-9]*" base_c3_lipo/fr.log | tail -1
Q finish; Q solid U2:9; Q prune; Q solid; Q sch; Q update
kicad-cli sch erc --severity-all -o base_c3_lipo/erc.rpt $B.kicad_sch >/dev/null
for try in 1 2 3 4; do
  kicad-cli pcb drc --schematic-parity --severity-all -o base_c3_lipo/drc.rpt $B.kicad_pcb >/dev/null
  S=$(grep -A3 '^\[starved_thermal' base_c3_lipo/drc.rpt | grep -io 'pad [0-9A-Z.]* \[GND\] of [A-Z0-9]*' | awk '{print $5":"$2}' | sort -u)
  [ -z "$S" ] && break
  Q solid $S
done
echo "DRC base: $(grep -o 'Found [0-9]* DRC violations' base_c3_lipo/drc.rpt), $(grep -o 'Found [0-9]* unconnected pads' base_c3_lipo/drc.rpt), $(grep -o 'Found [0-9]* Footprint errors' base_c3_lipo/drc.rpt), $(grep -o 'ERC messages: [0-9]*' base_c3_lipo/erc.rpt)"
kicad-cli sch export pdf -o base_c3_lipo/schematic.pdf $B.kicad_sch >/dev/null
rm -f $B.dsn $B.ses
