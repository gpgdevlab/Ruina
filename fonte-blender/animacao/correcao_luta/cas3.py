import json,sys
from PIL import Image
D="corr/am4/cassio/"; L=[("idle",0),("walk_fwd",4),("cross",4),("kick_round",3),("kick_round",8)]; C=Image.new("RGB",(2000,960),(70,68,84))
for n,(a,i) in enumerate(L):
    m=[z for z in json.load(open(D+f"meta/{a}.json"))["quadros"] if z["i"]==i][0]; im=Image.open(D+"frames/"+m["arquivo"]).convert("RGBA"); o=m["origem"]
    T=Image.new("RGB",(100,130),(70,68,84)); T.paste(im,(46-o[0],124-o[1]),im); C.paste(T.resize((400,520),0),(n*400,0)); hx=int(m["ossos"]["head"][0]*63)+46 if "ossos" in m else 55
    y=124-o[1]+im.getbbox()[1]-3; C.paste(T.crop((hx-18,y,hx+22,y+44)).resize((400,440),0),(n*400,520))
C.save("logs/cas3.png")
