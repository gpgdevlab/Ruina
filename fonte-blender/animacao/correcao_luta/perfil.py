"""CÁSSIO VERDAN, o detetive de fora: cabelo castanho penteado, sobretudo caramelo aberto, colete vinho, gravata petróleo,
luvas com soqueira de luz e a pistola de deslocamento (só aparece no especial: osso "pist")."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varenne import aba, olhos
import bmesh
# ---- a cabeça vem de outro corpo (rosto limpo) e é refeita com traços de homem
k0 = Kit("faro0", "thallow", "Thallow_Corpo"); k0.lisa(2)
sel = ((k0.dom == "head") | ((k0.dom == "neck_01") & (k0.P[:, 2] > 1.500))) & k0.used
hF = [f for f in k0.F if sel[list(f)].all()]; ids = np.unique(np.concatenate([np.array(f) for f in hF])); mp = {int(i): n for n, i in enumerate(ids)}
HP = k0.P[ids].copy(); hF = [tuple(mp[i] for i in f) for f in hF]; HD = k0.dom[ids]
q = np.clip((1.585 - HP[:, 2]) / .035, 0, 1) * np.clip((HP[:, 2] - 1.49) / .02, 0, 1)                 # queixo: mais largo e quadrado
HP[:, 0] *= 1 + .17 * q; HP[:, 1] -= .007 * q * (HP[:, 1] < -.08); HP[:, 2] -= .004 * q * (HP[:, 1] < -.06)
b = np.exp(-((HP[:, 2] - 1.626) / .007) ** 2) * (HP[:, 1] < -.095) * (np.abs(HP[:, 0]) < .055); HP[:, 1] -= .005 * b   # sobrancelha saltada
n_ = np.exp(-((HP[:, 2] - 1.592) / .018) ** 2) * (np.abs(HP[:, 0]) < .013) * (HP[:, 1] < -.13); HP[:, 1] -= .006 * n_  # nariz mais marcado
A0, A1, ES = V(0, -.016, 1.583), V(0, -.022, 1.712), V(1.20, 1.13, 1.13)
T = lambda p: (np.asarray(p, float) - A0) * ES + A1



for z in np.arange(1.46,1.66,.01):
    m=np.abs(HP[:,2]-z)<.005
    if m.any():
        p=HP[m]; h=HD[m]=="head"; print("PF z%.2f head y %.3f..%.3f  xmax %.3f | neck %s"%(z,p[h,1].min() if h.any() else 9,p[h,1].max() if h.any() else 9,np.abs(p[h,0]).max() if h.any() else 0,("%.3f..%.3f"%(p[~h,1].min(),p[~h,1].max())) if (~h).any() else "-"), " ".join("%.2f:%.3f"%(y,np.abs(p[np.abs(p[:,1]-y)<.008,0]).max()) for y in (-.13,-.10,-.07,-.04,-.01) if (np.abs(p[:,1]-y)<.008).any()))
