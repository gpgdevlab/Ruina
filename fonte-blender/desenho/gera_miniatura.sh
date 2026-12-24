#!/bin/bash
# Faz os retratos pequenos (32 e 24), do modelo ao PNG: a guia do rosto e depois miniatura.py (4 de cada vez).
# uso: gera_miniatura.sh <python com bpy> <pasta dos modelos: <id>.blend com a física pronta> <pasta das guias do rosto> <id>[:<skin>|:todas] ...
PY=$1; M=$2; G=$3; shift 3; A=$(cd "$(dirname "$0")" && pwd); mkdir -p "$G"; export PY M G A
um() {      # a pose e a largura são as do desenho grande; o giro conta a partir da cara
    cd "$A"; mapfile -t P < <("$PY" -B -c "import lutadores as L; p = list(L.POSE['$1']); p[1:7] = [30, 0, p[3] * 1.25, 0, .05 * p[3] * 1.25, 0]; print(*p, sep='\n')")
    [ "$1" = crysse ] && T=sem=Glaive      # a lâmina dela passa na frente da máscara
    "$PY" -B guia.py "$M/$1.blend" "${P[@]:0:7}" "$G/$1.npz" "${P[7]}" rosto $T | grep GUIA
}
export -f um
printf '%s\n' "${@%%:*}" | sort -u | xargs -P 4 -I{} bash -c 'um {}'
printf '%s\n' "$@" | xargs -P 4 -I{} "$PY" -B "$A/miniatura.py" "$G" "$A/../../assets/retratos" {}
