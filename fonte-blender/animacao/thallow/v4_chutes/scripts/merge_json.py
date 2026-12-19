"""json de teste: o completo (pdm) com as ações do render parcial por cima (só para testes de ossos). merge_json.py base parcial saida_dir"""
import json, sys, os
b = json.load(open(sys.argv[1])); p = json.load(open(sys.argv[2]))
b["animacoes"].update(p["animacoes"]); os.makedirs(sys.argv[3], exist_ok=True)
json.dump(b, open(sys.argv[3] + "/thallow.json", "w"))
