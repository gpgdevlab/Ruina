import json, glob, os, sys
d = sys.argv[1]; A = {}
for f in glob.glob(d + "/meta/*.json"):
    m = json.load(open(f)); A[m["acao"]] = {"quadros": [{"ossos": q["ossos"], "origem": q["origem"]} for q in m["quadros"]]}
json.dump({"px_por_metro": 63, "fps": 15, "animacoes": A}, open(d + "/odrane_meta.json", "w"))
os.makedirs(d + "/mj", exist_ok=True); os.replace(d + "/odrane_meta.json", d + "/mj/odrane.json"); print(sorted(A))
