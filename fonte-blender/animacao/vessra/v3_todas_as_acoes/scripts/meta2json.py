import json,os,sys
d=sys.argv[1]; A={}
for f in sorted(os.listdir(d+"/meta")):
    m=json.load(open(d+"/meta/"+f)); A[m["acao"]]={"loop":m["loop"],"quadros":[{"ossos":q["ossos"]} for q in m["quadros"]]}
json.dump({"px_por_metro":63,"animacoes":A},open(sys.argv[2],"w"))
