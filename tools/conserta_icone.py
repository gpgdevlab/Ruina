#!/usr/bin/env python3
"""Conserta o ícone do Ruina.exe depois de exportar. Uso: python3 tools/conserta_icone.py Ruina.exe
O exportador do Godot 4.8 troca o desenho, mas grava o nome do grupo de ícones apontando para o lugar errado (o nome fica vazio),
e o Windows pode não achar o ícone novo. Aqui o ponteiro volta para o nome certo. Rodar de novo não muda nada."""
import struct, sys

NOME = b"\x04\x00" + "ICON".encode("utf-16le")      # tamanho + texto, como o Windows guarda

def secao_recursos(f):
    f.seek(0); cab = f.read(4096)
    pe, = struct.unpack_from("<I", cab, 0x3C); secoes, = struct.unpack_from("<H", cab, pe + 6); opc, = struct.unpack_from("<H", cab, pe + 20)
    for i in range(secoes):
        nome, _, _, tam, ini = struct.unpack_from("<8s4I", cab, pe + 24 + opc + 40 * i)
        if nome.rstrip(b"\0") == b".rsrc": return ini, tam
    sys.exit("este arquivo não tem recursos: exporte com o ícone configurado")

def conserta(arq):
    with open(arq, "r+b") as f:
        ini, tam = secao_recursos(f); f.seek(ini); d = f.read(tam)
        def entradas(p):                                     # tabela de recursos: [posição da entrada, nome, destino]
            n = sum(struct.unpack_from("<2H", d, p + 12))
            return [(p + 16 + 8 * i, *struct.unpack_from("<2I", d, p + 16 + 8 * i)) for i in range(n)]
        for _, tipo, destino in entradas(0):
            if tipo != 14: continue                          # 14 = grupo de ícones
            for pos, nome, _ in entradas(destino & 0x7FFFFFFF):
                if not nome & 0x80000000: return "o ícone já tem número, nada a consertar"
                if struct.unpack_from("<H", d, nome & 0x7FFFFFFF)[0]: return "o nome do ícone já está certo"
                certo = d.find(NOME)
                if certo < 0: sys.exit("não achei o nome do ícone no arquivo")
                f.seek(ini + pos); f.write(struct.pack("<I", 0x80000000 | certo))
                return "nome do ícone consertado"
    sys.exit("este arquivo não tem grupo de ícones")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    print(conserta(sys.argv[1]))
