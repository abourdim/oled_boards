#!/bin/bash
# export_all.sh : Gerbers + drill (zip) and basic-quality renders for every board folder.
cd "$(dirname "$0")"
for pcb in ${BOARDS:-*/oled_*.kicad_pcb */plug_in/oled_*.kicad_pcb}; do
  d=$(dirname $pcb); g=$d/gerbers; mkdir -p $g
  kicad-cli pcb export gerbers -o $g/ $pcb >/dev/null
  kicad-cli pcb export drill -o $g/ $pcb >/dev/null
  rm -f $d/gerbers.zip; (cd $g && zip -q ../gerbers.zip *)
  for side in top bottom; do
    nice -n 19 taskset -c ${CORE:-2} kicad-cli pcb render --quality basic --side $side \
      -w 1100 -h 860 --background opaque -o $d/$side.png $pcb >/dev/null 2>&1
  done
  echo "$d: $(ls $d | grep -c png) png, $(unzip -l $d/gerbers.zip | tail -1 | awk '{print $2}') gerber files"
done
