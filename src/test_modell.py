import torch

from modell import SKALA, UNGUELTIG, Tart, UNet, tabellen, verlust_gewebe, verlust_sigma
from trainieren import aufteilen


def mio(netz):
    return sum(p.numel() for p in netz.parameters()) / 1e6


def test_groesse_passt_zum_paper():
    assert abs(mio(UNet()) - 23.1) < 0.1
    assert abs(mio(UNet(kanaele=(64, 128, 256, 512, 1024), bloecke=0)) - 31.0) < 0.1


def test_tart_gibt_einen_wert_pro_voxel_und_encoder_bleibt_fest():
    netz = Tart(UNet())
    netz.einfrieren(mit_transformer=True)
    netz.train()
    vorher = {k: v.clone() for k, v in netz.basis.encoder.state_dict().items()}
    aus = netz(torch.rand(2, 2, 64, 64))
    assert aus.shape == (2, 1, 64, 64)
    optimierer = torch.optim.Adam(p for p in netz.parameters() if p.requires_grad)
    aus.mean().backward()
    optimierer.step()
    assert all(torch.equal(v, vorher[k]) for k, v in netz.basis.encoder.state_dict().items())
    assert all(p.grad is not None for p in netz.parameters() if p.requires_grad)


def test_ungueltige_voxel_zaehlen_nicht():
    zu_klasse, zu_sigma = tabellen("cpu")
    labels = torch.tensor([[[11, 13], [15, UNGUELTIG]]])  # weiße Substanz, Liquor, Linse, ohne T2
    aus = torch.tensor([[[[0.07 * SKALA, 2.0 * SKALA], [99.0, 99.0]]]])
    assert verlust_sigma(aus, zu_sigma[labels]) < 1e-6
    logits = torch.zeros(1, 10, 2, 2)
    anders = logits.clone()
    anders[:, :, 1] = 50
    assert torch.isclose(verlust_gewebe(logits, zu_klasse[labels]), verlust_gewebe(anders, zu_klasse[labels]))


def test_aufteilung_ohne_ueberschneidung():
    personen = {f"IXI{i:03}" for i in range(1, 197)}
    t = aufteilen(personen)
    assert [len(t[k]) for k in ("test", "validierung", "training")] == [30, 16, 150]
    assert set().union(*t.values()) == personen and "IXI025" in t["test"]
    assert len(aufteilen(personen - {"IXI025"})["test"]) == 30
