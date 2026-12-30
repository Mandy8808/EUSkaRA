# Practical workflows

**English** · [Español](es/workflows.md)

For a function-by-function explanation before starting a research notebook,
read the [code guide](code-guide/index.md). It includes complete small examples
and the contracts needed to extend each pipeline.

<a id="complete-experiment"></a>

## One star through all three solvers

Open [00_complete_scientific_workflow.ipynb](../notebooks/workflows/00_complete_scientific_workflow.ipynb)
in the installed kernel. From a Git LFS checkout these commands fetch just
the notebook and install its dependencies.

```bash
python scripts/fetch_data.py workflow
python -m pip install -e ".[notebooks]"
```

Run all cells in order. The notebook solves a free, linearly polarized
Proca ground state. It uses the same solution to compute the $J=0$ spectrum
and to initialize a perturbed $40^3$ evolution. Each execution creates a new
directory under `runs/workflows/complete/`. The [English manual](../references/EUSkaRA_manual_en.pdf)
explains the results on pages 26–27.

| File | What to check |
| --- | --- |
| `equilibrium.npz` and `mode.npz` | Unperturbed profile in evolution units and longitudinal eigenvector in background units. |
| `evolution/run_metadata.json` and `evolution/input_profiles.npz` | Effective settings, package version, profile checksums and the perturbed initial tables. |
| `density_and_spectrum.png` and `summary.json` | A density peak near $0.38965$ and a mode near $0.41049$ are separated by about $0.21$ bins. The signed carrier has a different interpretation. |
| `remnant/ranking.csv` and `remnant/stability.csv` | Compare density fits and two core windows. The short run leaves the relaxation rate unresolved. |

To reuse the run, paste its printed `RUN_PATH` into the [analysis notebooks](analysis.md).
For a longer observation double both the duration and number of saves.
Check spatial and temporal convergence before drawing physical conclusions.

## Start from a notebook

The recommended workflow is to copy one of the notebooks in
[`notebooks/`](../notebooks/) and change only the physical and numerical
parameters needed for the experiment. This preserves the expected array
shapes and output conventions.

The notebooks are grouped around:

- profile construction;
- Gaussian, soliton, ellipsoidal and Proca simulations;
- collisions and multi-frequency configurations;
- saved-data visualisation;
- frequency and oscillation analysis.

## Configure output explicitly

For reproducible runs, set the output address and save cadence instead of
relying on the defaults:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

evolution = EvolutionConfig(gridlength=10, resol=128, tmax=1)
save_config = OutputConfig(
    address="runs/my_experiment", save_number=20,
    data_save={"grid": True, "save_rho": True, "save_psi": False,
               "save_phi": False, "save_energies": True},
)
diagnostics = DiagnosticsConfig()
```

Pass `save_config` as `output_config` (and the other configurations as
`evolution_config` and `diagnostics_config`) to `euskara.evolve`. Keep the
configuration and generated data together so a run can be reconstructed.

## Select conserved quantities

The default diagnostics include particle number and energy. Additional
diagnostics can be enabled with `comp_conserv_update`:

```python
diagnostics = DiagnosticsConfig(Pi=True, Frequency=True)
```

Pass `diagnostics` as `diagnostics_config`; only enable expensive diagnostics when they are needed for the analysis,
especially at high resolution.

## Optional Fourier acceleration

NumPy FFTs are the default fallback. Install the optional dependency when
the environment supports it:

```bash
python -m pip install ".[fftw]"
```

The runtime prints a warning and continues with NumPy if `pyFFTW` is not
available. FFmpeg is separate and is only needed when exporting video.

## Validate a change

From the repository root:

```bash
python -m pytest
python -m compileall euskara
```

For a lightweight API check:

```python
import euskara
from euskara.backgrounds import system

assert callable(euskara.evolve)
assert callable(system)
```

The test suite also runs a short, deterministic end-to-end Gaussian evolution
with `EvolutionConfig` and `OutputConfig`, checking that output is written to
the pytest temporary directory.  It validates finite potential and density
arrays, the discrete particle-number invariant, finite RHS/profile
observables for single- and multifrequency background systems. These checks
use minimal grids and integration intervals; they are smoke tests, not
physical convergence studies. Notebook coverage is intentionally lightweight:
the suite exercises equivalent setup/API cells and never executes the
heavy, data-producing notebooks end to end.

For background diagnostics, import plotting helpers from
`euskara.visualization` and select Matplotlib's non-interactive `Agg` backend
in automated jobs.
