# Simulation data and videos

**English** · [Español](es/archive.md)

Choose a campaign for the [analysis notebooks](analysis.md) or
[watch the nine videos](#videos) without downloading any simulations.
The [EUSkaRA community on Zenodo](https://zenodo.org/communities/euskara/) collects research materials.

| Material at revision `4edda47` | Version DOI | License |
| --- | --- | --- |
| Ten campaigns | [10.5281/zenodo.25796655](https://doi.org/10.5281/zenodo.25796655) | CC BY 4.0 |
| Nine original videos | [10.5281/zenodo.25803911](https://doi.org/10.5281/zenodo.25803911) | CC BY 4.0 |
| 93 notebooks with outputs | [10.5281/zenodo.25804041](https://doi.org/10.5281/zenodo.25804041) | MIT with BSD-3-Clause notices for derived portions |

Cite the record you use. Each DOI identifies historical materials separately from the software.

The [17 videos for *Beyond the ground state*](https://doi.org/10.5281/zenodo.25808881)
form a separate CC BY 4.0 collection. Choose **By publication** in the gallery
to find a figure or copy the video citation.

<a id="upgrade"></a>

## Updating an older clone

Before updating, copy any historical runs, videos or notebooks you want to keep
outside the checkout. Git can remove formerly tracked files when switching revisions.
Restored files are ignored by Git. Keep your own backups.

From the project root, restore the 12 historical notebooks into their `legacy/` folders.
The command checks the 184 MiB ZIP and each notebook before installation.
For offline use, add `--from-dir downloads` with `historical-notebooks.zip` in that directory.
The separate `research-notebooks.zip` contains the other 81 notebooks from that revision.
Extract it into an empty folder to preserve current examples.

```bash
python scripts/fetch_data.py archive
python scripts/fetch_data.py archive --check
```

## Ten historical campaigns

Each ZIP preserves its original directory, parameters, grid and available diagnostics,
lines or planes. These reduced outputs lack full three-dimensional snapshots.
The original external profiles for the two-frequency run are unavailable.
The current three-frequency template represents a different equilibrium.

| Directory | Grid | End time | ZIP (MiB) |
| --- | ---: | ---: | ---: |
| `gaussiana_central_pot` | 160³ | 5 | 2.84 |
| `halo_0` | 190³ | 200 | 213.84 |
| `profile_collition_radial_linear_n_0` | 180³ | 500 | 1506.64 |
| `profile_ell_n_1` | 160³ | 200 | 123.05 |
| `profile_multifrequency_0` | 180³ | 1000 | 189.40 |
| `profile_proca_circular_0` | 160³ | 200 | 305.81 |
| `profile_proca_linear_0` | 160³ | 200 | 184.69 |
| `profile_proca_radial_n_1` | 180³ | 300 | 812.55 |
| `profile_soliton_gaussiana_0` | 160³ | 200 | 75.95 |
| `profile_soliton_n_1` | 160³ | 200 | 57.55 |

## Restoring the first excited soliton

The first command downloads only the selected ZIP from Zenodo.
If you have the ZIP, put it in `downloads/` and use the second command.
Both work from the project root without Git.

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1
```

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1 --from-dir downloads
```

Verify the files before analysing the signal. Exit code 0 means every file matches,
1 indicates missing data and 2 reports an error. Use `--record ID` for the numeric ID
of a published Zenodo version. The ZIP must match the pinned local manifest.
The downloader preserves modified local files.

```bash
python scripts/fetch_data.py --campaign profile_soliton_n_1 --check
```

```python
from euskara.io import read_output
from euskara.postprocessing import signal_spectrum

run = "runs/profile_soliton_n_1"
line = read_output(run, "line_x_psi")
psi = line["data"][:, 0, :]
probe = psi[:, psi.shape[1] // 2]
spectrum = signal_spectrum(line["time"], probe, complex_phase=True)
print(len(probe), spectrum["peak_omega"])
```

The probe gives 401 samples from 0 to 200 and a peak near −1.473 in angular
frequency. This is the FFT peak of the complex signal under the
$\psi \propto e^{-i\omega t}$ convention. Stability requires additional diagnostics.

[Catalogue](../runs/catalog.csv) · [SHA-256](../runs/SHA256SUMS) · [ZIP](../runs/archives.json)

<a id="videos"></a>

## Historical gallery

The previews retain the duration and frame count of each source. Play a video on demand
or follow its MP4 link for the original gallery export.

<a id="collition-proca"></a>

### Collision of Proca configurations

<!-- preview:collition_proca -->

5:34 · 1920 × 840 · 9.18 MiB · [Original MP4](https://zenodo.org/records/25803911/files/collition_proca.mp4?download=1)

<a id="ell-boson-1"></a>

### An ℓ-boson star

<!-- preview:ell_boson_1 -->

2:14 · 1920 × 840 · 1.82 MiB · [Original MP4](https://zenodo.org/records/25803911/files/ell_boson_1.mp4?download=1)

<a id="front-coll-proca-solit"></a>

### Head-on collision

<!-- preview:front_coll_proca_solit -->

0:34 · 1920 × 840 · 0.34 MiB · [Original MP4](https://zenodo.org/records/25803911/files/front_coll_proca_solit.mp4?download=1)

<a id="gaussiana-central"></a>

### Gaussian wave packets

<!-- preview:gaussiana_central -->

0:04 · 1920 × 840 · 0.05 MiB · [Original MP4](https://zenodo.org/records/25803911/files/gaussiana_central.mp4?download=1)

<a id="halo-boson"></a>

### Halo formation

<!-- preview:halo_boson -->

2:14 · 1920 × 840 · 6.44 MiB · [Original MP4](https://zenodo.org/records/25803911/files/halo_boson.mp4?download=1)

<a id="proca-circularp-0"></a>

### Circular polarization

<!-- preview:proca_circularP_0 -->

2:14 · 1920 × 840 · 3.73 MiB · [Original MP4](https://zenodo.org/records/25803911/files/proca_circularP_0.mp4?download=1)

<a id="proca-linearp-0"></a>

### Linear polarization

<!-- preview:proca_linearP_0 -->

2:14 · 1920 × 840 · 1.67 MiB · [Original MP4](https://zenodo.org/records/25803911/files/proca_linearP_0.mp4?download=1)

<a id="proca-solit-0"></a>

### Proca soliton

<!-- preview:proca_solit_0 -->

3:20 · 1920 × 840 · 12.19 MiB · [Original MP4](https://zenodo.org/records/25803911/files/proca_solit_0.mp4?download=1)

<a id="proca-solit-0-root-export"></a>

### Proca soliton · alternate export

<!-- preview:proca_solit_0_root_export -->

3:20 · 800 × 350 · 4.09 MiB · [Original MP4](https://zenodo.org/records/25803911/files/proca_solit_0_root_export.mp4?download=1)
