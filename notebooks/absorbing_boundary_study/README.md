# Six-soliton absorbing-boundary study

[Notebook catalogue](../README.md) · [Absorbing-boundary documentation](../../docs/temporal-evolution/absorbing-boundaries.md) · [Prior 3D packet results](../../docs/reports/absorber-3d-report.md)

This is a new, manual research study. The notebooks are prepared but the physical
simulations have **not** been executed. Use the `ciencia` kernel.

## Execution order

1. [Periodic control](01_periodic.ipynb): six scalar n=0 solitons, no absorber.
2. [Tanh](02_tanh.ipynb): the same initial field, with a tanh layer.
3. [Polynomial](03_polynomial.ipynb): the same initial field, with a polynomial layer.
4. [Compare](04_compare.ipynb): diagnostics, per-face matter flux, angular/time
   averages and three synchronized 2D videos, displayed inline and saved.

The first three can run in any order, but should normally run sequentially to
avoid competing for RAM and disk. The comparison requires all three completed
runs. No notebook in the existing `analysis` folder is changed by this study.

## Shared initial conditions

`_study.py` contains `DEFAULTS`, profile loading, deterministic initial conditions,
configuration and analysis helpers. Each simulation notebook comments the relevant
choices and explicitly calls the existing `euskera.evolve` entry point.

Six equal n=0 profiles from the trusted repository archive
`profiles/profiles_const_lam_0_n_0_1.npz` (entry zero, no radial nodes) are coherently
superposed in one scalar field with zero self-interaction and alpha=1. Positions
are random in three dimensions, with minimum separation 10 and maximum radius 14
around their common mean. Inward velocities are `-position/40`; relative phases
use a separate fixed seed. These are not six independent field components.
Interference means their initial total norm need not equal six isolated norms.

The setup favours collisions and investigates halo formation. Neither formation
of a relaxed halo by t=100 nor a resolved final core is guaranteed. Inspect late
profiles, core oscillations/motion and independent numerical refinements.

A shared `study.json` freezes the seed, profile hash, positions, velocities,
phases and settings. All simulations must use the same study directory. Change
settings in `_study.DEFAULTS` before starting an experiment, restart notebook
kernels after changing the helper, and choose a new directory for modified runs.
The default is `runs/absorbing_boundary_study/six_solitons_v1`; override with
`EUSKERA_ABSORBER_STUDY`. Existing nonempty case directories are protected.

## Exploratory parameters and rationale

| Setting | Default |
| --- | --- |
| Box / grid / dx | 80 / 160³ / 0.5 |
| Duration / step factor | 100 / 0.5 |
| Polynomial width / strength | 8 / 1 |
| Tanh width / strength | 5 / 1 |
| Absorbing time scheme | symmetric |
| Observation cube half-width | 22 |
| Fixed core aperture / radial maximum | 4 / 20 |
| Diagnostic and plane intervals | approximately 0.25 |
| Complex-volume interval | approximately 1 |
| Late averaging interval | 60 to 100; editable |

The polynomial transition spans 16 cells and begins at coordinate magnitude 32.
The tanh transition scale spans 10 cells and is narrower to reduce its tail near
the initial objects. Both use strength 1 as a starting choice. These settings are
**not calibrated optima**. This is a comparison of practical configurations, not
a controlled equal-width comparison of profile functions alone. Gravity remains
periodic in every case. Absorption changes the field and therefore its source.

## Saved information and resource requirements

Each run saves HDF5 data through Euskera's existing selective-output machinery:

- 401 mass, total-energy and three-component momentum samples.
- 401 density planes in each of xy, xz and yz.
- 101 full complex psi volumes, including initial/final fields. Density is
  reconstructed from psi; duplicate density volumes are unnecessary.
- Effective run metadata; absorbing cases also save `absorption_history.csv`.
- A case completion marker only after successful evolution, plus a text log.

The current estimator gives approximately **6.404 GiB final output per case** and
**14.088 GiB peak disk during consolidation per active case**. Three final runs
use about 19.2 GiB; running the third while retaining the other two can require
about 26.9 GiB before analysis products and safety margin. Allow at least 30 GiB
free for this initial study. Working-array estimates exclude FFT plans and Python
and model overhead. Preview the estimator before executing the simulation cell.
Increasing resolution or output cadence increases these costs substantially.

Full psi volumes permit spectral current reconstruction at every saved volume;
they are analysis outputs, not supported restart checkpoints. The one-unit
sampling interval may miss short flux pulses and must be refined independently.

## Comparison and interpretation

The comparison verifies initial-field hashes, experiment identity and actual
saved time arrays. It processes one complex volume at a time and writes reduced
CSV/NPZ outputs to `comparison/`.

Mass is expected to remain constant only in the control. With absorption, inspect
remaining plus cumulative removed mass. Energy and momentum are plotted as
physical quantities; there is no removed-energy or removed-momentum ledger.

Currents use `Im(conj(psi) grad(psi))` with spectral derivatives, interpolated to
the cell-aligned observation-cube faces. Separate incoming/outgoing rates and
per-face incoming rates are retained. Local continuity includes the volume sink
`2 Gamma rho`, essential for tanh. Its residual measures sampled numerical
consistency, not the same identity as the exact global mass ledger. A fixed
interior surface is not the periodic box boundary. These fluxes can contain
physical infall, reflection and re-entry, and do not uniquely separate them.

Radial profiles use complete spherical shells around the common origin and
physical-time trapezoidal averaging. Whole-window and two half-window means
help reveal nonstationarity. Peak displacement is displayed alongside core mass;
if the object moves, the fixed aperture is not a comoving core measurement.

Videos have three synchronized columns and a common logarithmic density scale.
They are central slices, not projections. HTML export needs no ffmpeg; MP4 is
optional. Every plot is displayed and saved. No result is presented as evidence
of a halo until the user executes the study and checks the outcomes.
