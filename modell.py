"""CondNet-TART nach Abbildung 1 in Kubota et al. 2025 (Phys. Med. Biol. 70 105002).

Abweichungen, weil das Paper die Angabe nicht enthält oder nur zeichnet:
- Transformer: 8 Köpfe, innere Breite 1472, GELU (so gewählt, dass die 23,1 Mio. Parameter stimmen)
- Faltungen beim Vergrößern sind 2 x 2: nur damit hat das einfache U-Net die 31,0 Mio. Parameter des Papers
- Aufwärtsblöcke enden mit ReLU statt der gezeichneten Sigmoid, damit Gradienten nicht verschwinden
"""
import torch
from torch import nn
from torch.nn import functional as F

KLASSEN = ["Hintergrund", "Knochen", "Kleinhirn", "Liquor", "Graue Substanz", "Schleimhaut", "Haut",
           "Glaskörper", "Weiße Substanz", "Andere"]
UNGUELTIG = 255  # Voxel ohne T2-Signal

# SHARM-Label: (Klasse, Leitfähigkeit in S/m bei 10 kHz aus Tabelle 1 des Papers)
SHARM = {0: (0, 0.0), 2: (6, 0.10), 3: (9, 0.34), 4: (9, 0.04), 5: (1, 0.02), 6: (9, 0.08), 7: (2, 0.13),
         8: (2, 0.13), 9: (5, 0.07), 10: (4, 0.10), 11: (8, 0.07), 12: (9, 0.50), 13: (3, 2.0), 14: (7, 1.5),
         16: (9, 0.70)}  # 15 (Augenlinse) hat im Paper keinen Wert und zählt nicht mit
SKALA = (1 - 0.1) / 2.0  # Gleichung 2 mit tau = 0,1 und max(sigma) = 2,0


def tabellen(geraet):
    """Nachschlagetabellen SHARM-Label -> Klasse und -> Leitfähigkeit. Unbekanntes wird ungültig."""
    klasse = torch.full((256,), UNGUELTIG, dtype=torch.long)
    sigma = torch.full((256,), float("nan"))
    for label, (k, s) in SHARM.items():
        klasse[label], sigma[label] = k, s
    return klasse.to(geraet), sigma.to(geraet)


def doppelfaltung(ein, aus):
    return nn.Sequential(nn.Conv2d(ein, aus, 3, padding=1), nn.BatchNorm2d(aus), nn.ReLU(True),
                         nn.Conv2d(aus, aus, 3, padding=1), nn.BatchNorm2d(aus), nn.ReLU(True))


def hoch(ein, aus):
    return nn.Sequential(nn.Upsample(scale_factor=2, mode="bilinear"), nn.Conv2d(ein, aus, 2, padding="same"),
                         nn.BatchNorm2d(aus), nn.ReLU(True))


class UNet(nn.Module):
    """U-Net, auf Wunsch mit Transformer in der Mitte. ausgaenge=10 für Gewebe, 1 für Leitfähigkeit."""

    def __init__(self, ausgaenge=10, kanaele=(32, 64, 128, 256, 512), bloecke=6):
        super().__init__()
        self.encoder = nn.ModuleList(doppelfaltung(a, b) for a, b in zip((2, *kanaele), kanaele))
        breit = kanaele[-1]
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(breit, 8, 1472, dropout=0.0, activation="gelu", batch_first=True,
                                       norm_first=True), bloecke, enable_nested_tensor=False) if bloecke else None
        stufen = kanaele[-2::-1]
        self.hoch = nn.ModuleList(hoch(2 * k, k) for k in stufen)
        self.decoder = nn.ModuleList(doppelfaltung(2 * k, k) for k in stufen)
        self.ausgang = nn.Conv2d(kanaele[0], ausgaenge, 1)

    def merkmale(self, x):
        """Mitte des Netzes und die Ausgaben aller Decoder-Stufen."""
        skips = []
        for i, stufe in enumerate(self.encoder):
            x = stufe(F.max_pool2d(x, 2) if i else x)
            skips.append(x)
        if self.transformer:
            b, c, h, w = x.shape
            x = self.transformer(x.flatten(2).transpose(1, 2)).transpose(1, 2).reshape(b, c, h, w)
        mitte, stufen = x, []
        for auf, dec, skip in zip(self.hoch, self.decoder, skips[-2::-1]):
            x = dec(torch.cat([auf(x), skip], 1))
            stufen.append(x)
        return mitte, stufen

    def forward(self, x):
        return self.ausgang(self.merkmale(x)[1][-1])


class HochResidual(nn.Module):
    def __init__(self, ein, aus):
        super().__init__()
        self.weg = nn.Sequential(nn.BatchNorm2d(ein), nn.Conv2d(ein, aus, 2, padding="same"), nn.BatchNorm2d(aus))
        self.abkuerzung = nn.Conv2d(ein, aus, 1)

    def forward(self, x):
        x = F.interpolate(x, scale_factor=2, mode="bilinear")
        return F.relu(self.weg(x) + self.abkuerzung(x))


class AttentionGate(nn.Module):
    def __init__(self, k):
        super().__init__()
        self.g, self.x, self.psi = nn.Conv2d(k, k // 2, 1), nn.Conv2d(k, k // 2, 1), nn.Conv2d(k // 2, 1, 1)

    def forward(self, g, x):
        return x * torch.sigmoid(self.psi(F.relu(self.g(g) + self.x(x))))


class Tart(nn.Module):
    """Vortrainiertes Segmentierungsnetz plus neuer Zweig, der pro Voxel eine Leitfähigkeit ausgibt."""

    def __init__(self, segmentierung):
        super().__init__()
        self.basis = segmentierung
        self.hoch = nn.ModuleList(HochResidual(a, b) for a, b in ((512, 256), (512, 128), (256, 64), (128, 32)))
        self.tore = nn.ModuleList(AttentionGate(k) for k in (256, 128, 64, 32))
        self.karte = nn.Conv2d(64, 1, 3, padding=1)

    def einfrieren(self, mit_transformer):
        self.fest = [self.basis.encoder] + ([self.basis.transformer] if mit_transformer else [])
        for teil in self.fest:
            teil.requires_grad_(False)
        self.basis.ausgang.requires_grad_(False)  # wird für die Leitfähigkeit nicht benutzt

    def train(self, an=True):
        super().train(an)
        for teil in getattr(self, "fest", []):
            teil.eval()  # sonst ändern sich die Mittelwerte der BatchNorm trotz Einfrieren
        return self

    def forward(self, x):
        x, stufen = self.basis.merkmale(x)
        for auf, tor, stufe in zip(self.hoch, self.tore, stufen):
            x = auf(x)
            x = torch.cat([tor(x, stufe), x], 1)
        return self.karte(x)


def verlust_gewebe(logits, klasse):
    """0,5 Tversky + 0,5 BCE, nur auf gültigen Voxeln. Gewichte 0,3/0,7 nach Salehi 2017."""
    gueltig = (klasse != UNGUELTIG).unsqueeze(1)
    ziel = F.one_hot(klasse.clamp(max=len(KLASSEN) - 1), len(KLASSEN)).movedim(-1, 1) * gueltig
    logits = logits.float()
    bce = (F.binary_cross_entropy_with_logits(logits, ziel.float(), reduction="none") * gueltig).sum()
    bce = bce / (gueltig.sum() * len(KLASSEN)).clamp(min=1)
    p = torch.sigmoid(logits) * gueltig
    achsen = (0, 2, 3)
    treffer = (p * ziel).sum(achsen)
    falsch_pos, falsch_neg = (p * (1 - ziel)).sum(achsen), ((1 - p) * ziel).sum(achsen)
    tversky = (treffer + 1) / (treffer + 0.3 * falsch_pos + 0.7 * falsch_neg + 1)
    return 0.5 * (1 - tversky).mean() + 0.5 * bce


def verlust_sigma(ausgabe, sigma):
    """Mittlerer absoluter Fehler auf der skalierten Leitfähigkeit, ungültige Voxel (NaN) zählen nicht."""
    gueltig = ~sigma.isnan()
    return (ausgabe.squeeze(1).float() - sigma * SKALA)[gueltig].abs().mean()
