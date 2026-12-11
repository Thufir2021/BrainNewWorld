# Recherche: Heterogene Tumorleitfähigkeit für die nTMS-Lokalisation

Erstellt mit KI-Unterstützung (Claude, Skill „deep-research“, verkürzter Ablauf). Quellen wurden über Web-Suche und Abstracts geprüft. Volltexte gelesen: nur Paper 1–3 (siehe README) und AutoSimTTF in Teilen. Alle anderen Angaben stammen aus Abstracts und Suchauszügen und sind vor dem Zitieren im Volltext zu prüfen.

## Fragestellung

**Hauptfrage:** Verbessert ein patientenspezifisches Kopfmodell mit heterogener, voxelweiser Tumorleitfähigkeit (Nekrose, aktiver Tumor, Ödem) die nTMS-Lokalisation von Hotspot und CoG gegenüber (a) Kugelmodell, (b) SimNIBS mit festen Gewebewerten und (c) Tumor mit einem festen Wert? Endpunkt ist der Abstand zu DCS/DES-positiven Punkten.

**Teilfragen**

1. Kopfmodell: Wie genau lassen sich Kopfgewebe und Tumorzonen automatisch segmentieren und zusammenführen?
2. Leitfähigkeit: Wie gut schätzt ein CondNet-TART-Netz σ im Tumor? Gegner: „Gewebe erkennen + Tabelle“ und die Formel aus Paper 3 ohne Netz.
3. Wirkung: Wie stark ändert heterogene Tumorleitfähigkeit das E-Feld an der Hirnrinde?
4. Klinischer Nutzen: Abstand von Hotspot und CoG zur DCS/DES je Modell, innerhalb derselben Patienten.

**Abgrenzung:** Verglichen werden drei Modelle: Kugel, SimNIBS mit festen Werten und DL-Leitfähigkeit. EPT ist ein optionaler Prüfweg. Therapie (TTFields, rTMS) und Sprachkartierung gehören nicht dazu.

## Ergebnisse der Literatur

### 1. Wie genau ist nTMS heute gegenüber DCS?

- In kleinen Serien liegt der Abstand zwischen nTMS und DCS meist im Bereich weniger Millimeter. Bei niedriggradigen Gliomen sind es im Mittel 4,16 mm (2,56–5,27). Eine multimodale Studie fand einen Median von 2,13 mm, eine weitere 4,85 ± 1,89 mm zwischen den geometrischen Zentren [1–3].
- In der Kölner Kohorte sind es 11,4 ± 8,3 mm (36 operiert, 25 mit verlässlicher DCS) [4].
- Die Zahlen sind **nicht direkt vergleichbar**, weil die Studien verschiedene Maße nutzen: nächster Punkt, Zentrum, Median oder Mittelwert. Einfluss haben auch Reizstärke, Zahl der Reize und Rasterdichte [2].

**Folgerung:** Der Spielraum für Verbesserung hängt am gewählten Maß. Das Maß muss vorab festgelegt sein, sonst sind die Ergebnisse beliebig.

### 2. Lokalisation mit E-Feld statt Spulenprojektion

- Ältere Verfahren projizieren den Spulenmittelpunkt auf die Hirnrinde oder nehmen das Feldmaximum („center of gravity“-Ansätze) [5].
- Aonuma et al. (2018) verbinden berechnete Stromverteilungen mehrerer Reize. In der Tumorhemisphäre wurde mit dem DES-Hotspot aus der Wachoperation geprüft. Ergebnis: genauer als nTMS [6].
- Weise et al. (2020) und Numssen et al. (2021) setzen E-Felder vieler Spulenpositionen per nichtlinearer Regression mit den MEP-Amplituden in Beziehung. Ergebnis sind scharf begrenzte Ursprungsorte an den Windungskronen. Ein Nature-Protocols-Ablauf liegt vor [5, 7, 8].
- Kubota et al. (2025, Paper 2): Mit einem Kopfmodell ohne Segmentierung lag der Abstand zur DCS bei 3,23 ± 0,45 mm, mit Segmentierung bei 4,20 ± 0,15 mm und mit nTMS allein bei 7,78 ± 1,99 mm. Das waren **4 Patienten**, die Streuung ist als Standardfehler angegeben [9].

**Folgerung:** Die Lokalisation über das E-Feld ist etabliert, und ihr Ergebnis hängt direkt am Kopfmodell. Für Tumorpatienten gibt es bisher nur sehr kleine Validierungen gegen DCS/DES.

### 3. Kopfmodelle mit Tumor

- SimNIBS `charm` segmentiert keine Tumoren. Eine eigene Tumormaske wird mit `add_tissues_to_upsampled` eingesetzt und dann mit `charm <subID> --mesh` neu vernetzt. Jede neue Zone bekommt einen eigenen Leitwert [10, 11].
- AutoSimTTF segmentiert das gesunde Gewebe mit SPM12 (T1, T2) und den Tumor mit einem 3D-U-Net, das auf BraTS 2021 trainiert ist (NCR, ED, ET). Gerechnet wird mit GetDP, das Netz liegt im Gmsh-Format. Gegenüber der herkömmlichen Rechnung liegen die Abweichungen unter 20 % [12].
- TumorSynth segmentiert gesunde Hirnstrukturen und den Tumor in einem Schritt, die Tumorzonen in einem zweiten. Haut, Schädel und Liquor liefert es nicht [13].
- Ältere TTFields-Arbeiten bauen die Modelle halbautomatisch, mit von Hand korrigierten Tumoren [14].

**Folgerung:** Üblich ist die Kombination „gesunder Kopf + BraTS-Tumorzonen + Zusammenführen“. Inpainting ist dafür nicht Standard, es ist eine mögliche Ergänzung.

### 4. Leitfähigkeit im Tumor

| Quelle | Methode, Frequenz | Nekrose | aktiver Tumor | Ödem | weiße Substanz |
|---|---|---|---|---|---|
| OP-Messung, 92 Patienten [15] | Impedanz, 140 Hz | ~0,26 | ~0,20 | ~0,12 | ~0,08 S/m |
| AutoSimTTF [12] | Literatur, TTFields | 1,0 (0,5–4,0) | 0,24 (0,2–1,6) | 0,24 | 0,12 S/m |
| Glioblastom-Studie [11] | Annahme, TTFields | 0,8 | 0,4 | 0,2 | – |

- Die Reihenfolge ist in allen Quellen gleich: Nekrose > aktiver Tumor > Ödem > weiße Substanz. Die absoluten Werte unterscheiden sich um den Faktor 3–4, auch wegen der unterschiedlichen Frequenz.
- EPT (Leitfähigkeit aus der Phase des MRT) zeigt höhere Werte im Gliom und erste Hinweise auf den Tumorgrad. Die Studien sind klein, und Ödem sowie Nekrose werden noch ungenau rekonstruiert [16, 17].

**Folgerung:** Gemessene Leitfähigkeitskarten bei ~kHz gibt es nicht. Ziele für das Training lassen sich nur über die Reihenfolge und plausible Spannen definieren.

### 5. Deep Learning für die Leitfähigkeit

- Rashed, Gomez-Tames und Hirata (2020) schätzen als Erste mit einem CNN aus T1/T2 eine nicht-gleichförmige Leitfähigkeit, ohne Segmentierung [18].
- CondNet-TART (Kubota et al. 2025, Paper 1) ergänzt einen Transformer und ein Vortraining mit Segmentierung [19].
- Paper 3 (Kubota et al. 2025, arXiv) erweitert das auf Tumoren: Ziel ist eine Formel aus T1/T2, Tumorvoxel werden stärker gewichtet. Die Formel ist nicht an Messungen geprüft [20].
- Ein U-Net kann das TMS-E-Feld direkt aus T1 schätzen, etwa 97 000-mal schneller als FEM. Das ist für viele Spulenpositionen interessant [21].

### 6. Wie stark ändert der Tumor das E-Feld?

- Paper 3: Außerhalb des Tumors ist das Feld zwischen den Methoden weitgehend gleich, Unterschiede gibt es im Tumor [20].
- Läsionen nach Schlaganfall ändern das Feld lokal, aber nicht seinen Mittelwert. Der Abstand von Spule zu Hirnrinde wirkt stärker [22].
- In TTFields-Simulationen bildet gut leitendes Tumorgewebe einen bevorzugten Strompfad und verstärkt das Feld an den Tumorrändern [23].

- **Schädel und Liquor bei TMS:** Unsichere Leitfähigkeiten ändern bei TMS vor allem die Stärke des Feldes, kaum Richtung und Verteilung. Bei TMS wirken vor allem graue und weiße Substanz; Schädel und Haut zählen erst bei tDCS [32]. Die **Form** zählt dagegen: Die Gyri ändern die Feldstärke in der grauen Substanz um bis zu 51 %, die Stromrichtung bestimmt vor allem die Grenze zwischen Liquor und Schädel [33]. Für Schritt I heißt das: Der Leitwert des Schädels ist für TMS zweitrangig, die Lage der inneren Schädelgrenze nicht. Deshalb wird sie in Schritt VII als Variante simuliert (IT'IS- gegen SimNIBS-Schädel).

**Folgerung:** Ein messbarer Gewinn ist vor allem dort zu erwarten, wo die motorische Hirnrinde **im oder direkt am** Tumor liegt. Die Auswertung muss danach getrennt erfolgen.

### 7. Daten und Modalitäten

| Datensatz | Bilder | Labels | Nutzen | Grenze |
|---|---|---|---|---|
| BraTS 2021 (1251 Gliome) [12] | T1, T1 mit Kontrastmittel, T2, FLAIR | NCR, ED, ET, von Experten | Training der Tumorzonen; TumorSynth und das U-Net von AutoSimTTF bauen darauf auf | Ohne Schädel und auf SRI-24 registriert: nutzlos für Haut, Schädel und Liquor |
| ReMIND, TCIA (114, davon 102 mit T1, T2 und Maske) | T1 (meist mit Kontrastmittel), T2 | Tumor gesamt | Ganzer Kopf mit Tumor, CC BY 4.0 | Gesicht entfernt; nur 13 mit T1 ohne Kontrastmittel; keine Zonen (über TumorSynth ergänzen) |
| Weitere TCIA-Kollektionen | je nach Kollektion | meist Tumor | Mehr Tumorköpfe | Noch nicht geprüft: Viele sind ohne Schädel; Lizenz und T2 je Kollektion klären (Schritt III) |
| SHARM (196 Gesunde) | T1, T2 | 15 Gewebe | Vortraining für den gesunden Kopf | Schädel unsicher: Dice zu SimNIBS 0,63; im Dach −7 % bis +22 % gegenüber SimNIBS |
| ADEPT (120 simuliert, 36 mit Tumor) | simulierte MRT | bekannte Leitfähigkeit | Prüfung der Methode | Frequenz des MRT (MHz) |

**Was jede Modalität beiträgt:**

| Modalität | Beitrag | Wer nutzt sie |
|---|---|---|
| T1 | Anatomie, Kontrast zwischen grauer und weißer Substanz | CondNet-TART, Paper 3, charm |
| T2 | Liquor und Ödem hell; Teil der σ-Formel in Paper 3 | CondNet-TART, Paper 3, charm |
| T1 mit Kontrastmittel | Trennt aktiven Tumor von Nekrose | BraTS-Modelle, TumorSynth (empfohlene Haupteingabe) |
| FLAIR | Ödem deutlich sichtbar | BraTS-Modelle, TumorSynth (optional) |
| DWI/ADC | Zelldichte; mit Leitfähigkeit verwandt, in EPT-Studien mitbetrachtet [17] | optional |
| DTI | Richtung der Leitfähigkeit (Anisotropie) über `dwi2cond` | SimNIBS; im Ödem gestört |

**Folgerung für den Aufbau:** Das Netz bekommt wie bei Kubota **T1 und T2** als Eingang. Nur so bleibt es mit SHARM und Paper 1 vergleichbar. T1 mit Kontrastmittel und FLAIR werden nur für die Labels gebraucht (TumorSynth), nicht als Eingang des Netzes. Ob die klinischen Validierungsdaten T2 enthalten, ist die wichtigste offene Datenfrage. Ohne T2 bräuchte das Netz eine Variante mit T1 allein (oder T1 mit Kontrastmittel).

### 8. Neueste Entwicklungen (2025–2026, Stand 11.12.2026)

Nur aus Suchauszügen. Die Volltexte waren hinter Cookie-Sperren oder Logins, vor dem Zitieren prüfen.

- **Kubota et al. (2026), J. Neural Eng. [24]:** Leitfähigkeit des Kopfes aus T1/T2 für die TMS-Simulation, „physiologisch konsistent“. Die Autoren kritisieren, dass bisherige DL-Methoden zu fast gleichförmigen Werten neigen. Ihr Ansatz braucht **keine voxelweise Ground Truth**. Das ist direkt relevant für unser Kernproblem der fehlenden σ-Ziele und hat höchste Priorität beim Lesen.
- **Physics-informed neural operators (2026), Sci. Rep. [25]:** sagen das TMS-E-Feld auf Volumennetzen voraus, nach eigener Angabe erstmals auch an Tumorpatienten getestet. Trainiert auf 75 IXI-Köpfen. Relevant für die schnelle Rechnung vieler Spulenpositionen.
- **Mills-Nithi-Algorithmus (2026), Clin. Neurophysiol. Pract. [26]:** andere Reizschwelle für die nTMS-Kartierung, 11 Gesunde und 14 Tumorpatienten. Ergebnisse im Auszug nicht sichtbar. Relevant, weil die Reizstärke die Karte und damit den CoG beeinflusst.
- **Standardisiertes nTMS-Protokoll (2026), JoVE [27]:** Ablauf der Motorkartierung bei Läsionen. Nützlich für die Beschreibung klinischer Daten.
- **Unsicherheit der E-Feld-Rechnung (Preprints 2026) [28, 29]:** Unsicherheit der Leitwerte ≈ 4,1 % am Feldmaximum. Numerische Details verschieben das Maximum um 0,5–1,4 mm. Das ist die Grundlage der Schwelle im Inpainting-Test (README, Schritt II).
- **SimNIBS:** Aktuell ist 4.6.0. Eine eingebaute Tumor-Segmentierung in charm wurde nicht gefunden, es bleibt bei `add_tissues_to_upsampled`.
- **Kostenträger:** Eine US-Versicherung stuft nTMS vor Tumor-OPs weiter als „investigational“ ein (Stand Mai 2026). Das ist keine Leitlinie, aber ein Hinweis, dass die Evidenz noch als dünn gilt.

## Lücken in der Literatur

1. Keine Studie mit mehr als 4 Patienten prüft, ob eine heterogene Tumorleitfähigkeit die TMS-Lokalisation gegenüber DCS/DES verbessert.
2. Für die Frequenz der TMS gibt es keine gemessenen Leitfähigkeiten von Tumorzonen.
3. Die räumliche Genauigkeit der DCS/DES selbst (Raster, Brain Shift) wird selten angegeben. Sie begrenzt, wie kleine Verbesserungen nachweisbar sind.
4. Die Abstandsmaße zwischen den Studien sind nicht einheitlich.

## Methodenvorschlag nach CondNet-TART

| Stufe | Inhalt | Daten |
|---|---|---|
| 1. Vortraining Segmentierung | Encoder + Transformer + Decoder mit 10 Geweben **plus 3 Tumorzonen** | SHARM; Tumorköpfe aus ReMIND/TCIA mit Labels aus charm + TumorSynth (`add_tissues_to_upsampled`) |
| 2. Decoder Leitfähigkeit | wie CondNet-TART: Residual + Attention Gate, 1 Wert pro Voxel, plus Unsicherheit | Ziele: gesundes Gewebe aus Tabelle; Tumorzonen mit zufälligen Werten in der gemessenen Reihenfolge; Fehler auf log σ |
| 3. E-Feld | σ-Karte auf das SimNIBS-Netz, viele Spulenpositionen mit wiederverwendetem Gleichungssystem | Patientenköpfe |
| 4. Lokalisation | Wie Paper 2 (Hotspot ab 70 %, Stopp unter 50 mm², CoG), dazu die Regression nach Weise/Numssen als zweiter Weg | klinische Kohorte mit MEP und DCS/DES |
| 5. Validierung | Abstand zur DCS/DES für Kugel, SimNIBS fest, Tumor fest und DL; getrennt nach Abstand des Tumors zu M1; Monte-Carlo über die σ-Spannen | DCS/DES nur zum Testen, nie zum Anpassen |

## Prüfung der Schlüsse (Devil's Advocate)

- **Kleiner Effekt gegenüber grobem Goldstandard:** Liegt nTMS schon bei 2–5 mm, sind Verbesserungen von 1–2 mm womöglich nicht von der Ungenauigkeit der DCS zu unterscheiden. Gegenmittel: das Raster der DCS dokumentieren und die Analyse getrennt nach Tumornähe.
- **Zirkelschluss:** Die Leitfähigkeit wird nicht aus dem E-Feld „berechnet“. Würde sie über MEP oder DCS angepasst, wäre die Validierung nicht mehr unabhängig.
- **Pseudo-Labels:** Die Labels aus charm, TumorSynth und SHARM sind automatisch erzeugt. Das Netz kann deren Fehler lernen, deshalb zählt die externe Prüfung.
- **Rosinenpicken vermeiden:** Es gibt Gegenbelege, die einen Einfluss der Tumorleitfähigkeit kaum zeigen [20, 22]. Ein negatives Ergebnis ist deshalb plausibel und sollte vorab als mögliches Ergebnis benannt werden.

## Grenzen dieser Recherche

- Keine systematische Suche: Es wurde nicht in PubMed oder Scopus mit fester Suchstrategie gesucht.
- Die meisten Angaben stammen aus Abstracts.
- Die Werte der Brain-Topography-Studie (2026) stammen aus einem Suchauszug, der Volltext liegt hinter einer Anmeldung.

## Quellen

1. Preoperative cortical mapping for brain tumor surgery using navigated transcranial stimulation: analysis of accuracy. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11430880/
2. Übersicht zu nTMS-Motorkartierung (PMC8305823). https://pmc.ncbi.nlm.nih.gov/articles/PMC8305823
3. Brain Sciences (2024), nTMS vs. DCS, geometrische Zentren. https://doaj.org/article/c94873e7c7cd40c6ac2083d83aad3c9b
4. Weiss Lucas, C. et al. (2020). Human Brain Mapping, 41, 3970.
5. Weise, K. et al. (2020). A novel approach to localize cortical TMS effects. NeuroImage, 209. https://pure.mpg.de/pubman/item/item_3183779_6/component/file_3187170/Weise_2020.pdf
6. Aonuma, S. et al. (2018). A high-resolution computational localization method for transcranial magnetic stimulation mapping. NeuroImage, 172, 85–93. https://dblp.uni-trier.de/rec/journals/neuroimage/AonumaGLHTTM18.html
7. Numssen, O. et al. (2021). Efficient high-resolution TMS mapping of the human motor cortex by nonlinear regression. NeuroImage, 245. https://backend.orbit.dtu.dk/ws/files/264650236/1_s2.0_S1053811921009277_main.pdf
8. Weise, K., Numssen, O. et al. (2023). Precise motor mapping with transcranial magnetic stimulation. Nature Protocols. https://www.nature.com/articles/s41596-022-00776-6.pdf
9. Kubota, Y. et al. (2025). Accurate localization of motor function using TMS with segmentation-free head modeling in patients with brain tumors. Phys. Med. Biol., 70, 225009. https://pubmed.ncbi.nlm.nih.gov/41160985/
10. SimNIBS 4.6: Creating Head Models; add_tissues_to_upsampled. https://simnibs.github.io/simnibs/build/html/tutorial/head_meshing.html
11. Brain Topography (2026), 39:24. https://link.springer.com/content/pdf/10.1007/s10548-026-01178-7.pdf
12. Xie, X., Wang, M. et al. (2026). AutoSimTTF. Phys. Med. Biol., 71, 045004. https://arxiv.org/abs/2410.12196
13. Wu, J., Prados Carrasco, F. (2026). TumorSynth. Radiology: Imaging Cancer (angenommen). https://surfer.nmr.mgh.harvard.edu/fswiki/TumorSynth
14. Timmons, J. J. et al. (2017). End-to-end workflow for finite element analysis of tumor treating fields in glioblastomas. Phys. Med. Biol. https://iopscience.iop.org/article/10.1088/1361-6560/aa87f3
15. Intraoperative Widerstandsmessung, 92 Patienten. Brain Stimulation (2021). https://doi.org/10.1016/j.brs.2021.08.023
16. Tha, K. K. et al. (2016). Electrical conductivity characteristics of glioma. ISMRM. https://archive.ismrm.org/2016/0274.html
17. High-frequency electrical properties tomography at 9.4T for brain tumors. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8603929/
18. Rashed, E. A., Gomez-Tames, J., Hirata, A. (2020). IEEE Trans. Med. Imaging. https://arxiv.org/abs/1910.02420
19. Kubota, Y., Kodera, S., Hirata, A. (2025). CondNet-TART. Phys. Med. Biol., 70, 105002.
20. Kubota, Y. et al. (2025). A noninvasive and dispersive framework for estimating nonuniform conductivity of brain tumor. arXiv 2509.14660. https://arxiv.org/pdf/2509.14660
21. Deep learning based estimation of TMS electric fields (University of Minnesota). https://neurospin.umn.edu/deep-learning-based-estimation-transcranial-magnetic-stimulation-electric-fields
22. Läsionen nach perinatalem Schlaganfall und TMS-E-Feld (PMC7847946). https://pmc.ncbi.nlm.nih.gov/articles/PMC7847946
23. Direct-current electric field distribution in the brain for TTFields applications. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5842745/
24. Kubota et al. (2026). MRI-based estimation of physiologically consistent head conductivity and its impact on depth-dependent electric field distributions in TMS. J. Neural Eng. https://pubmed.ncbi.nlm.nih.gov/42309136/
25. Physics-informed neural operators for rapid electric field prediction (2026). Scientific Reports. https://www.nature.com/articles/s41598-026-74936-z
26. Mills-Nithi algorithm for nTMS motor mapping in healthy subjects and brain tumor patients (2026). https://pubmed.ncbi.nlm.nih.gov/42701450/
27. A standardized protocol for functional motor mapping using nTMS (2026). JoVE. https://pubmed.ncbi.nlm.nih.gov/41838645/
28. Gradient recovery at tissue interfaces: a source of variation in TMS electric-field modeling (2026, Preprint). https://arxiv.org/pdf/2612.15009
29. cuNIBS: fast, feasible and reproducible TMS electric-field modeling (2026, Preprint). https://arxiv.org/pdf/2612.14994
30. Saturnino, G. B., Madsen, K. H., Thielscher, A. Efficient electric field simulations for transcranial brain stimulation. bioRxiv 541409. https://www.biorxiv.org/content/10.1101/541409v1.full.pdf
31. Evaluation and comparison of simulated electric field differences using three image segmentation methods for TMS. Springer. https://link.springer.com/chapter/10.1007/978-3-031-15451-5_5
32. Saturnino, G. B., Thielscher, A., Madsen, K. H., Knösche, T. R., Weise, K. A principled approach to conductivity uncertainty analysis in electric field calculations. NeuroImage 188, 821–834 (2019). https://doi.org/10.1016/j.neuroimage.2018.12.053
33. Thielscher, A., Opitz, A., Windhoff, M. Impact of the gyral geometry on the electric field induced by transcranial magnetic stimulation. NeuroImage 54, 234–243 (2011). https://doi.org/10.1016/j.neuroimage.2010.07.061
