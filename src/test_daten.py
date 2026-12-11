"""Tests ohne Netz: python -m pytest -q"""
from daten_holen import serien_waehlen


def serie(text, studie, art="MR"):
    return {"SeriesDescription": text, "StudyInstanceUID": studie, "Modality": art}


def test_nimmt_bilder_vor_der_operation_und_ohne_kontrastmittel():
    vor = [serie("3D_AX_T1_postcontrast", "vor"), serie("3D_AX_T1_precontrast", "vor"),
           serie("2D_AX_T2_BLADE", "vor"), serie("3D_AX_T2_SPACE", "vor"), serie("3D_AX_T2_FLAIR", "vor"),
           serie("tumor seg - MR ref: 3D_AX_T2_SPACE", "vor", "SEG")]
    waehrend = [serie("3D_SAG_T1_MP2RAGE", "op"), serie("3D_AX_T2_SPACE", "op"),
                serie("tumor_residual seg - MR ref: 3D_AX_T2_SPACE", "op", "SEG")]
    t1, t2, maske = serien_waehlen(waehrend + vor)
    assert (t1["SeriesDescription"], t2["SeriesDescription"]) == ("3D_AX_T1_precontrast", "3D_AX_T2_SPACE")
    assert {t1["StudyInstanceUID"], t2["StudyInstanceUID"], maske["StudyInstanceUID"]} == {"vor"}


def test_ohne_echtes_t2_keine_auswahl():
    assert serien_waehlen([serie("3D_AX_T1_postcontrast", "a"), serie("3D_AX_T2_FLAIR", "a"),
                           serie("tumor seg - x", "a", "SEG")]) is None
