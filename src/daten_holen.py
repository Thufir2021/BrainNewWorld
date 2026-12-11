"""Holt Köpfe aus öffentlichen Datenbanken und legt sie einheitlich ab.

    python src/daten_holen.py sharm 3     Gesunde mit 15 Gewebelabels (etwa 45 MB je Kopf)
    python src/daten_holen.py remind 3    Tumorpatienten mit Tumormaske
    python src/daten_holen.py zeigen      was liegt schon auf der Platte?

Jeder Kopf wird zu daten/<quelle>/<id>.npz mit 256 x 256 x 256 Voxeln, 1 mm, Achsen RAS:
    t1, t2   float16, 0 bis 1 (geteilt durch das 99,9. Perzentil)
    labels   uint8, SHARM: Gewebe 0 bis 16, ReMIND: 1 = Tumor
    gueltig  bool, True wo T1 und T2 beide Signal haben können
    info     JSON-Text: Quelle, Person, Kontrastmittel, Lizenz
"""
import io
import json
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ZIEL = Path(__file__).parent.parent / "daten"  # Daten liegen neben src/
SHARM = "https://ndownloader.figshare.com/files/61363684"
TCIA = "https://services.cancerimagingarchive.net/nbia-api/services/v1/"


def oeffnen(url, **kopf):
    return urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=120)


class Fernzugriff(io.RawIOBase):
    """Liest Teile einer Datei im Netz, damit man nicht das ganze 8-GB-Archiv laden muss."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        with oeffnen(url, Range="bytes=0-0") as r:
            self.laenge = int(r.headers["Content-Range"].split("/")[1])

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, versatz, bezug=0):
        self.pos = (0, self.pos, self.laenge)[bezug] + versatz
        return self.pos

    def readinto(self, puffer):
        if self.pos >= self.laenge:
            return 0
        ende = min(self.pos + len(puffer), self.laenge) - 1
        with oeffnen(self.url, Range=f"bytes={self.pos}-{ende}") as r:
            daten = r.read()
        puffer[:len(daten)] = daten
        self.pos += len(daten)
        return len(daten)


def normieren(bild):
    bild = np.clip(np.nan_to_num(bild), 0, None)
    return np.clip(bild / np.percentile(bild[bild > 0], 99.9), 0, 1).astype(np.float16)


def speichern(quelle, name, t1, t2, labels, gueltig, info):
    ordner = ZIEL / quelle
    ordner.mkdir(parents=True, exist_ok=True)
    # Erst fertig schreiben, dann umbenennen: ein Abbruch hinterlässt keine halben Köpfe.
    halb = ordner / f"{name}.teil"
    with open(halb, "wb") as f:
        np.savez_compressed(f, t1=normieren(t1), t2=normieren(t2), labels=labels.astype(np.uint8),
                            gueltig=gueltig, info=json.dumps(info, ensure_ascii=False))
    halb.replace(ordner / f"{name}.npz")
    print(f"{name}: {info}", flush=True)


def fehlt(quelle, name):
    return not (ZIEL / quelle / f"{name}.npz").exists()


def sharm(anzahl):
    from scipy.io import loadmat
    archiv = zipfile.ZipFile(io.BufferedReader(Fernzugriff(SHARM), 8 << 20))
    namen = sorted(n for n in archiv.namelist() if n.startswith("SHARM_") and n.endswith(".mat"))
    for n in namen[:anzahl]:
        name = Path(n).stem
        if not fehlt("sharm", name):
            continue
        k = loadmat(io.BytesIO(archiv.read(n)), squeeze_me=True, struct_as_record=False)["SHARM"]
        # T2 deckt den Hals nicht ab. Dort ist das Signal exakt 0.
        hoehe = (k.T2w > 0).any(axis=0)
        gueltig = np.broadcast_to(hoehe, k.T2w.shape)
        speichern("sharm", name, k.T1w, k.T2w, k.model, gueltig, {
            "person": str(k.reference), "feld": str(k.mf), "alter": float(k.age),
            "kommentar": str(k.comments), "kontrastmittel": False,
            "lizenz": "Figshare ohne Angabe, Bilder aus IXI (CC BY-SA 3.0)"})


def serien_waehlen(serien):
    """Voroperative T1, T2 und Tumormaske einer Person, oder None.

    Die Tumormaske gibt es nur vor der Operation. Ihre Studie ist deshalb die richtige."""
    def text(s):
        return s.get("SeriesDescription") or ""

    for maske in (s for s in serien if text(s).startswith("tumor seg")):
        bilder = [s for s in serien if s["Modality"] == "MR"
                  and s["StudyInstanceUID"] == maske["StudyInstanceUID"] and "FLAIR" not in text(s)]
        t1 = [s for s in bilder if "T1" in text(s)]
        t2 = [s for s in bilder if "T2" in text(s)]
        if t1 and t2:
            # T1 ohne Kontrastmittel passt zum Training auf Gesunden, 3D-T2 hat dünnere Schichten.
            return (min(t1, key=lambda s: "postcontrast" in text(s)),
                    min(t2, key=lambda s: not text(s).startswith("3D")), maske)
    return None


def dicom_laden(serie, ordner):
    with oeffnen(TCIA + "getImage?SeriesInstanceUID=" + serie["SeriesInstanceUID"]) as r:
        archiv = zipfile.ZipFile(io.BytesIO(r.read()))
    ordner.mkdir()
    for i, n in enumerate(x for x in archiv.namelist() if x.endswith(".dcm")):
        (ordner / f"{i:04}.dcm").write_bytes(archiv.read(n))
    return ordner


def maske_lesen(datei):
    """DICOM-SEG als SimpleITK-Bild. Leere Schichten fehlen in der Datei, deshalb nach Position einsortieren."""
    import pydicom
    import SimpleITK as sitk
    d = pydicom.dcmread(datei)
    gemeinsam = d.SharedFunctionalGroupsSequence[0]
    richtung = np.array(gemeinsam.PlaneOrientationSequence[0].ImageOrientationPatient, float)
    masse = gemeinsam.PixelMeasuresSequence[0]
    normale = np.cross(richtung[:3], richtung[3:])
    orte = np.array([f.PlanePositionSequence[0].ImagePositionPatient
                     for f in d.PerFrameFunctionalGroupsSequence], float)
    abstand = float(masse.get("SpacingBetweenSlices", masse.SliceThickness))
    tiefe = orte @ normale
    schicht = np.rint((tiefe - tiefe.min()) / abstand).astype(int)
    bilder = d.pixel_array.reshape(len(orte), d.Rows, d.Columns)
    voll = np.zeros((schicht.max() + 1, d.Rows, d.Columns), np.uint8)
    for s, b in zip(schicht, bilder):
        voll[s] |= b.astype(bool)
    bild = sitk.GetImageFromArray(voll)
    bild.SetSpacing([float(masse.PixelSpacing[1]), float(masse.PixelSpacing[0]), abstand])
    bild.SetOrigin(orte[tiefe.argmin()].tolist())
    bild.SetDirection(np.column_stack([richtung[:3], richtung[3:], normale]).ravel().tolist())
    return bild


def remind(anzahl):
    import SimpleITK as sitk
    with oeffnen(TCIA + "getSeries?Collection=ReMIND") as r:
        alle = json.load(r)
    personen = {}
    for s in alle:
        personen.setdefault(s["PatientID"], []).append(s)
    auswahl = {p: w for p in sorted(personen) if (w := serien_waehlen(personen[p]))}
    print(f"{len(auswahl)} von {len(personen)} Personen haben T1, T2 und Tumormaske vor der Operation, "
          f"{sum('postcontrast' not in w[0]['SeriesDescription'] for w in auswahl.values())} davon T1 ohne Kontrastmittel")
    # Personen ohne Kontrastmittel zuerst
    for p in sorted(auswahl, key=lambda p: "postcontrast" in auswahl[p][0]["SeriesDescription"])[:anzahl]:
        if not fehlt("remind", p):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            bilder = []
            for i, s in enumerate(auswahl[p][:2]):
                ordner = dicom_laden(s, Path(tmp) / str(i))
                leser = sitk.ImageSeriesReader()
                leser.SetFileNames(leser.GetGDCMSeriesFileNames(str(ordner)))
                bilder.append(sitk.Cast(leser.Execute(), sitk.sitkFloat32))
            maske = maske_lesen(next(dicom_laden(auswahl[p][2], Path(tmp) / "seg").iterdir()))
        mitte = np.array(bilder[0].TransformContinuousIndexToPhysicalPoint([(n - 1) / 2 for n in bilder[0].GetSize()]))

        def umrechnen(bild, art):
            r = sitk.ResampleImageFilter()
            r.SetSize([256] * 3)
            r.SetOutputSpacing([1.0] * 3)
            r.SetOutputDirection([-1, 0, 0, 0, -1, 0, 0, 0, 1])  # ITK rechnet in LPS, wir speichern RAS
            r.SetOutputOrigin((mitte + np.array([127.5, 127.5, -127.5])).tolist())
            r.SetInterpolator(art)
            return sitk.GetArrayFromImage(r.Execute(bild)).transpose(2, 1, 0)

        def ueberall(bild):
            eins = sitk.GetImageFromArray(np.ones(bild.GetSize()[::-1], np.uint8))
            eins.CopyInformation(bild)
            return umrechnen(eins, sitk.sitkNearestNeighbor) > 0

        t1, t2 = (umrechnen(b, sitk.sitkLinear) for b in bilder)
        tumor = umrechnen(maske, sitk.sitkNearestNeighbor)
        if not tumor.any():
            print(f"{p}: Tumormaske liegt außerhalb des Bildes, übersprungen")
            continue
        speichern("remind", p, t1, t2, tumor, ueberall(bilder[0]) & ueberall(bilder[1]), {
            "person": p, "t1": auswahl[p][0]["SeriesDescription"], "t2": auswahl[p][1]["SeriesDescription"],
            "kontrastmittel": "postcontrast" in auswahl[p][0]["SeriesDescription"],
            "tumor_ml": round(float(tumor.sum()) / 1000, 1), "lizenz": "CC BY 4.0"})


def zeigen():
    for quelle in ("sharm", "remind"):
        print(f"{quelle}: {len(list((ZIEL / quelle).glob('*.npz')))} Köpfe")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["sharm" | "remind" as quelle, anzahl] if anzahl.isdecimal():
            {"sharm": sharm, "remind": remind}[quelle](int(anzahl))
        case ["zeigen"]:
            zeigen()
        case _:
            sys.exit(__doc__)
