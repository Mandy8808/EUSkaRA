# Analysis of existing simulations

[Documentation](../../docs/analysis.md) · [Notebook catalogue](../README.md) · [Legacy notebooks](legacy/README.md)

For a self-contained run and controlled validation, see the [postprocessing workflow](../workflows/postprocessing.ipynb).

These five manual notebooks read existing results and never launch evolution.
Inspect the inventory, then choose the input in the selection cell.

| Selection | `RUN_INDEX` | `RUN_PATH` |
| --- | --- | --- |
| Fourth displayed row | `3` | `""` |
| Saved directory | `None` | `"runs/profile_proca_radial_n_1"` |
| Path from `EUSKARA_ANALYSIS_OUTPUT` | `None` | `""` |

An explicit index or path overrides the environment. The cell stops if you
set both, select an invalid row or leave the run unspecified. A path can be
relative to the project root or absolute, even outside the checkout.
Indices start at zero and can change when the inventory is refreshed.
For reproducibility use a path and check the printed metadata. The resolved
directory and settings are recorded in `source.json` beside each analysis.

| Notebook | Purpose |
| --- | --- |
| [01_inspect_run](01_inspect_run.ipynb) | Inventory, mass accounting, energy and momentum on their own time calendars. |
| [02_radial_profiles](02_radial_profiles.ipynb) | Fixed-centre or peak-following shell profiles, time-weighted averages and centre histories. |
| [03_frequency_analysis](03_frequency_analysis.ipynb) | Fixed-probe complex phase and density spectra; sampling checks and explicit sign convention. |
| [04_compare_runs](04_compare_runs.ipynb) | Explicit run selection, common physical windows, mass balances and optional matched radial averages. |
| [05_visualization_and_videos](05_visualization_and_videos.ipynb) | Density/component slices, volume projections and optional single/comparison HTML videos. |

Every notebook contains explanations before the calculation and comments on the
important code lines. Plots are displayed and saved. Video creation and expensive
multi-run radial reduction are opt-in. Analysis products go to
`runs/analysis/<run-name>-<path-digest>/`, preventing same-named inputs from
sharing an output folder. Repeating an analysis overwrites its derived products,
not original simulation files; preserve a copy for different analysis variants.

## Required outputs

- Global diagnostics: the respective saved mass, energy or momentum stream.
- Radial profiles and projections: full `rho` or `psi` volumes. Multicomponent
  density is the sum of component squared amplitudes.
- For frequencies the notebook tries a complex x line, a full complex volume
  and then the saved `Frequency` diagnostic. Set `STREAM = "save_energies_Frequency"`
  to select the diagnostic directly. Each component is sampled at its fixed
  initial density maximum. Verify the probe convention for older runs.
- Videos: saved density planes, or component-density planes reconstructed from
  complex planes for single-run views. Comparison videos require matched physical
  times and coordinates and use one colour normalization.

Missing optional streams are reported individually. Missing/invalid physical
times stop the affected calculation; no guessed calendar or silent interpolation
is used. Older object diagnostics require an explicit trust decision. Verify the files
before setting `TRUST_LEGACY_NPZ = True` or adding a specific comparison label
to `TRUSTED_LEGACY_RUNS`. Pickle can execute code.

## Physical interpretation

With absorption, remaining mass alone is not conserved. The exact removed-mass
ledger is used if available; a missing ledger does not become zero loss. Energy
and momentum changes in absorbing runs may be physical. A late-only mass history
is referenced to its first saved total, not proof of conservation since t=0.

Peak following can switch objects in a merger; inspect the returned centres.
Complete spherical shells must fit in every snapshot. The initial averaging
window (last 40% of saved coverage) is editable and is not an automatic relaxation
criterion. Empty shells remain NaN. Time means use trapezoidal physical-time weights.

FFT requires uniform sampling and at least eight samples. Phase fitting is
withheld near field zeros. Frequency uses `psi = A exp(-i omega t)` and no automatic
potential offset correction. Bin width is spectral resolution, not uncertainty;
Nyquist checks cannot certify that an unknown input is unaliased.

The [six-soliton study](../absorbing_boundary_study/README.md) remains a dedicated
experiment with a common prescribed surface and per-face current analysis.
Its comparison includes local continuity and the absorber sink. Generic analysis
notebooks do not infer a universal reflection coefficient from halo infall.

## Implementation and migration

Shared read-only helpers are in `euskara.io.analysis`; radial streaming and
frequency checks are in `euskara.observables.analysis`, reusing the existing
readers and radial averaging API. No integrator changes are required.

The [legacy soliton notebook](legacy/soliton_frequency.ipynb) uses the current
signed spectrum and the potential convention of the stationary reference.
See [archive notes](legacy/README.md) for the original versions.
