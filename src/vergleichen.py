"""Vergleicht alle Phase-1-Modelle je Validierungskopf, auch mit der einfachsten Methode:
Gewebe erkennen und den Tabellenwert einsetzen ("tabelle").   python src/vergleichen.py
"""
import itertools
import types

import numpy as np, torch
import trainieren as t
from modell import KLASSEN, SKALA, UNet, tabellen
D = t.Daten(); P = D.index["validierung"]; zk, zs = tabellen("cuda")
# je Klasse der häufigste Tabellenwert, nur aus Trainingsköpfen
h = np.zeros(256)
for p in D.index["training"][:10]: h += np.bincount(np.asarray(D.labels[np.flatnonzero(D.person == p)]).ravel(), minlength=256)
k, s = zk.cpu().numpy(), zs.cpu().numpy(); tab = torch.zeros(10)
for c in range(10):
    w = {}
    for l in range(len(k)):
        if k[l] == c and h[l]: w[float(s[l])] = w.get(float(s[l]), 0) + h[l]
    tab[c] = max(w, key=w.get); print(KLASSEN[c], {round(a, 3): int(b) for a, b in w.items()})
tab = tab.cuda()
class Tabelle(torch.nn.Module):
    def __init__(s, b): super().__init__(); s.b = b
    def forward(s, x): return (tab[s.b(x).argmax(1)] * SKALA).unsqueeze(1)
def lade(name, art):
    if art == "tabelle": n = UNet(); n.load_state_dict(torch.load("modelle/gewebe_k40_s0/netz.pt", weights_only=True)); return Tabelle(n).cuda()
    n, _ = t.bauen(types.SimpleNamespace(ziel="sigma", art=art, vortraining="gewebe_k40_s0")); n.load_state_dict(torch.load(f"modelle/sigma_{art}_k40_s0/netz.pt", weights_only=True)); return n
W = {}
for a in ["tabelle", "fixed", "trainable", "neu", "unet"]:
    n = lade(a, a); r = [t.auswerten(n, D, [p], "sigma") for p in P]
    W[a] = np.array([[x[c] for c in KLASSEN[1:9]] for x in r]); m = np.nanmean(W[a], 1)
    print(a, round(m.mean(), 4), "+-", round(m.std(), 4), dict(zip(KLASSEN[1:9], np.nanmean(W[a], 0).round(4).tolist())), "ohne Liquor", round(np.nanmean(np.delete(W[a], 2, 1)), 4)); del n; torch.cuda.empty_cache()
for a, b in itertools.combinations(W, 2):
    d = np.nanmean(W[a], 1) - np.nanmean(W[b], 1); rng = np.random.default_rng(0); bo = d[rng.integers(0, 16, (10000, 16))].mean(1)
    print(f"{a} - {b}: {d.mean():+.4f} [{np.quantile(bo,.025):+.4f}, {np.quantile(bo,.975):+.4f}]  {a} besser bei {(d<0).sum()}/16")
