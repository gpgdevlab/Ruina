"""Insere um quadro de passagem antes do impacto nas listas de chaves M["golpe"] = [(frame, pose, ease), ...] (17/12).

Regra ("corpo normal"): entre a última pose de preparação e o impacto precisa existir um sprite intermediário,
senão o membro sai de dobrado para esticado de um sprite para o outro. O jogo mostra só os quadros ímpares (15 fps).
  impacto = 1a chave com ease "out3"; se não houver, a chave depois da 1a com ease "in".
  insere (F, mix(PREP, IMPACTO, 0.5), "lin") com F = próximo ímpar depois da preparação, o impacto vai para F+2
  e todas as chaves seguintes andam o mesmo tanto (o golpe fica no máximo 1-2 sprites mais longo).
uso: python passagem.py arquivo.py golpe1,golpe2,...   (todas as ocorrências de cada M["golpe"] no arquivo)"""
import re, sys


def split_top(s):
    """separa por vírgula no nível 0 de parênteses/colchetes."""
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "([{": d += 1
        elif ch in ")]}": d -= 1
        if ch == "," and d == 0: out.append(cur); cur = ""
        else: cur += ch
    if cur.strip(): out.append(cur)
    return out


def fim(s, i):
    """índice do colchete que fecha o '[' em s[i]."""
    d = 0
    for j in range(i, len(s)):
        if s[j] in "([{": d += 1
        elif s[j] in ")]}":
            d -= 1
            if d == 0: return j
    raise ValueError("lista sem fim")


def patch_lista(txt):
    itens = [x.strip() for x in split_top(txt)]
    keys = []
    for it in itens:
        assert it.startswith("(") and it.endswith(")"), it
        parts = [p.strip() for p in split_top(it[1:-1])]
        keys.append(parts)
    eases = [k[2].strip('"') if len(k) > 2 else "" for k in keys]
    if "out3" in eases: k = eases.index("out3")
    elif "in" in eases: k = eases.index("in") + 1
    else: return None
    fp, fi = int(keys[k - 1][0]), int(keys[k][0])
    F = fp + 2 if fp % 2 else fp + 1
    delta = (F + 2) - fi
    novo = keys[:k] + [[str(F), "mix(%s, %s, 0.5)" % (keys[k - 1][1], keys[k][1]), '"lin"']]
    for kk in keys[k:]:
        kk = list(kk); kk[0] = str(int(kk[0]) + max(delta, 0)); novo.append(kk)
    return "[" + ", ".join("(" + ", ".join(x) + ")" for x in novo) + "]", (fp, fi, F, F + 2)


def main():
    path, nomes = sys.argv[1], sys.argv[2].split(",")
    s = open(path, encoding="utf-8").read()
    for n in nomes:
        pos, achou = 0, 0
        while True:
            m = re.compile(r'M\["%s"\] = \[' % n).search(s, pos)
            if not m: break
            i = m.end() - 1; j = fim(s, i)
            r = patch_lista(s[i + 1:j])
            if r:
                s = s[:i] + r[0] + s[j + 1:]; achou += 1
                print(n, "prep f%d impacto f%d -> passagem f%d impacto f%d" % r[1])
            pos = i + 1
        if not achou: print(n, "NÃO ACHADO")
    open(path, "w", encoding="utf-8").write(s)


main()
