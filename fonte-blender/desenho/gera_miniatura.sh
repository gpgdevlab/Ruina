#!/bin/bash
# Faz os retratos pequenos (32 e 24), do modelo ao PNG: a guia do rosto e depois miniatura.py (4 de cada vez).
# uso: gera_miniatura.sh <python com bpy> <pasta dos modelos: <id>.blend com a física pronta> <pasta das guias do rosto> <id>[:<skin>|:todas] ...
PY=$1; M=$2; G=$3; shift 3; A=$(cd "$(dirname "$0")" && pwd); mkdir -p "$G"; export PY M G A
# as skins com modelo próprio (PROPRIA, em desenha.py) têm também a sua guia: <id>_<skin>
um() {      # a pose e a largura são as do desenho grande; o giro conta a partir da cara, menos nos de lado
    cd "$A"; mapfile -t P < <("$PY" -B -c "import lutadores as L; p = list(L.POSE.get('$1', L.POSE['${1%%_*}'])); f = '${1%%_*}' in ('nyra', 'sael', 'cassio', 'thor', 'kobar'); p[1:7] = [p[1] if f else 30, max(-5, p[2]) if f else 0, p[3] * 1.25, 0, .05 * p[3] * 1.25, 0]; print(*p, sep='\n')")
    case ${1%%_*} in nyra|sael|cassio|thor|kobar) T=perfil;; esac      # os de lado (PERFIL em miniatura.py)
    [ "${1%%_*}" = crysse ] && T=sem=Glaive      # a lâmina dela passa na frente da máscara
    [ "${1%%_*}" = ilvar ] && T=sem=arco
    [ "${1%%_*}" = zahrak ] && T=sem=faca
    [ "${1%%_*}" = aster ] && T="sem=facal sem=facar"
    [ "${1%%_*}" = cambara ] && T="sem=petala0 sem=petala2"      # as pétalas da frente tapam o quadro pequeno
    "$PY" -B guia.py "$M/$1.blend" "${P[@]:0:7}" "$G/$1.npz" "${P[7]}" rosto $T | grep GUIA
}
export -f um
"$PY" -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import desenha as D
for a in sys.argv[2:]:
    i, _, s = a.partition(":"); print(*sorted({D.guia_de(i, x) for x in ([None, *D.skins(i)] if s == "todas" else [s or None])}), sep="\n")' "$A" "$@" | sort -u | xargs -P 4 -I{} bash -c 'um {}'
printf '%s\n' "$@" | xargs -P 4 -I{} "$PY" -B "$A/miniatura.py" "$G" "$A/../../assets/retratos" {}
