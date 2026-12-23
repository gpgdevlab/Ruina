#!/bin/bash
# Faz os desenhos das telas de VS e de fim, do modelo ao PNG (4 lutadores de cada vez).
# uso: gera.sh <python com bpy> <pasta dos modelos: <id>.blend com a física pronta> <pasta das guias> <id>[:<skin>|:todas] ...
PY=$1; M=$2; G=$3; shift 3; A=$(cd "$(dirname "$0")" && pwd); mkdir -p "$G"; export PY M G A
printf "%s\n" "${@%%:*}" | sort -u | xargs -P 4 -I{} bash -c 'cd "$A"; mapfile -t P < <("$PY" -B -c "import lutadores as L; print(*L.POSE[\"{}\"], sep=\"\n\")"); "$PY" -B guia.py "$M/{}.blend" "${P[@]:0:7}" "$G/{}.npz" "${P[7]}" | grep GUIA'
"$PY" -B "$A/desenha.py" "$G" "$A/../../assets/desenhos" "$@"
