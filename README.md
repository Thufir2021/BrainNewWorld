# BrainNewWorld

> **What is BrainNewWorld?** A method development project (proof of concept): a deep learning model that turns a standard MRI into a personal conductivity map of the head, including brain tumours, so that nTMS motor mapping can be simulated more accurately.

Estimates the voxel-wise electrical conductivity of the human head directly from T1- and T2-weighted MRI, without tissue segmentation.

The long-term goal is more accurate electric field simulations for navigated transcranial magnetic stimulation (nTMS) in patients with brain tumours. Clinical navigation systems use simple head models, and the standard segmentation of tools such as SimNIBS does not distinguish tumour tissue from surrounding brain. By accounting for the heterogeneous composition of tumours, including necrotic cores, peritumoral oedema and active tumour rims, the model aims to provide more realistic conductivity maps and, in turn, a more precise localisation of the motor hotspot and centre of gravity, validated against direct cortical stimulation.

> **Status: work in progress, not published.** There is no paper and no peer review yet, and trained weights
> are not released. Research code only. Not a medical device, not for clinical use.

## What is here

An independent PyTorch reimplementation of the CondNet-TART architecture described by Kubota, Kodera and
Hirata (2025), trained from scratch on public data. It is not the authors' code. Where the paper leaves a
detail open, the choice is listed at the top of `src/modell.py`. Code and comments are in German.

| File | Purpose |
|---|---|
| `src/daten_holen.py` | downloads heads from SHARM and ReMIND and converts them to one format |
| `src/modell.py` | networks and loss functions |
| `src/trainieren.py` | pretraining on tissues, training on conductivity, evaluation |
| `src/vergleichen.py` | compares all models head by head, including a simple table baseline |
| `results/` | settings, training curves and scores of every run, plus the comparison log |
| `docs/RECHERCHE.md` | literature review behind the plan (German) |

## Results so far

40 training heads, 16 validation heads, healthy subjects (SHARM). Mean absolute error over eight tissues,
averaged per head. Lower is better.

| Method | Error (S/m) | SD across heads |
|---|---|---|
| Segment tissue, then look up the table value (baseline) | **0.0523** | 0.0087 |
| CondNet-TART, pretrained encoder and transformer fixed | 0.0543 | 0.0075 |
| CondNet-TART, pretrained encoder fixed, transformer trainable | 0.0545 | 0.0081 |
| Transformer U-Net without pretraining | 0.0634 | 0.0073 |
| Plain U-Net | 0.0645 | 0.0086 |

The tissue segmentation used for pretraining reaches a mean Dice score of 0.897.

**What this shows.** The pretrained version with fixed weights beats the transformer U-Net trained from
scratch on 16 of 16 heads, which suggests that pretraining helps. The two networks are not identical in size.

**What this does not show.** The simple baseline is at least as good as the deep networks here. That is expected,
because the reference conductivities in healthy heads are themselves one value per tissue. A benefit in heads with
a tumour has not been shown.

**Limits.** One training run per model. Three of the 16 validation heads were also used to pick the best epoch.
The 30 test heads have not been evaluated yet.

**Skull and CSF.** Compared with SimNIBS on three heads, the SHARM labels agree well for brain (Dice 0.95), less for
CSF (0.72) and poorly for skull (0.63). Step I checked this against IXI025 (IT'IS, semi-manual labels): IT'IS and SimNIBS
agree no better (skull Dice 0.69, CSF 0.54). In the skull vault, the skull-to-brain volume ratio is 0.27 for IT'IS,
0.30–0.36 for SimNIBS and 0.33–0.37 for SHARM (same heads as SimNIBS: −7 % to +22 %). No source is a reliable
reference for skull and CSF.

## Plan

The core problem: there are no measured conductivity maps of the head at TMS frequencies, so every training target
is an assumption. The plan therefore builds clean tumour head models first, then the model, and checks the maps
with tests that do not share the training assumptions.

| Step | Title | Content |
|---|---|---|
| I | Skull | compare SHARM, SimNIBS and IXI025, choose one source for skull and CSF |
| II | Tumour head models | TumorSynth zones + SimNIBS `charm` + `add_tissues_to_upsampled`, test with and without inpainting |
| III | TCIA data | find tumour heads with skull, check licence and sequences |
| IV | Tumour targets | conductivity for necrosis, active tumour and oedema in the measured order |
| V | Tumour model | train CondNet-TART on tumour heads, compare with table and formula |
| VI | Check the maps | synthetic heads, measured order, ADEPT |
| VII | Electric field | predicted maps in SimNIBS, compute the nTMS field |
| VIII | Localisation | find hotspot and centre of gravity, measure distance to direct cortical stimulation |

**I. Skull**
- done: IXI025 compared with SHARM and SimNIBS; no source agrees well with another (see above)
- so: weight skull and CSF lower in the loss (0.5), report them separately, keep IXI025 as an external test head

**II. Tumour head models.** `charm` has no tumour class and leaves a hole. Per head:
- TumorSynth: whole tumour plus oedema, enhancing tumour and necrosis (input T1 with contrast, optional T2 and FLAIR)
- optional inpainting (FastSurfer-LIT or Virtual Brain Grafting) so that `charm` sees a normal brain
- `charm` for scalp, skull, CSF, grey and white matter
- insert tumour zones with `add_tissues_to_upsampled`, re-mesh with `charm --mesh`, own conductivity per zone
- inpainting is dropped if, without it, the field at M1 changes by less than 5 % and its peak moves less than 2 mm
  (about the size of conductivity uncertainty and numerical error in the literature); tested on three heads:
  small tumour far from M1, large tumour, tumour at M1

**III. TCIA data**
- only whole heads with skull and T1 or T2 (skull-stripped sets such as BraTS are used for tumour zones only)
- per collection: licence, number of subjects, sequences; data stay local

**IV. Tumour targets**
- start: the formula from Kubota et al. (arXiv 2509.14660)
- guide rail: intraoperative measurements give the order necrosis > active tumour > oedema > white matter;
  the order is used, not the absolute values (measured at 140 Hz)
- candidate: training without voxel-wise targets via statistics, rank and smoothness losses
  (Kubota, Yamasaki, Hirata 2026, *J. Neural Eng.* 23 046007)

**V. Tumour model**
- reproduce the tumour extension first, then own changes one at a time, three seeds each:
  loss on log σ, randomised or rank-based targets, per-voxel uncertainty, five neighbouring slices as input
- baselines in every comparison: tissue + table, one fixed tumour value, formula without a network
- labels from `charm` and TumorSynth are pseudo-labels, so step VI decides, not the training error

**VI. Check the maps**
- synthetic heads: real tumour shapes in healthy heads with a known conductivity map
- measured order of tumour zones
- ADEPT (simulated brains with known conductivity)
- optional: MR electrical properties tomography or tissue samples

**VII. Electric field**
- map conductivity onto the SimNIBS mesh, one value per element
- tests: sphere with analytic solution; fixed values must reproduce standard SimNIBS
- Monte Carlo over conductivity ranges

**VIII. Localisation**
- hotspot and centre of gravity as in Kubota et al. (2025, *Phys. Med. Biol.* 70 225009), plus nonlinear regression
  after Weise and Numssen
- compare sphere model, SimNIBS with fixed values, one fixed tumour value and the predicted maps in the same patients
- direct cortical stimulation is used for testing only, never for fitting
- reference: nTMS alone is 11.4 ± 8.3 mm from direct stimulation (Weiss Lucas et al. 2020); a gain is most
  likely where M1 lies in or next to the tumour, so results are split by distance to the tumour

**Reproducibility.** Fixed split by subject (150 / 16 / 30), test heads used once per phase, MLflow for runs,
one config file per run, pinned package versions, Snakemake for the head-model chain. Patient data never enter Git.

## Run it

Training and comparison need an NVIDIA GPU with CUDA.

```
pip install -r requirements.txt
python -m pytest -q src
python src/daten_holen.py sharm 196
python src/trainieren.py schichten
python src/trainieren.py gewebe --koepfe 40
python src/trainieren.py sigma --art fixed --koepfe 40 --stapel 24
python src/trainieren.py sigma --art trainable --koepfe 40 --stapel 24
python src/trainieren.py sigma --art neu --koepfe 40 --stapel 24
python src/trainieren.py sigma --art unet --koepfe 40 --stapel 24
python src/vergleichen.py
```

## Data

This repository contains no images. The scripts download them from the original sources, whose terms apply.

- **SHARM**: Rashed et al., [arXiv:2309.06677](https://arxiv.org/abs/2309.06677),
  [doi:10.6084/m9.figshare.31150387](https://doi.org/10.6084/m9.figshare.31150387). Based on images from the IXI dataset
  (CC BY-SA 3.0). The SHARM record states no licence of its own, which is one reason why no weights are released here.
- **ReMIND**: Juvekar et al. 2024, [doi:10.1038/s41597-024-03295-z](https://doi.org/10.1038/s41597-024-03295-z), CC BY 4.0.
  Prepared for the next step, not used in the results above.

## References

- Kubota, Kodera, Hirata 2025, *Phys. Med. Biol.* 70 105002 (CondNet-TART)
- Kubota et al. 2025, *Phys. Med. Biol.* 70 225009 (localisation)
- Kubota et al., [arXiv:2509.14660](https://arxiv.org/abs/2509.14660) (tumour conductivity)
- Kubota, Yamasaki, Hirata 2026, *J. Neural Eng.* 23 046007
- Weiss Lucas et al. 2020, *Hum. Brain Mapp.* 41, 3970
- TumorSynth: [FreeSurfer wiki](https://surfer.nmr.mgh.harvard.edu/fswiki/TumorSynth);
  SimNIBS [`add_tissues_to_upsampled`](https://simnibs.github.io/simnibs/build/html/documentation/command_line/add_tissues_to_upsampled.html)
- Full list: [docs/RECHERCHE.md](docs/RECHERCHE.md)

## Licence

Code: [MIT](LICENSE).
