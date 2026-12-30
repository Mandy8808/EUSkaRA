# Analysis of existing simulations

[Documentation](../../docs/analysis.md) · [Notebook catalogue](../README.md) · [Legacy notebooks](legacy/README.md)

For a self-contained run and controlled validation, see the [postprocessing workflow](../workflows/postprocessing.ipynb).

These six manual notebooks read existing results and never launch evolution.
Inspect the inventory, then choose the input in the selection cell.

The source ZIP includes these six notebooks. Follow the [archive guide](../../docs/archive.md) to restore one campaign. If the inventory shows a Git LFS pointer, follow the command in
`status` for the [selected campaign](../../runs/README.md#checksums) and
refresh the inventory. Partially fetched runs list only streams whose data
and required grid are free of LFS pointers. Enabling pickle cannot fetch files.

The inventory shows the experiment, case, variant, model, polarization,
angular number, physical node counts, box length, grid points per axis and
configured duration. A dash marks an unknown or inapplicable value. The
`historical` flag means a match in the [reference catalogue](../../runs/README.md).
Keep the original row indices when filtering. Select a saved path to repeat
the analysis after refreshing the table.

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
| [02_radial_profiles](02_radial_profiles.ipynb) | Total and component profiles, three centre choices, angular and temporal scatter, enclosed particle numbers and size histories. |
| [03_frequency_analysis](03_frequency_analysis.ipynb) | Signed field and density spectra, sampling checks, ranked peaks and a density spectrogram. |
| [04_compare_runs](04_compare_runs.ipynb) | Explicit run selection, common physical windows, mass balances and optional matched radial averages. |
| [05_visualization_and_videos](05_visualization_and_videos.ipynb) | Density/component slices, volume projections and optional single/comparison HTML videos. |
| [06_remnant_characterization](06_remnant_characterization.ipynb) | Core and halo budgets, time windows, optional fraction refinement, potential correction and identification checks. |

The inventory uses dashes for display only. Filter the numeric columns of
`table` and keep their original row indices. All six notebooks write under
`runs/analysis/<run-name>-<path-digest>/`. The digest is the first eight hex
characters of the SHA-256 hash of the resolved run path. Notebook 06 creates
a new `remnant-.../` subdirectory with its own `source.json` for each analysis.
Earlier directories stay in place. Other notebooks may overwrite their own
derived files on a rerun. Save a copy to compare analysis variants.

In [notebook 04](04_compare_runs.ipynb), add paths to `RUNS`. The mass, energy,
momentum and corrected balance plots share one closed physical interval.
Each curve uses its own samples and retains its original reference.
`COMPUTE_RADIAL = False` skips volume reads. Enable it explicitly to average
over the last 40% of common **volume** coverage and check `start` and `end`
in `compared_radial_profiles.csv`. The trapezoidal time average interpolates
the radial profile linearly at any endpoint between samples. See the [two-run example](../../docs/analysis.md#comparing-runs-at-shared-times).
Video creation in notebook 05 is also opt-in.

## Required outputs

- Global diagnostics: the respective saved mass, energy or momentum stream.
- Radial profiles and projections: full `rho` or `psi` volumes. Multicomponent
  density is the sum of component squared amplitudes. In notebook 02 set
  `COMPONENTS = True` to read `volume_psi`. The time series in `radial_sizes.csv`
  include the fraction of box particles inside the outer sphere. The archive
  `radial_history.npz` contains numeric arrays for reuse without pickle.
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

Notebook 06 also exports `aperture_windows.csv`. Choose a fixed comparison
radius and inspect the same four methods over the full interval and its
halves. An empty rate is inconclusive. The [controlled example](../workflows/core_stability.ipynb)
checks mass and size against direct Cartesian sums and verifies the sign of
the rate for isolated oscillations.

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

The frequency notebook writes `frequency_peaks.csv`. A varying component
density with at least 32 uniform samples also yields a spectrogram in PNG
and NPZ formats. See the [spectral examples](../../docs/analysis.md#multiple-peaks-and-a-density-spectrogram).

For a remnant, enable `COMPONENTS` and `USE_POTENTIAL` when the volumes
are available. Set `REFINE_FRACTIONS = (.2, .3, .4, .5)` with `FRACTIONS = None`
to search the excited component share. Read `summary.csv` for the checks
and `fraction_scan.csv` for the trials. The [controlled example](../workflows/remnant_characterization.ipynb)
explains how to interpret exchanged channels.

The [six-soliton study](../absorbing_boundary_study/README.md) remains a dedicated
experiment with a common prescribed surface and per-face current analysis.
Its comparison includes local continuity and the absorber sink. Generic analysis
notebooks do not infer a universal reflection coefficient from halo infall.

## Implementation and migration

Use `euskara.io.analysis` to discover and read saved runs. Import radial
profiles and frequency analysis from `euskara.postprocessing`. The
[migration guide](../../docs/migration.md#saved-run-imports) lists the affected functions.

The [legacy soliton notebook](legacy/soliton_frequency.ipynb) uses the current
signed spectrum and the potential convention of the stationary reference.
See [archive notes](legacy/README.md) for the original versions.
