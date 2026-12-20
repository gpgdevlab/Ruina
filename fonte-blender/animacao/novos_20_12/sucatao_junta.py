import json,glob,shutil,os,sys; sys.path[:0]=["pipeline",r"C:\home\claude\pylib"]
D="atlas/sucatao/"; [os.makedirs(D+s,exist_ok=True) for s in ("frames","meta")]
m=None
for p in (0,1,2):
    for f in glob.glob(D+f"p{p}/frames/*.png"): shutil.copy(f,D+"frames/")
    j=json.load(open(D+f"p{p}/meta/bocarra.json"))
    if m is None: m=j
    else: m["quadros"]+=j["quadros"]
m["quadros"].sort(key=lambda q:q["i"]); json.dump(m,open(D+"meta/bocarra.json","w"))
import pixelB_pack as P; P.pack("atlas/sucatao","sucatao")
