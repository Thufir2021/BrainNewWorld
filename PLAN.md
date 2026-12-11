# BrainNewWorld: Plan

Stand: 11.12.2026. Nur für Forschung, nicht für Behandlungsentscheidungen.

## Gesamtplan ab 11.12.: erst die Grundlagen, dann das Modell

Neu seit gestern: SimNIBS `charm` erkennt den Tumor nicht und macht daraus ein **Loch** ohne sinnvolle Leitfähigkeit. Außerdem ist der Schädel in SHARM systematisch zu dick (Phase 0). Wenn wir das Modell vorher ausbessern, lernt es beide Fehler mit. Deshalb diese Reihenfolge:

| Schritt | Was | Dauer | Weiter, wenn |
|---|---|---|---|
| **A** | Schädel-Frage klären | 2 Tage | eine Quelle für Schädel und Liquor ist gewählt |
| **B** | Tumor-Kopfmodelle ohne Loch | 1 Woche | 3 ReMIND-Köpfe sind sauber vernetzt |
| **C** | Mehr Tumordaten aus TCIA | 2 Tage, parallel zu B | Liste mit Lizenz und ganzem Kopf steht |
| **D** | σ-Ziele aus Tumorzonen | 3 Tage | Ziele folgen der gemessenen Reihenfolge |
| **E** | Modell ausbessern (Phase 2) | 3 bis 4 Wochen | besser als Tabelle und Formel ohne Netz |
| **F** | Prüfen (siehe „Wie wir prüfen“) | 1 Woche | alle vier Prüfwege ausgewertet |

Danach weiter mit Phase 3 (E-Feld) und Phase 4 (Lokalisation), unverändert.

**A: Schädel-Frage klären.** IXI025 als dritte, unabhängige Quelle neben SHARM und SimNIBS vergleichen. Liegt IXI025 näher an SimNIBS, kommen Schädel und Liquor im Training aus SimNIBS. Bleibt es unklar, werden Schädel und Liquor im Verlust geringer gewichtet (zum Beispiel 0,5) und getrennt ausgewertet.

**B: Tumor-Kopfmodelle ohne Loch.** Kombination aus vier Werkzeugen:

1. **TumorSynth** (FreeSurfer, `mri_tumorsynth`) segmentiert den Tumor. `--wholetumor` liefert den ganzen Tumor und `--innertumor` die Zonen Ödem, aktiver Tumor und Nekrose. Eingabe: T1 mit Kontrastmittel, optional T2 und FLAIR. Die Bilder müssen ohne Schädel sein und auf das Template SRI-24 registriert. Die Masken rechnen wir danach in den Originalraum zurück.
2. **Inpainting** füllt den Tumor mit gesund aussehendem Gewebe auf (FastSurfer-LIT oder Virtual Brain Grafting), damit `charm` ein normales Gehirn sieht.
3. **`charm`** läuft auf dem aufgefüllten Kopf und liefert Haut, Schädel, Liquor, graue und weiße Substanz.
4. **Tumorzonen zurück** ins Labelbild von `charm` einsetzen, jede Zone mit eigener Nummer, dann mit `charm --mesh` neu vernetzen.

**Test mit und ohne Inpainting:** Die veröffentlichten Arbeiten (SimNIBS-Doku, AutoSimTTF) überschreiben den Tumor direkt mit der Maske, ohne Inpainting. Deshalb an 3 ReMIND-Köpfen beide Wege rechnen und vergleichen: Labels rund um den Tumor (Liquor, graue Substanz in 10 mm Abstand) und das E-Feld an der Hirnrinde nahe M1. Inpainting bleibt nur, wenn `charm` ohne Inpainting dort sichtbar falsch segmentiert oder das E-Feld deutlich abweicht. Sonst entfällt der Schritt.

- **Köpfe gezielt wählen:** ein kleiner Tumor fern von M1, ein großer Tumor, ein Tumor direkt an M1.
- **Verglichen wird:**
  1. E-Feld: Verschiebung des Maximums und des Schwerpunkts der Fläche über 70 % (mm), Feldstärke an M1 (%)
  2. Hirnrinde: Topologie-Fehler und Kortexdicke nahe dem Tumor
  3. Netz: Elementqualität, Inseln, Zahl der Elemente, Vernetzung erfolgreich
  4. Kontrolle: Dice von Schädel und Haut auf der Gegenseite (sollte ≈ 1 sein)
  5. Plausibilität: Helligkeit der aufgefüllten Region gegenüber der gespiegelten Gegenseite
  6. FastSurfer-LIT gegen Virtual Brain Grafting mit denselben Größen
  7. Rechenzeit pro Kopf
- **Schwelle (vorab festgelegt):** Inpainting entfällt, wenn ohne Inpainting das Feld an M1 um weniger als 5 % abweicht **und** das Maximum um weniger als 2 mm wandert. Eine feste Schwelle für „relevant“ gibt es in der Literatur nicht. Die Werte sind aus bekannten Unsicherheiten abgeleitet:
  - 5 %: Die Unsicherheit der Leitwerte allein ändert das Maximum des TMS-Felds um etwa 4–5 % (SimNIBS-Gruppe; cuNIBS-Preprint 2026: Variationskoeffizient 4,1 %). Verschiedene Segmentierungs-Pipelines unterscheiden sich am Motorkortex um 2–5 %. Kleinere Unterschiede sind davon nicht zu trennen.
  - 2 mm: Allein numerische Details verschieben das Maximum um 0,5–1,4 mm (Median). Die Kanten im Netz der grauen Substanz sind im Median 1,4 mm lang. nTMS und DCS liegen 2–5 mm auseinander.
  - Quellen: Saturnino et al., bioRxiv 541409; arXiv 2612.15009 und 2612.14994 (Preprints); Springer 978-3-031-15451-5_5.
- **Grenze:** ReMIND hat keine MEP und keine DCS. Verglichen werden nur Felder, keine echten Lokalisationen.

Zuerst klären: Läuft TumorSynth unter WSL2 auf der Grafikkarte? (Laut Anleitung nur x86, Windows wird nicht erwähnt.) Welcher Inpainting-Weg verträgt sich mit `charm`? Gilt der Befehl `--mesh` in SimNIBS 4.6 noch so?

Aufwand: `charm` braucht etwa 1 Stunde pro Kopf. 100 Patienten sind etwa 100 Stunden CPU, also gut 2 Wochen Nächte, parallel zu den anderen Schritten.

**C: Mehr Tumordaten aus TCIA.** Über die TCIA-API (Skill `tcia-query-skill`) Hirn-MRT-Kollektionen suchen. Sie brauchen ganze Köpfe **mit Schädel** und T1 oder T2. BraTS und andere Sätze ohne Schädel taugen für Schädel und Liquor nicht. Pro Kollektion notieren: Lizenz (kommerziell erlaubt?), Zahl der Personen, Sequenzen. Erst danach laden, nur lokal, nie in Git.

**D: σ-Ziele aus Tumorzonen.** ReMIND hat nur eine Maske für den ganzen Tumor. Die Zonen aus TumorSynth erlauben jetzt die gemessene Reihenfolge Nekrose > aktiver Tumor > Ödem > weiße Substanz (Tabelle unten). Darauf kommen die zufälligen Regeln.

**Kandidat für D: Training ohne voxelweise Ziele (Kubota, Yamasaki, Hirata 2026, J. Neural Eng. 23, 046007).** Nur der Abstract ist gelesen, der Volltext fehlt noch. Drei Verlustterme statt fester σ-Ziele:

1. **Statistik:** Mittelwert und Streuung je Gewebe passen zu Referenzwerten.
2. **Rang:** Die Reihenfolge von MRT-Helligkeit und σ bleibt erhalten (Begründung: Helligkeit ↔ Wassergehalt ↔ Ionenleitfähigkeit).
3. **Glätte:** keine unrealistischen Sprünge.

Ergebnis an 35 IXI-Köpfen plus 11 externen: Die Streuung innerhalb eines Gewebes passt besser, die Spearman-Korrelation zwischen σ und Helligkeit ist um bis zu ~0,8 höher als bei früheren Methoden. Das E-Feld hat sein Maximum etwa 0,5 mm in der grauen Substanz. Tumoren sind im Abstract nicht erwähnt.

Für uns: Der Rang-Verlust passt genau zu den Tumorzonen (gemessene Reihenfolge Nekrose > aktiver Tumor > Ödem > weiße Substanz), ohne absolute Zahlen festzulegen. Er könnte die zufälligen Regeln aus D ersetzen oder ergänzen. Offen bis zum Volltext: Netzaufbau, Formel und Gewichte der Terme, welche Helligkeit (T1 oder T2) je Gewebe den Rang bestimmt. Code und Modelle gibt es laut Paper „auf begründete Anfrage“ beim Autor.

**E: Modell ausbessern.** Erst Paper 3 nachbauen, dann unsere Änderungen 1 bis 4 einzeln, plus die Gewichtung aus A. Jeweils 3 Startwerte. „Gewebe erkennen + Tabelle“ und die Formel ohne Netz laufen immer als Gegner mit.

**Risiken:** Die Labels bleiben automatisch erzeugt (`charm`, TumorSynth), also Pseudo-Labels. Das Netz kann deren Fehler lernen. Deshalb zählt am Ende die Prüfung F, nicht der Trainingsfehler. Nur 13 der 102 ReMIND-Patienten haben T1 ohne Kontrastmittel. Das Modell muss deshalb mit Kontrastmittel-T1 umgehen können, oder wir nutzen nur T2.

## Ziel

**Aus T1- und T2-MRT die Leitfähigkeit σ für jeden Voxel des Kopfes vorhersagen**, ohne den Umweg „erst Gewebe einteilen, dann pro Gewebe ein fester Wert“. Am wichtigsten ist das im Tumor, weil Nekrose, aktiver Rand und Ödem unterschiedlich gut leiten.

1. CondNet-TART nachbauen (Paper 1). Die Segmentierung dient dort nur als Vortraining.
2. Auf Tumoren erweitern (Paper 3) und die ungleichförmige Leitfähigkeit besser treffen.
3. Mit den Karten das E-Feld der nTMS berechnen und die Handmotorik lokalisieren (Paper 2).

## Das Kernproblem

Es gibt keine öffentlichen, gemessenen σ-Karten des Kopfes bei 10 kHz. Beide Vorlagen trainieren deshalb auf Ersatzzielen:

- **Paper 1:** ein fester Wert pro Gewebe. Die Vorhersage ist dann auch fast gleichförmig: In weißer Substanz streut sie nur um 0,000 bis 0,001 S/m (Tabelle C).
- **Paper 3:** im Tumor eine feste Formel aus T1- und T2-Helligkeit. Das Netz lernt vor allem diese Formel. Die Autoren haben sie nicht an Messungen geprüft und nennen das selbst als Grenze.

Mehr Bilder allein lösen das nicht. Wir brauchen bessere **σ-Ziele** und einen Test, der nicht dieselbe Annahme benutzt.

## Was die PDFs beitragen

Alle fünf wurden mit PyMuPDF vollständig gelesen, dazu Paper 3 von arXiv.

| Quelle | Nutzen für uns |
|---|---|
| Kubota, CondNet-TART (Paper 1) | Bauplan, Training, Vergleichswerte |
| Kubota, Lokalisation (Paper 2) | Auswertung von nTMS gegen direkte Hirnstimulation, 4 Patienten |
| Weiss Lucas, HBM 2020 | 36 Tumorpatienten aus Köln und Jülich, 25 mit verlässlicher DCS. Abstand nTMS zu DCS 11,4 ± 8,3 mm. **Daten auf begründete Anfrage** |
| Lazutkin 2010 | Kugelmodell mit 4 Schichten. Nur als einfacher Test der Feldrechnung |
| Salkim 2024 | Kugelmodell mit 5 Schichten, nur Magnetfeld, kein Liquor. Hintergrund |
| Kubota, Tumorleitfähigkeit (Paper 3, arXiv) | Formel, Verlust und Training für Tumoren, 12 Patienten |

## Datensätze mit Labels

| Datensatz | Inhalt | Label | Zugang |
|---|---|---|---|
| [SHARM](https://doi.org/10.6084/m9.figshare.31150387) | 196 Gesunde aus IXI, T1 und T2, 1 mm | 15 Gewebe im ganzen Kopf | **läuft**, 8 GB |
| [ReMIND](https://www.cancerimagingarchive.net/collection/remind/) | 114 Tumorpatienten, 102 davon mit T1, T2 und Maske vor der OP | Tumor | **läuft**, CC BY 4.0 |
| [ADEPT](https://doi.org/10.34894/V0HBJ8) | 120 simulierte Gehirne, 36 mit Tumor | **bekannte Leitfähigkeit** | Freigabe beantragen, 7,6 GB |
| BraTS 2021 | 1251 Gliome mit T1, T1 mit Kontrastmittel, T2, FLAIR | Nekrose, aktiver Tumor, Ödem | Anmeldung; Schädel entfernt |
| [IXI025](https://github.com/ITISFoundation/IXI025) | 1 Kopf mit T1, T2 und DTI | ganzer Kopf | frei, CC BY-SA 3.0 |
| [MultiAxial](https://github.com/lkshrsch/multiaxial_brain_segmenter) | 98 MRTs, auch mit Schlaganfall | 6 Gewebe, von Hand korrigiert | Kaggle, nicht kommerziell; nur T1 |
| [TMS Leipzig](https://osf.io/jygu2) | Gesunde mit E-Feldern und Muskelantworten (MEP) | Muskelantwort | frei abrufbar, ohne Lizenzangabe |
| Klinische Kohorte | Tumor, nTMS, DCS | DCS-Position | nicht öffentlich |

**SHARM ist der wichtigste Fund.** Es stammt aus dem Umfeld derselben Forschungsgruppe und enthält Bilder und Labels zusammen. Für das Training müssen wir also weder IXI laden noch selbst segmentieren.

**Grenzen:**

- Die SHARM-Labels hat ein Netz erzeugt, nicht ein Mensch. Wir prüfen sie an SimNIBS und IXI025.
- SHARM nennt auf Figshare keine Lizenz. Vor einer Veröffentlichung des Modells fragen wir die Autoren.
- T2 deckt bei SHARM den Hals nicht ab. Dort wird nicht trainiert (Feld `gueltig`).
- Bei ReMIND ist das Gesicht entfernt. Nur 13 der 102 Patienten haben ein T1 ohne Kontrastmittel, einige davon als MP2RAGE mit anderem Kontrast und Rauschen außerhalb des Kopfes.
- ADEPT gilt für die Frequenz eines MRT (MHz), nicht für 10 kHz. Es taugt zum Prüfen der Methode, nicht als direktes Ziel.

## Datenzugang

Das Skript `daten_holen.py` holt einzelne Köpfe direkt aus den Datenbanken, ohne das ganze Archiv zu laden:

```
python daten_holen.py sharm 196
python daten_holen.py remind 102
python daten_holen.py zeigen
```

Alles landet im gleichen Format: 256 × 256 × 256 Voxel, 1 mm, gleiche Ausrichtung, mit T1, T2, Labels und gültigem Bereich. Ein abgebrochener Download macht beim nächsten Start dort weiter. Getestet mit je 3 Köpfen, Bilder und Tumormasken liegen richtig übereinander.

## Ziele für die Leitfähigkeit im Tumor

Wir bauen die σ-Ziele aus drei Bausteinen, statt einer einzigen Formel zu vertrauen.

**1. Formel aus Paper 3 als Ausgangspunkt**

`σ = 0,1 + 0,5 · (0,3 · (1 − T1) + 0,7 · T2)` in S/m bei 10 kHz. T1 und T2 sind auf das 5. bis 95. Perzentil normiert.

**2. Gemessene Werte als Leitplanke**

Eine Studie maß während der Operation bei [92 Patienten](https://doi.org/10.1016/j.brs.2021.08.023) den Widerstand. Umgerechnet (1 geteilt durch den Mittelwert):

| Bereich | Widerstand in Ω·m | σ in S/m |
|---|---|---|
| Weiße Substanz außerhalb des Ödems | 13,3 ± 1,7 | 0,08 |
| Weiße Substanz im Ödem | 8,5 ± 1,6 | 0,12 |
| Tumor ohne Kontrastmittelaufnahme (Grad 2) | 6,4 ± 1,3 | 0,16 |
| Tumor mit Kontrastmittelaufnahme (Grad 4) | 5,0 ± 1,0 | 0,20 |
| Nekrose (Grad 4) | 3,9 ± 1,1 | 0,26 |

Gemessen wurde bei 140 Hz, nicht bei 10 kHz. Wir übernehmen deshalb die **Reihenfolge und die Verhältnisse**, nicht die absoluten Werte.

**3. Zufällige Regeln statt einer festen**

Für jeden Trainingskopf werden Gewichtung, Wertebereich und räumliche Schwankung neu gezogen, innerhalb der Literaturgrenzen. So lernt das Netz nicht eine Formel auswendig, sondern auch, wie unsicher der Wert ist.

## Bauplan des Modells

Nach Abbildung 1 aus Paper 1:

| Teil | Aufbau |
|---|---|
| Eingang | Schicht 256 × 256, T1 und T2 als 2 Kanäle |
| Encoder | 5 Stufen mit je 2 Faltungen: 32, 64, 128, 256, 512 Kanäle, dazwischen Max-Pooling |
| Mitte | 6 Transformer-Blöcke auf 16 × 16 × 512 |
| Decoder Segmentierung | 4 Stufen aufwärts mit Skip-Verbindungen, 10 Ausgänge. Nur Vortraining |
| **Decoder Leitfähigkeit** | 4 Stufen mit Residual-Verbindung und Attention Gate, 256, 128, 64, 32 Kanäle, dann 1 Wert pro Voxel |

**Kontrolle des Nachbaus:** Paper 1 nennt 23,1 Mio. Parameter für U-Net + Transformer und 1,4 Mio. für den Leitfähigkeitsteil. Unser Nachbau hat 23,1 und 1,2 Mio., das einfache U-Net 31,0 Mio. wie im Paper. Die 31,0 Mio. stimmen nur, wenn die Faltungen beim Vergrößern 2 × 2 statt 3 × 3 groß sind. Das steht nicht im Text. Die Breite der Transformer-Blöcke haben wir passend zur Gesamtzahl gewählt.

**Unsere Änderungen**, einzeln getestet:

1. **Fehler auf log σ.** σ reicht von 0,02 (Knochen) bis 2,0 S/m (Liquor). Der absolute Fehler übersieht Knochen: Paper 1 liegt dort um 0,073 S/m daneben, mehr als das Dreifache des Werts. Der Log-Zusatz in Paper 3 ist kein relativer Fehler und löst das nicht.
2. **Zufällige σ-Regeln** wie oben beschrieben.
3. **Zweiter Ausgang für die Unsicherheit** pro Voxel.
4. **Nachbarschichten als Eingang** (5 statt 1), damit die Karte zwischen den Schichten nicht springt.

## Phasen

### Phase 0: Daten und Zugänge (1 Woche)

- SHARM und ReMIND ganz laden.
- ADEPT beantragen. Für klinische Daten klären: Gibt es T2? Sind Spulenpositionen und DCS-Koordinaten exportierbar?
- SHARM-Labels bei 3 Köpfen mit SimNIBS vergleichen.
- Aufteilung **nach Person** festlegen: 150 Training, 16 Validierung, 30 Test. IXI025 darf in keinem Training liegen.

**Weiter, wenn:** die Labels von SHARM und SimNIBS bei Hirn, Liquor und Schädel gut übereinstimmen.

**Ergebnis 10.12., 3 von 3 Köpfen: nur teilweise erfüllt.** Hirn stimmt gut, Liquor mäßig, Schädel schlecht.

| Gewebe | Dice IXI012 | Dice IXI017 | Dice IXI015 | Mittel |
|---|---|---|---|---|
| Hirn gesamt | 0,95 | 0,95 | 0,95 | 0,95 |
| Weiße Substanz | 0,88 | 0,87 | 0,87 | 0,87 |
| Graue Substanz | 0,82 | 0,85 | 0,82 | 0,83 |
| Liquor | 0,69 | 0,77 | 0,69 | 0,72 |
| Schädel | 0,60 | 0,64 | 0,65 | 0,63 |
| Schädel, nur oberer Kopf | 0,68 | 0,80 | 0,74 | 0,74 |

Schädelvolumen SHARM gegenüber SimNIBS: 751/481, 675/470, 655/468 ml. SHARM macht den Schädel bei allen drei Köpfen um 40 bis 60 % dicker, die Abweichung ist also systematisch und kein Ausreißer. Graue Substanz ist in SHARM ebenfalls größer, weiße kleiner.

Vorsicht bei IXI015: Die Bilder passen dort schlechter übereinander (Korrelation im Hirn 0,81, bei den anderen 0,94), die Werte sind etwas unsicherer.

Welche Quelle recht hat, ist weiter offen, weil beide automatisch erzeugt sind. Für nTMS ist das wichtig: Liquor und Schädel liegen direkt über der Hirnrinde. Ein Modell, das SHARM perfekt nachahmt, übernimmt auch dessen Schädelfehler. Nächster Schritt: IXI025 als dritte, unabhängige Quelle, oder Schädel und Liquor im Training geringer gewichten. Kopfmodelle: m2m_IXI012, m2m_IXI015, m2m_IXI017 (lokal).

### Phase 1: Nachbau bei Gesunden (Ergebnis da)

**Ergebnis 10.12.:** Das Kriterium ist erfüllt (Dice 0,897, TART besser als U-Net). **Aber:** Gewebe erkennen und den Tabellenwert einsetzen ist mindestens genauso gut wie TART.

| Methode | Fehler gesamt | Liquor | ohne Liquor |
|---|---|---|---|
| **Gewebe erkennen + Tabelle** | **0,052** | 0,183 | 0,034 |
| TART, Vortraining fest | 0,054 | 0,193 | 0,035 |
| TART, Vortraining mittrainiert | 0,055 | 0,183 | 0,036 |
| Gleiches Netz ohne Vortraining | 0,063 | 0,283 | 0,032 |
| Einfaches U-Net | 0,065 | 0,251 | 0,038 |

Mittlerer absoluter Fehler in S/m, 40 Trainingsköpfe, 16 Validierungsköpfe. Die 30 Testköpfe sind unberührt.

- Vortraining hilft: TART mit festem Vortraining ist bei 16 von 16 Köpfen besser als beide Netze ohne Vortraining. Der Vorteil steckt vor allem im Liquor.
- Warum die Tabelle mithält: Jedes Gewebe hat hier genau einen Zielwert. Mehr als diesen Wert kann ein Netz nicht lernen. Einen echten Vorteil kann es nur zeigen, wenn die Zielwerte **innerhalb** eines Gewebes schwanken, also im Tumor (Phase 2).
- Ein Lauf je Modell. Die Reihenfolge der beiden TART-Varianten ist offen.
- Nachrechnen: `python vergleichen.py`

Abweichung vom Paper: Batch 24 statt 32 bei der Leitfähigkeit, weil der Grafikspeicher sonst knapp wird.

- Erst wie im Paper: 40 Training, 3 Validierung, 10 Test. Danach mit allen 150.
- Segmentierung: 0,5 Tversky + 0,5 BCE, Adam 1e-3, Batch 32, 30 Epochen.
- Leitfähigkeit: σ-Werte aus Tabelle 1, skaliert mit `0,9 / max(σ)`. Alte Schichten Lernrate 1e-4 oder 5e-4, neue 1e-3.
- Beste Epoche nur nach Validierung wählen.

**Vergleichswerte Paper:** Dice 0,826. MAE: CondNet 0,160, U-Net 0,133, TART 0,112 S/m.

**Weiter, wenn:** Dice mindestens 0,78 und TART besser als U-Net. Die Labels sind nicht dieselben, deshalb zählt die Rangfolge.

### Phase 2: Tumor, Voxel für Voxel (3 bis 4 Wochen)

- Paper 3 nachbauen: Batch 16, 50 Epochen, Tumorvoxel dreifach gewichtet. Außerhalb des Tumors ist die Ausgabe des vortrainierten Modells das Ziel.
- Dann unsere Änderungen 1 bis 4, jeweils mit 3 Startwerten.
- Patienten mit und ohne Kontrastmittel getrennt auswerten.

**Weiter, wenn:** unser Modell auf den Testköpfen (nächster Abschnitt) **besser ist als die einfache Formel ohne Netz**. Sonst bringt das Netz im Tumor nichts.

### Phase 3: E-Feld (2 Wochen)

- σ-Karte auf das SimNIBS-Netz übertragen, ein Wert pro Element.
- Test 1: Kugel mit bekannter Lösung. Test 2: Mit festen Gewebewerten muss dasselbe herauskommen wie im normalen SimNIBS-Ablauf.
- Messen, wie stark ein σ-Fehler das E-Feld an der Hirnrinde ändert.

### Phase 4: Lokalisation bei Patienten (3 bis 4 Wochen, nur mit Klinikdaten)

- Wie Paper 2: E-Felder nach MEP sortieren und multiplizieren, Hotspot ab 70 % des Maximums, Stopp unter 50 mm², Schwerpunkt bilden, Abstand zur DCS messen.
- Vergleichen: Kugelmodell des Geräts, SimNIBS mit festen Werten, Tumor mit einem festen Wert, unser Modell.

| Vergleichswert | Abstand in mm | Patienten |
|---|---|---|
| nTMS allein, Köln (HBM 2020) | 11,4 ± 8,3 | 36 operiert, 25 mit DCS |
| nTMS allein, Paper 2 | 7,78 ± 1,99 | 4 |
| Mit Segmentierung, Paper 2 | 4,20 ± 0,15 | 4 |
| Ohne Segmentierung, Paper 2 | 3,23 ± 0,45 | 4 |

Die Streuungen sind nicht direkt vergleichbar: Köln gibt die Standardabweichung an, Paper 2 den Standardfehler.

**Erwartung dämpfen:** In Paper 3 änderte sich das E-Feld außerhalb des Tumors kaum. Auch eine ältere Arbeit fand für Tumorwerte von 0,2 bis 1,25 S/m kaum Einfluss auf die Lokalisation. Der Gewinn ist am ehesten dort zu erwarten, wo die Motorik **im oder direkt am** Tumor liegt.

## Wie wir prüfen, ob die Karten stimmen

Ein kleiner MAE genügt nicht, weil die Ziele selbst Annahmen sind. Wir prüfen auf vier Wegen:

1. **Künstliche Köpfe:** echte Tumorformen aus ReMIND in gesunde SHARM-Köpfe einsetzen, mit bekannter σ-Karte. Die Regel dafür ist eine andere als im Training. Gemessen wird der Fehler **innerhalb** des Tumors und ob hohe und niedrige Stellen richtig liegen.
2. **Reihenfolge der Messwerte:** Nekrose > aktiver Tumor > Ödem > weiße Substanz.
3. **ADEPT:** bekannte Leitfähigkeit, andere Forschungsgruppe.
4. **Echte Messung, falls möglich:** Prüfen, ob EPT-Sequenzen im MRT oder Messungen an Gewebeproben machbar sind. Das wäre der stärkste Beleg.

Immer dabei als Gegner: ein fester Tumorwert (0,35 S/m) und die Formel aus Paper 3 ohne Netz.

## Parallel rechnen

CPU und Grafikkarte können gleichzeitig an verschiedenen Schritten arbeiten.

| Schritt | Werkzeug | Läuft auf | So parallel |
|---|---|---|---|
| Daten laden | `daten_holen.py` | Netz, 1 Kern | neben allem anderen; SHARM etwa 5 s, ReMIND etwa 1 min je Kopf |
| Kopfmodelle | SimNIBS `charm` | CPU | 1 Kopf mit 8 Threads oder 2 Köpfe mit je 4; gemessen etwa 1 Stunde je Kopf (Gewebe 21 min, Oberfläche 12 min, Gitter 25 min), neben laufendem Training |
| Zweite Meinung zu Hirn und Kleinhirn | FastSurfer in Docker | Grafikkarte | nacheinander, laut Anleitung etwa 5 min je Kopf |
| Training | PyTorch | Grafikkarte | 1 Lauf zur Zeit, 2 Kerne laden Daten vor |
| E-Feld | SimNIBS `tms_many_simulations` | CPU | viele Spulenpositionen gleichzeitig über `n_workers` |

**SimNIBS oder FreeSurfer?** SimNIBS. Es ist installiert, segmentiert den ganzen Kopf und rechnet das E-Feld. FreeSurfer braucht Linux, rechnet lange und kennt kaum Gewebe außerhalb des Gehirns. Wo wir es bräuchten, ersetzt es FastSurfer: Es nutzt die Grafikkarte und braucht für die reine Segmentierung keine FreeSurfer-Lizenz.

**Achtung Ordnernamen:** SimNIBS `charm` bricht bei Umlauten im Pfad ab und beim Schritt Hirnoberfläche auch bei Leerzeichen im Pfad. Gegen Umlaute hilft ein eigener Datenordner. Das Leerzeichen ist ein Fehler in SimNIBS 4.6: In `segmentation/brain_surface.py` haben wir zwei Zeilen korrigiert, das Original liegt als `.original` daneben. Nach einer Neuinstallation muss das wiederholt werden.

**Gemessen:** Ein Trainingsschritt mit Batch 32 dauert 0,26 s und braucht 5,8 GB. Der Umfang aus Paper 1 (5889 Bilder, 30 Epochen) sind etwa 25 Minuten reine Rechenzeit, 150 Köpfe etwa 1,5 Stunden. Das Laden der Daten kommt dazu. Ein zweiter PC oder Cloud ist dafür nicht nötig.

**Größter Hebel beim E-Feld:** Bei einem Patienten bleibt σ gleich, nur die Spule wandert. Das Gleichungssystem wird deshalb einmal vorbereitet und für alle 30 bis 200 Positionen wiederverwendet.

**Ablauf einer Nacht:**

1. CPU: `charm` für die nächsten Köpfe, mit 6 Threads.
2. Grafikkarte: gleichzeitig ein Training, mit 2 Kernen zum Laden.
3. Morgens: E-Felder auf der CPU, Auswertung.

Jeder Schritt schreibt ein fertiges Ergebnis pro Kopf und überspringt, was schon da ist. Ein Absturz kostet so höchstens einen Kopf.

**Wenn das nicht reicht**, etwa bei 3D-Modellen: ein Rechencluster. Patientendaten nur mit Freigabe.

## MLOps: reproduzierbar arbeiten

Ziel ist MLOps-Stufe 1: Vorverarbeitung und Training laufen automatisch und lassen sich jederzeit wiederholen. Ein Betrieb mit Überwachung im Einsatz ist nicht nötig, weil das Modell nicht produktiv läuft.

| Baustein | Werkzeug | Regel |
|---|---|---|
| Daten-Versionen | DVC oder Liste `daten/manifest.csv` mit Prüfsumme je Kopf | Aufteilung Training/Validierung/Test steht in einer Datei und wird nie überschrieben. IXI025 und klinische Daten nie im Training |
| Experimente | MLflow lokal (`mlruns/`, nicht in Git) | Jeder Lauf speichert Konfiguration, Startwert, Git-Stand, Kennzahlen und Gewichte |
| Konfiguration | eine YAML-Datei pro Lauf | Keine Werte versteckt im Code; ein Lauf = eine Datei |
| Vorverarbeitung | Snakemake | Pro Kopf: TumorSynth → Inpainting → `charm` → `add_tissues_to_upsampled` → `charm --mesh` → Netz-Eingabe. Fertige Köpfe werden übersprungen |
| Umgebung | gesperrte Paketversionen (`requirements.lock`); WSL2/Docker für TumorSynth und FastSurfer | Versionen von SimNIBS, PyTorch und CUDA im Lauf mitschreiben, dazu den Patch in `brain_surface.py` |
| Tests | `test_daten.py`, `test_modell.py` plus Datenprüfung | Vor jedem Training prüfen: Größe 256³, Ausrichtung, erlaubte Labels, T1/T2 übereinander |
| Modellstände | MLflow-Registry | Nur ein als „bester Stand“ markiertes Modell wird auf den Testköpfen ausgewertet, einmal pro Phase |
| Berichten | CLAIM, TRIPOD+AI (Fassungen vor dem Zitieren prüfen) | Daten, Aufteilung, Labels, Fehlerfälle und Grenzen offenlegen |

Einführung schrittweise, nicht alles vorab: zuerst Manifest und MLflow (vor Schritt E), dann Snakemake (mit Schritt B), Rest nach Bedarf.

## Regeln

- Patientendaten der Klinik bleiben auf freigegebenen Rechnern. Sie kommen nie in Git, in die Cloud oder in einen KI-Chat, auch nicht ohne Namen: Ein MRT mit Gesicht ist erkennbar.
- `daten/` und `modelle/` sind per `.gitignore` gesperrt.
- Die Testfälle werden einmal festgelegt und erst am Ende jeder Phase benutzt.
- Jeder Lauf wird mit Einstellungen, Startwert und Ergebnis gespeichert.

## Quellen

- Paper 1: Kubota, Kodera, Hirata 2025, Phys. Med. Biol. 70 105002
- Paper 2: Kubota et al. 2025, Phys. Med. Biol. 70 225009
- Paper 3: Kubota, Nagata, Tamura, Hirata 2025, [arXiv 2509.14660](https://arxiv.org/abs/2509.14660)
- Weiss Lucas et al. 2020, Human Brain Mapping 41, 3970
- Lazutkin 2010 und Salkim 2024
- SHARM: Rashed et al. 2025, [arXiv 2309.06677](https://arxiv.org/abs/2309.06677)
- ReMIND: Juvekar et al. 2024, [doi 10.1038/s41597-024-03295-z](https://doi.org/10.1038/s41597-024-03295-z)
- ADEPT: Meerbothe et al. 2024, [doi 10.1002/mrm.29904](https://doi.org/10.1002/mrm.29904) (nur Zusammenfassung und Dateiliste gelesen)
- Widerstand im Tumor: [doi 10.1016/j.brs.2021.08.023](https://doi.org/10.1016/j.brs.2021.08.023) (nur Zusammenfassung gelesen)
- FastSurfer: [GitHub](https://github.com/Deep-MI/FastSurfer)
- TumorSynth: Wu et al. 2026, Radiology: Imaging Cancer (angenommen), [FreeSurfer-Wiki](https://surfer.nmr.mgh.harvard.edu/fswiki/TumorSynth)
- TCIA-Suche: [tcia-query-skill](https://github.com/kirbyju/tcia-query-skill)
- Virtual Brain Grafting: Radwan et al. 2021 (nicht selbst gelesen)
