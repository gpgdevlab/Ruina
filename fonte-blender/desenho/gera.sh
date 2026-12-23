#!/bin/bash
# Faz os desenhos das telas de VS e de fim, do modelo ao PNG (4 lutadores de cada vez).
# uso: gera.sh <python com bpy> <pasta dos modelos: <id>.blend com a física pronta> <pasta das guias> <id>[:<skin>|:todas] ...
PY=$1; M=$2; G=$3; shift 3; A=$(cd "$(dirname "$0")" && pwd); mkdir -p "$G"; export PY M G A
# as skins do HEXAGOR que são outro robô têm modelo e guia próprios: hexagor_<forma>
"$PY" -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import desenha as D
for a in sys.argv[2:]:
    i, _, s = a.partition(":"); k = D.skins(i) if s == "todas" else [s or None]
    print(*sorted({f"{i}_{x}" if i == "hexagor" and x in D.FORMAS else i for x in k}), sep="\n")' "$A" "$@" | sort -u | xargs -P 4 -I{} bash -c 'cd "$A"; I={}; mapfile -t P < <("$PY" -B -c "import lutadores as L; print(*L.POSE.get(\"$I\", L.POSE[\"${I%%_*}\"]), sep=\"\n\")"); "$PY" -B guia.py "$M/{}.blend" "${P[@]:0:7}" "$G/{}.npz" "${P[7]}" | grep GUIA'
"$PY" -B "$A/desenha.py" "$G" "$A/../../assets/desenhos" "$@"
