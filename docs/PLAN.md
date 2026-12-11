# BrainNewWorld: Plan

Vor einer Hirntumor-OP wird die Handmotorik mit nTMS kartiert. Das Navigationssystem rechnet dabei mit einem stark vereinfachten Kopfmodell und berücksichtigt nicht, dass Nekrose, aktiver Tumor und Ödem Strom unterschiedlich leiten. Die Karte liegt im Mittel 11,4 mm neben der direkten Stimulation in der OP (Weiss Lucas 2020); ein Teil davon kann am Kopfmodell liegen. BrainNewWorld schätzt die Leitfähigkeit jedes Voxels direkt aus T1 und T2, damit das E-Feld und damit Hotspot und CoG genauer werden.

Nur Forschung · Literatur: `RECHERCHE.md`

## Ziel

- σ pro Voxel aus T1 + T2, vor allem im Tumor (Nekrose, aktiver Rand, Ödem)
- damit das nTMS-E-Feld berechnen → Hotspot und CoG genauer, geprüft an DCS/DES
- Vorlage: Kubota Paper 1 (CondNet-TART), 2 (Lokalisation), 3 (Tumor-σ)
- Kernproblem: keine gemessenen σ-Karten bei 10 kHz → Ziele sind Annahmen

## Stand

- **Phase 0:** SHARM gegen SimNIBS, Dice: Hirn 0,95 · WM 0,87 · GM 0,83 · Liquor 0,72 · Schädel 0,63
  - Schädel in SHARM 40–60 % dicker, systematisch
- **Phase 1:** Nachbau erfüllt (Dice 0,897, TART > U-Net)
  - MAE: Gewebe + Tabelle 0,052 · TART 0,054 · U-Net 0,065 S/m
  - Tabelle hält mit, weil jedes Gewebe nur einen Zielwert hat → ein Vorteil ist nur im Tumor möglich
  - Vortraining hilft (16/16 Köpfe), vor allem im Liquor

## Fahrplan

| | Titel | Inhalt |
|---|---|---|
| I | Schädel-Frage | SHARM, SimNIBS und IXI025 vergleichen, Quelle für Schädel und Liquor wählen |
| II | Tumorköpfe ohne Loch | TumorSynth-Zonen + `charm` + `add_tissues_to_upsampled`, Test mit/ohne Inpainting |
| III | TCIA-Daten | Tumorköpfe mit Schädel suchen, Lizenz und Sequenzen prüfen |
| IV | σ-Ziele Tumor | Werte für Nekrose, aktiven Tumor und Ödem nach gemessener Reihenfolge |
| V | Modell im Tumor | CondNet-TART auf Tumorköpfen trainieren, gegen Tabelle und Formel |
| VI | Karten prüfen | künstliche Köpfe, Messreihenfolge, ADEPT |
| VII | E-Feld | σ-Karten in SimNIBS, nTMS-Feld berechnen |
| VIII | Lokalisation | Hotspot und CoG bestimmen, Abstand zu DCS/DES messen |

**I: Schädel**
- IXI025 als dritte Quelle neben SHARM und SimNIBS
- sonst Schädel und Liquor im Verlust schwächer gewichten (0,5)

**II: Tumorköpfe**
- TumorSynth → Zonen (Ödem, aktiv, Nekrose); Eingabe T1c (+T2, FLAIR), ohne Schädel, SRI-24
- Inpainting (FastSurfer-LIT oder VBG), nur falls der Test es verlangt
- `charm` → Haut, Schädel, Liquor, GM, WM
- `add_tissues_to_upsampled` → `charm --mesh`, eigenes σ je Zone
- Test mit/ohne Inpainting an 3 Köpfen (klein · groß · an M1)
  - Inpainting entfällt bei < 5 % Feldänderung an M1 **und** < 2 mm Verschiebung des Maximums
  - 5 % ≈ σ-Unsicherheit (4–5 %), 2 mm ≈ numerische Unschärfe (0,5–1,4 mm)
- offen: TumorSynth unter WSL2?
- Aufwand: `charm` ~1 h/Kopf

**III: TCIA**
- nur ganze Köpfe **mit Schädel**, T1 oder T2
- je Kollektion: Lizenz, Personenzahl, Sequenzen · nur lokal

**IV: σ-Ziele**
- Start: Formel Paper 3 `σ = 0,1 + 0,5·(0,3·(1−T1) + 0,7·T2)`
- Leitplanke, OP-Messung (140 Hz): Nekrose 0,26 > aktiv 0,20 > Ödem 0,12 > WM 0,08 S/m → nur Reihenfolge übernehmen
- zufällige Regeln je Kopf
- **Kandidat:** Kubota 2026 (J. Neural Eng.): Rang-, Statistik- und Glätte-Verlust, ohne voxelweise Ziele → Volltext fehlt

**V: Modell**
- Paper 3 nachbauen (Batch 16, 50 Epochen, Tumor ×3)
- dann eigene Änderungen einzeln, je 3 Startwerte
- Gegner: Tabelle · fester Tumorwert 0,35 · Formel ohne Netz
- Risiko: Pseudo-Labels → nur VI zählt

**VII: E-Feld**
- σ aufs SimNIBS-Netz · Tests: Kugel, Standard-SimNIBS · Monte-Carlo über σ

**VIII: Lokalisation**
- wie Paper 2: MEP-gewichtet, Hotspot ≥ 70 %, Stopp < 50 mm², CoG; zusätzlich Regression nach Weise/Numssen
- Modelle: Kugel · SimNIBS fest · Tumor fest · DL
- DCS nur zum Testen
- Vergleich: nTMS Köln 11,4 mm · Paper 2: nTMS 7,8 · mit Segm. 4,2 · ohne Segm. 3,2 mm (n = 4)
- Gewinn am ehesten, wenn M1 im/am Tumor → getrennt auswerten

## Modell

- CondNet-TART: Encoder (32–512) + 6 Transformer + Decoder Segm. (Vortraining) + Decoder σ
- Parameter wie Paper (23,1 Mio.)
- eigene Änderungen:
  1. Verlust auf log σ (Knochen!)
  2. zufällige σ-Regeln oder Rang-Verlust
  3. Unsicherheit pro Voxel
  4. 5 Nachbarschichten als Eingang

## Prüfen

- künstliche Köpfe (ReMIND-Tumor in SHARM-Kopf, bekannte σ)
- Reihenfolge Nekrose > aktiv > Ödem > WM
- ADEPT (bekannte σ)
- optional EPT oder Gewebeproben

## Daten

- SHARM: 196 Gesunde, 15 Gewebe · keine Lizenzangabe → vor Veröffentlichung fragen
- ReMIND: 102 Tumor mit T1, T2, Maske · CC BY 4.0 · nur 13 mit T1 ohne KM
- ADEPT: 36 Tumor mit bekanntem σ (MHz) · beantragen
- BraTS 2021: Tumorzonen, ohne Schädel
- IXI025: Referenzkopf, nie im Training
- Aufteilung: 150 / 16 / 30 nach Person
- laden: `python src/daten_holen.py sharm|remind|zeigen`

## Technik

- nachts: `charm` auf CPU + Training auf GPU
- Training: 0,26 s/Schritt, 150 Köpfe ~1,5 h
- E-Feld: Gleichungssystem einmal vorbereiten, für alle Spulen wiederverwenden
- SimNIBS-Patch für Leerzeichen in `brain_surface.py` → nach Neuinstallation wiederholen
- MLOps:
  - Manifest + MLflow vor V
  - Snakemake mit II
  - eine YAML-Datei pro Lauf
  - Paketversionen sperren
  - Berichten nach CLAIM und TRIPOD+AI

## Regeln

- Patientendaten nie in Git, Cloud oder KI-Chat
- `daten/`, `modelle/`, `mlruns/` in `.gitignore`
- Testfälle einmal festlegen, erst am Ende nutzen

## Quellen

- Paper 1: Kubota, Kodera, Hirata 2025, PMB 70 105002
- Paper 2: Kubota et al. 2025, PMB 70 225009
- Paper 3: Kubota et al. 2025, [arXiv 2509.14660](https://arxiv.org/abs/2509.14660)
- Kubota, Yamasaki, Hirata 2026, J. Neural Eng. 23 046007 (nur Abstract)
- Weiss Lucas et al. 2020, HBM 41, 3970
- SHARM [arXiv 2309.06677](https://arxiv.org/abs/2309.06677) · ReMIND [doi](https://doi.org/10.1038/s41597-024-03295-z) · ADEPT [doi](https://doi.org/10.1002/mrm.29904)
- OP-Messung [doi 10.1016/j.brs.2021.08.023](https://doi.org/10.1016/j.brs.2021.08.023)
- [TumorSynth](https://surfer.nmr.mgh.harvard.edu/fswiki/TumorSynth) · [add_tissues_to_upsampled](https://simnibs.github.io/simnibs/build/html/documentation/command_line/add_tissues_to_upsampled.html)
- Schwellen: Saturnino et al. bioRxiv 541409; arXiv 2612.15009, 2612.14994
