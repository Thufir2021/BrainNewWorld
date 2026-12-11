"""Training und Auswertung für Phase 1.

    python src/trainieren.py schichten                          alle SHARM-Köpfe in 2D-Schichten zerlegen
    python src/trainieren.py gewebe --koepfe 40                 Vortraining: Gewebe erkennen
    python src/trainieren.py sigma --art trainable --koepfe 40  Leitfähigkeit, vortrainiert (auch: fixed)
    python src/trainieren.py sigma --art neu --koepfe 40        gleiches Netz ohne Vortraining (auch: unet)

Ergebnisse stehen in modelle/<name>/ergebnis.json. Die Testköpfe werden nur mit --test ausgewertet.
"""
import argparse
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch

from modell import KLASSEN, SKALA, UNGUELTIG, Tart, UNet, tabellen, verlust_gewebe, verlust_sigma

HIER = Path(__file__).parent.parent  # Projektordner, nicht src/
SCHICHTEN = HIER / "daten" / "schichten"
MODELLE = HIER / "modelle"


def aufteilen(personen):
    """Feste Aufteilung nach Person: 30 Test, 16 Validierung, Rest Training. IXI025 ist immer Test."""
    rest = sorted(p for p in personen if p != "IXI025")
    random.Random(0).shuffle(rest)
    n = 30 - ("IXI025" in personen)
    return {"test": rest[:n] + ["IXI025"] * (30 - n), "validierung": rest[n:n + 16], "training": rest[n + 16:]}


def schichten():
    dateien = sorted((HIER / "daten" / "sharm").glob("*.npz"))
    if len(dateien) != 196:
        raise SystemExit(f"Erst {len(dateien)} von 196 Köpfen geladen: python src/daten_holen.py sharm 196")
    SCHICHTEN.mkdir(parents=True, exist_ok=True)

    def lesen(datei):
        with np.load(datei) as d:
            labels = np.where(d["gueltig"], d["labels"], UNGUELTIG).astype(np.uint8)
            z = np.flatnonzero(((labels > 0) & (labels != UNGUELTIG)).any((0, 1)))
            bild = np.stack([d["t1"], d["t2"]])[..., z]
            return json.loads(str(d["info"]))["person"], bild.transpose(3, 0, 1, 2), labels[..., z].transpose(2, 0, 1)

    person, anzahl = [], 0
    with open(SCHICHTEN / "bilder.bin", "wb") as b, open(SCHICHTEN / "labels.bin", "wb") as l:
        with ThreadPoolExecutor(2) as pool:
            # In kleinen Gruppen, damit nicht alle Köpfe gleichzeitig im Speicher liegen.
            for i in range(0, len(dateien), 4):
                for p, bild, labels in pool.map(lesen, dateien[i:i + 4]):
                    b.write(np.ascontiguousarray(bild).tobytes())
                    l.write(np.ascontiguousarray(labels).tobytes())
                    person += [p] * len(labels)
                    anzahl += 1
    if len(set(person)) != anzahl:
        raise SystemExit("Eine Person kommt doppelt vor, die Aufteilung wäre nicht sauber.")
    (SCHICHTEN / "index.json").write_text(json.dumps({"person": person, **aufteilen(set(person))}), "utf-8")
    print(f"{anzahl} Köpfe, {len(person)} Schichten")


class Daten:
    def __init__(self):
        self.index = json.loads((SCHICHTEN / "index.json").read_text("utf-8"))
        self.person = np.array(self.index["person"])
        n = len(self.person)
        self.bilder = np.memmap(SCHICHTEN / "bilder.bin", np.float16, "r", shape=(n, 2, 256, 256))
        self.labels = np.memmap(SCHICHTEN / "labels.bin", np.uint8, "r", shape=(n, 256, 256))

    def stapel(self, auswahl, groesse):
        """Liefert Stapel auf der Grafikkarte und liest dabei drei im Voraus."""
        def lesen(i):
            i = np.sort(i)
            return torch.from_numpy(self.bilder[i]), torch.from_numpy(self.labels[i])

        teile = [auswahl[i:i + groesse] for i in range(0, len(auswahl), groesse)]
        with ThreadPoolExecutor(2) as pool:
            laufend = [pool.submit(lesen, t) for t in teile[:3]]
            for k in range(len(teile)):
                bild, labels = laufend.pop(0).result()
                if k + 3 < len(teile):
                    laufend.append(pool.submit(lesen, teile[k + 3]))
                yield bild.cuda().float(), labels.cuda().long()


@torch.no_grad()
def auswerten(netz, daten, personen, ziel):
    """Dice oder MAE (S/m) je Gewebe, erst pro Kopf und dann gemittelt. Hintergrund und Andere zählen nicht mit."""
    netz.eval()
    zu_klasse, zu_sigma = tabellen("cuda")
    je_kopf = []
    for p in personen:
        a, b = torch.zeros(10, device="cuda"), torch.zeros(10, device="cuda")
        for bild, labels in daten.stapel(np.flatnonzero(daten.person == p), 32):
            with torch.autocast("cuda", torch.bfloat16):
                aus = netz(bild)
            klasse = zu_klasse[labels]
            ok = klasse != UNGUELTIG
            if ziel == "gewebe":
                wahl = aus.argmax(1)[ok]
                a += 2 * torch.bincount(wahl[wahl == klasse[ok]], minlength=10)
                b += torch.bincount(wahl, minlength=10) + torch.bincount(klasse[ok], minlength=10)
            else:
                fehler = (aus.squeeze(1).float() / SKALA - zu_sigma[labels]).abs()[ok]
                a += torch.bincount(klasse[ok], fehler, minlength=10)
                b += torch.bincount(klasse[ok], minlength=10)
        je_kopf.append((a / b).cpu().numpy())
    werte = np.array(je_kopf)
    ergebnis = {k: round(float(w), 4) for k, w in zip(KLASSEN, np.nanmean(werte, 0))}
    kopfmittel = np.nanmean(werte[:, 1:9], 1)
    return {"mittel": round(float(kopfmittel.mean()), 4), "streuung": round(float(kopfmittel.std()), 4), **ergebnis}


def bauen(a):
    """Netz und Parametergruppen mit den Lernraten aus dem Paper."""
    if a.ziel == "gewebe":
        netz = UNet()
    elif a.art == "neu":
        netz = UNet(1)
    elif a.art == "unet":
        netz = UNet(1, (64, 128, 256, 512, 1024), 0)
    else:
        basis = UNet()
        basis.load_state_dict(torch.load(MODELLE / a.vortraining / "netz.pt", weights_only=True))
        netz = Tart(basis)
        netz.einfrieren(a.art == "fixed")
        alt = [p for p in basis.parameters() if p.requires_grad]
        neu = [p for n, p in netz.named_parameters() if not n.startswith("basis.")]
        return netz.cuda(), [{"params": alt, "lr": 1e-4 if a.art == "fixed" else 5e-4}, {"params": neu, "lr": 1e-3}]
    return netz.cuda(), [{"params": list(netz.parameters()), "lr": 1e-3}]


def trainieren(a):
    name = "_".join([a.ziel] + ([a.art] if a.ziel == "sigma" else []) + [f"k{a.koepfe}", f"s{a.startwert}"])
    ordner = MODELLE / name
    if (ordner / "ergebnis.json").exists():
        raise SystemExit(f"{name} ist schon fertig. Zum Wiederholen den Ordner löschen.")
    ordner.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(a.startwert)
    torch.backends.cudnn.benchmark = True
    zufall = np.random.default_rng(a.startwert)
    daten = Daten()
    personen = daten.index["training"][:a.koepfe]
    auswahl = np.flatnonzero(np.isin(daten.person, personen))
    netz, gruppen = bauen(a)
    optimierer = torch.optim.Adam(gruppen)
    zu_klasse, zu_sigma = tabellen("cuda")
    besser = max if a.ziel == "gewebe" else min
    bester, verlauf, beginn = None, [], time.time()
    print(f"{name}: {len(personen)} Köpfe, {len(auswahl)} Schichten, "
          f"{sum(p.numel() for p in netz.parameters()) / 1e6:.1f} Mio. Parameter", flush=True)
    for epoche in range(1, a.epochen + 1):
        netz.train()
        summe = torch.zeros((), device="cuda")
        zufall.shuffle(auswahl)
        for bild, labels in daten.stapel(auswahl, a.stapel):
            with torch.autocast("cuda", torch.bfloat16):
                aus = netz(bild)
            verlust = verlust_gewebe(aus, zu_klasse[labels]) if a.ziel == "gewebe" else verlust_sigma(aus, zu_sigma[labels])
            optimierer.zero_grad()
            verlust.backward()
            optimierer.step()
            summe += verlust.detach() * len(bild)
        wert = auswerten(netz, daten, daten.index["validierung"][:a.pruefkoepfe], a.ziel)["mittel"]
        if not np.isfinite(wert):
            raise SystemExit("Training ist entgleist (NaN).")
        verlauf.append({"epoche": epoche, "verlust": round(summe.item() / len(auswahl), 5), "validierung": wert})
        print(f"{verlauf[-1]} {(time.time() - beginn) / 60:.1f} min", flush=True)
        if bester is None or (wert != bester and besser(wert, bester) == wert):
            bester = wert
            torch.save(netz.state_dict(), ordner / "netz.pt")
    netz.load_state_dict(torch.load(ordner / "netz.pt", weights_only=True))
    ergebnis = {"einstellungen": vars(a), "minuten": round((time.time() - beginn) / 60, 1), "verlauf": verlauf,
                "validierung": auswerten(netz, daten, daten.index["validierung"], a.ziel)}
    if a.test:
        ergebnis["test"] = auswerten(netz, daten, daten.index["test"], a.ziel)
    (ordner / "ergebnis.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k in ("validierung", "test")}, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ziel", choices=["schichten", "gewebe", "sigma"])
    p.add_argument("--art", choices=["fixed", "trainable", "neu", "unet"], default="trainable")
    p.add_argument("--koepfe", type=int, default=40)
    p.add_argument("--pruefkoepfe", type=int, default=3, help="Köpfe für die Wahl der besten Epoche")
    p.add_argument("--epochen", type=int, default=30)
    p.add_argument("--stapel", type=int, default=32)
    p.add_argument("--startwert", type=int, default=0)
    p.add_argument("--vortraining", default="gewebe_k40_s0")
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    schichten() if a.ziel == "schichten" else trainieren(a)
