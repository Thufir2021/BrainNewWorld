# BrainNewWorld

Estimates the voxel-wise electrical conductivity of the human head directly from T1- and T2-weighted MRI data, without requiring explicit tissue segmentation.

The long-term goal is to improve electric field simulations for navigated transcranial magnetic stimulation (nTMS). In particular, the approach aims to address a limitation of conventional tools such as SimNIBS, which do not explicitly distinguish tumour tissue from surrounding brain tissue in their standard head models. By accounting for the heterogeneous composition of brain tumours, including necrotic cores, peritumoral oedema and active tumour rims, the model aims to provide more realistic conductivity distributions and, consequently, more accurate electric field predictions.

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

## Roadmap

Healthy heads (above) are done. Next, the tumour. Details in German: [docs/PLAN.md](docs/PLAN.md).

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
- Kubota et al., [arXiv:2509.14660](https://arxiv.org/abs/2509.14660)

## Licence

Code: [MIT](LICENSE).
