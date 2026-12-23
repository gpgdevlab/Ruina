#!/usr/bin/env python3
"""Resumo do torneio CPU x CPU (tools/torneio.gd).
Uso: python3 tools/torneio_resumo.py antes.jsonl [depois.jsonl]   (com dois arquivos mostra lado a lado)"""
import json, sys, math
from collections import defaultdict, Counter

FRACOS = {"jab", "soco_baixo"}
GOLPES = ["jab", "direto", "chute", "chute_alto", "soco_baixo", "rasteira", "gancho", "soco_ar", "chute_ar", "agarrao", "esp1", "esp2"]


def ler(arq):
    R = {"v": Counter(), "n": Counter(), "par": {}, "dur": [], "ko": 0, "tot": 0, "vir": [], "pior": [], "seqs": defaultdict(list),
         "dano": defaultdict(Counter), "usos": defaultdict(Counter), "ac": Counter(), "df": Counter(), "us": Counter(), "avisos": Counter(),
         "livre": 0, "preso": 0, "longe": 0, "sobra": []}
    for l in open(arq):
        if not l.strip(): continue
        o = json.loads(l); a, b = o["a"], o["b"]; va = 0; n = 0
        for w, como, seg, v1, v2, vir, pior in o["rounds"]:
            n += 1; R["tot"] += 1; R["dur"].append(seg); R["ko"] += como == "ko"; R["vir"].append(vir); R["pior"].append(pior)
            R["n"][a] += 1; R["n"][b] += 1
            p = {1: 1.0, 2: 0.0}.get(w, .5); va += p; R["v"][a] += p; R["v"][b] += 1 - p
            R["sobra"].append(max(v1, v2))
        R["par"][(a, b)] = va / max(1, n)
        for quem, s in zip((a, b), o["lados"]):
            for g, d in s["dano"].items(): R["dano"][quem][g] += d
            for g, u in s["usos"].items(): R["usos"][quem][g] += u; R["us"][g] += u
            for g, u in s["acertos"].items(): R["ac"][g] += u
            for g, u in s["defendidos"].items(): R["df"][g] += u
            for g, u in s["avisos"].items(): R["avisos"][g] += u
            R["seqs"][quem] += s["seqs"]
            for c in ("livre", "preso", "longe"): R[c] += s[c]
    return R


def dist(p, q):
    """0 = usam os golpes na mesma proporção, 1 = não têm nada em comum"""
    sp, sq = sum(p.values()) or 1, sum(q.values()) or 1
    return .5 * sum(abs(p[k] / sp - q[k] / sq) for k in set(p) | set(q))


def quadro(R):
    taxa = {k: R["v"][k] / R["n"][k] for k in R["n"]}
    seqs = [s for l in R["seqs"].values() for s in l]; ns = Counter(min(5, s[0]) for s in seqs)
    ids = sorted(taxa); D = [dist(R["usos"][a], R["usos"][b]) for i, a in enumerate(ids) for b in ids[i + 1:]]
    dano = Counter()
    for c in R["dano"].values(): dano.update(c)
    td = sum(dano.values()) or 1; m = sum(taxa.values()) / len(taxa); T = max(1, len(seqs)); n = max(1, R["tot"])
    dur = sorted(R["dur"]); est = Counter(s[2] for s in seqs if s[0] > 1)
    return {
        "rounds": R["tot"],
        "vitorias: desvio entre lutadores (%)": 100 * math.sqrt(sum((t - m) ** 2 for t in taxa.values()) / len(taxa)),
        "vitorias: melhor / pior (%)": "%s %.0f / %s %.0f" % (max(taxa, key=taxa.get), 100 * max(taxa.values()), min(taxa, key=taxa.get), 100 * min(taxa.values())),
        "confrontos acima de 75/25 (%)": 100 * sum(1 for v in R["par"].values() if v > .75 or v < .25) / max(1, len(R["par"])),
        "round: mediana (s)": dur[len(dur) // 2], "round: 10% mais curtos (s)": dur[len(dur) // 10], "por nocaute (%)": 100 * R["ko"] / n,
        "trocas de lider por round": sum(R["vir"]) / n,
        "vitorias de virada, 20% de vida atras (%)": 100 * sum(1 for p in R["pior"] if p <= -.2) / n,
        "sequencias de 1 golpe (%)": 100 * ns[1] / T, "de 2 (%)": 100 * ns[2] / T, "de 3 (%)": 100 * ns[3] / T, "de 4+ (%)": 100 * (ns[4] + ns[5]) / T,
        "sequencias diferentes (2+ golpes)": len(est),
        "dano medio da sequencia de 2+": sum(s[1] for s in seqs if s[0] > 1) / max(1, T - ns[1]), "maior sequencia (dano)": max(s[1] for s in seqs),
        "dano vindo de especial (%)": 100 * (dano["esp1"] + dano["esp2"]) / td, "dano vindo de agarrao (%)": 100 * dano["agarrao"] / td,
        "tempo preso (apanhando/defendendo) (%)": 100 * R["preso"] / max(1, R["preso"] + R["livre"]),
        "diferenca de jeito entre lutadores (0-100)": 100 * sum(D) / max(1, len(D)),
    }, taxa, dano, td


def main():
    Q = [quadro(ler(a)) for a in sys.argv[1:3]]
    print("%-46s" % "" + "".join("%22s" % n for n in ["antes", "depois"][:len(Q)]))
    for k in Q[0][0]: print("%-46s" % k + "".join("%22s" % (("%.1f" % q[0][k]) if isinstance(q[0][k], float) else q[0][k]) for q in Q))
    print("\nVITORIAS (%)"); u = Q[-1][1]
    for i in sorted(u, key=u.get, reverse=True): print("  %-10s" % i + "".join("%8.0f" % (100 * q[1].get(i, 0)) for q in Q))
    print("\nDANO POR GOLPE (%)")
    for g in GOLPES: print("  %-10s" % g + "".join("%8.1f" % (100 * q[2][g] / q[3]) for q in Q))


main()
