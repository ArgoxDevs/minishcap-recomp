#!/usr/bin/env bash
# Barrido de todas las salas (Linux): entra en cada una por varias de sus puertas y juega al azar. Falla (código 1) si el juego se cierra,
# se cuelga o se atasca en alguna, o si ejecuta rutinas sin traducir: las lista para añadirlas a games/dynamic_roots.txt.
#   scripts/sweep.sh [normal|historia|muerte] [fotogramas (1000)] [semilla (1)] [area:sala]...
# Necesita gcc, Python, el motor compilado (../gba-recomp o ENGINE) y TinyCC (GBA_PORT_CC, como gba-port). ROM: roms/minishcap_usa.gba.
# Resultados en out/sweep/, fuera de Git. «historia» inventa el progreso y alguna combinación imposible puede colgar también la consola.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
engine=$(readlink -f "${ENGINE:-../gba-recomp}")
mode=${1:-normal}; frames=${2:-1000}; seed=${3:-1}
shift $(($# < 3 ? $# : 3))
case "$mode" in normal | historia | muerte) ;; *) echo "modo desconocido: $mode" >&2; exit 2 ;; esac
rom=$root/roms/minishcap_usa.gba
w=$root/out/sweep/$mode-$seed
cores=$(nproc); procs=${PROCS:-$((cores > 2 ? cores - 1 : 1))}
rm -rf "$w"; mkdir -p "$w/res.d"

exe=$("$engine/target/release/gba-port" "$rom" --games "$root/games" --cache "$root/out/sweep/cache" --no-launch | tail -1)
[ -f "$(dirname "$exe")/game.so" ] || { echo "gba-port no ha dejado game.so: hace falta el reproductor precompilado (gba-port --build-player)" >&2; exit 2; }
cp "$(dirname "$exe")/game.so" "$w/"
rt=$engine/runtime
gcc -O2 -fwrapv -fno-strict-aliasing -w -rdynamic -DRT_GAME_SO -DRT_GAME -DRT_GAME_OPTS -I"$rt" -o "$w/sweep" \
    "$rt"/gba_{cpu,bus,sys,ppu,apu,state,save,bios}.c "$rt/game_so.c" games/minishcap_usa/*.c scripts/sweep.c -lm -ldl
python3 scripts/sweep_targets.py "$rom" "$@" > "$w/destinos.txt"
GAME_DIR=$root/games/minishcap_usa "$w/sweep" "$rom" "$w/destinos.txt" "$w/res" "$frames" "$seed" "$procs" "$mode" > /dev/null

bad=0
total=$(wc -l < "$w/destinos.txt"); good=$(grep -c ' bien ' "$w/res" || true)
echo "$mode, semilla $seed, $frames fotogramas: $good de $total destinos bien"
[ "$good" = "$total" ] || { grep -v ' bien ' "$w/res" || true; bad=1; }
cat "$w"/res.d/*.roots 2>/dev/null | grep -v '^#' | sort -u > "$w/raices.txt" || true
if [ -s "$w/raices.txt" ]; then echo "$(wc -l < "$w/raices.txt") rutinas sin traducir, en ${w#"$root"/}/raices.txt"; bad=1; fi
exit $bad
