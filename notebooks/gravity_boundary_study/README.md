# Gravity and absorption: four-simulation comparison

[Notebook catalogue](../README.md) · [Gravity solvers](../../docs/temporal-evolution/gravity-solvers.md)

A manual six-soliton study following the analysis in
[absorbing_boundary_study](../absorbing_boundary_study/README.md). It does not modify
that study or reuse its output directories. Use the **ciencia** kernel.
The full `six_solitons_v1` simulations have been executed locally through t=100.
Their results are exploratory; numerical convergence has not been established.

## Notebooks

| Order | Notebook | Potential | Absorbing layer |
| --- | --- | --- | --- |
| 1 | [Periodic](01_periodic.ipynb) | Periodic | None |
| 2 | [Isolated](02_isolated.ipynb) | Isolated VGF | None |
| 3 | [Periodic + absorber](03_periodic_absorbing.ipynb) | Periodic | Polynomial |
| 4 | [Isolated + absorber](04_isolated_absorbing.ipynb) | Isolated VGF | Polynomial |
| 5 | [Comparison](05_compare.ipynb) | All four cases | — |
| 6 | [Numerical validation](06_numerical_validation.ipynb) | Periodic and isolated | None |

Run the first four in any order, preferably sequentially. The comparison requires
all four completion markers. Here, “localized” means **isolated VGF**, and
“boundary” means an absorbing layer. Isolated gravity does not change the
periodicity of the wavefunction's kinetic FFTs: without absorption, matter can
still cross the box and reappear on the opposite side.

## Shared initial conditions

`_gravity_study.py` preserves the six scalar n=0 profiles from entry zero of the
trusted archive `profiles/profiles_const_lam_0_n_0_1.npz`. They are coherently
superposed in one component, with zero self-interaction, alpha=1, reproducible
positions and phases, and inward velocities. The conditions and profile hash
are frozen in `study.json`; changed parameters require a new directory.

| Parameter | Exploratory value |
| --- | --- |
| Box / resolution / dx | 80 / 160³ / 0.5 |
| Duration / step factor | 100 / 0.5 |
| Soliton count / minimum separation | 6 / 10 |
| Position radius / ballistic encounter time | 14 / 40 |
| Position seed / phase seed | 20261003 / 173 |
| Polynomial layer: width / strength / scheme | 8 / 1 / symmetric |
| Observation cube half-width | 22 |
| Core aperture / maximum profile radius | 4 / 20 |
| Diagnostic and plane samples / complex volumes | 401 / 101 |
| Gravity backend | auto: pyFFTW when available, otherwise NumPy |

Both absorbing cases use the same layer. Only the gravitational boundary and
layer activation vary. These exploratory values do not establish convergence,
halo formation or adequate resolution of the final core.

The default directory is `runs/gravity_boundary_study/six_solitons_v1`.
Override it with `EUSKARA_GRAVITY_STUDY`, consistently across the notebooks.
Set `EUSKARA_PROJECT_ROOT` when running outside the repository. Review `DEFAULTS`
before starting and restart the kernel after editing the helper. Nonempty case
directories are protected. Progress is displayed live and written to logs;
VGF preparation happens before the integration progress bar starts.

## Resources and saved data

Each case saves HDF5 through the public `euskara.evolve` API: mass, energy,
momentum, xy/xz/yz density planes and psi volumes for reconstructing density
and current. Absorbing cases add a removed-mass history. `study_case.json` is
written only after evolution completes successfully.

Current per-case estimates: **6.404 GiB final output and 14.088 GiB peak disk**.
Estimated working arrays occupy 0.550/0.672 GiB for periodic gravity without/with
absorption, and 10.316/10.438 GiB for VGF without/with absorption. FFT, Python and
model overhead are additional. VGF prepares its kernel on 4N and retains 2N plans.

Four completed cases use about 25.6 GiB; retaining three while consolidating the
fourth requires about 33.3 GiB before figures and videos. Leave additional margin.
Configured limits are 12 GiB output per case and 16 GiB estimated memory; they
are neither detected available memory nor exact RAM caps. Inspect each notebook's
resource estimate before running. Do not run all four cases concurrently.

## Comparison

Notebook 05 checks study identity, effective configurations, initial psi hashes
and saved times. Volumetric analyses read one volume at a time. It displays and
saves:

- Remaining and absorbed mass and their balance; energy change from each case's
  own initial value and momentum change.
- Incoming/outgoing fluxes through the observation cube and continuity residuals.
- Angular profiles and temporal averages, fixed-aperture core mass, peak density
  and peak displacement.
- Synchronized four-column videos for xy, xz and yz, using a common scale.
  HTML is displayed and exported; optional MP4 export requires ffmpeg.
- Reduced CSV and NPZ products under `comparison/`.

Absolute initial energies can differ between potentials. Absorption removes
energy and momentum without an exact ledger for those removed quantities;
only mass has such a ledger. Interior flux can mix infall, reflection and
re-entry. A fixed aperture does not follow a moving core. The notebook does
not establish stability or relaxation without convergence checks.

## Small verification run

Set `EUSKARA_GRAVITY_STUDY_SMOKE=1` and explicitly select a fresh directory using
`EUSKARA_GRAVITY_STUDY` to verify the workflow. Notebooks then use 16³, duration
0.02 and five samples. This mode retains the six initial profiles but **has
neither the resolution nor duration needed to interpret their physics**.
Do not mix these results with the default experiment. The original templates
were delivered without outputs; locally executed notebooks may retain them.

Verified on 2026-10-04 in `ciencia`: all cells of the five notebooks executed
through IPython in small-run mode, including four evolutions, analysis, figures
and three HTML videos. Initial fields and calendars matched. Verification outputs
were stored outside the repository and are not full physical experiment results.

## Independent numerical validation

Notebook 06 reads all saved volumes of the periodic and isolated cases, one at a time. It
checks momentum with an independent NumPy Fourier sum, validates normalization
with an analytic plane wave and Parseval's identity, and matches diagnostic
timestamps without interpolation. It measures mass-power and kinetic-weight
fractions where any Cartesian frequency exceeds 0.5, 2/3, 0.8 or 0.9 of its
axis Nyquist frequency. The plots compare these bands with momentum changes,
energy deviations and peak density.

Run it after notebooks 01 and 02; notebook 05 is not required. It honors
`EUSKARA_PROJECT_ROOT` and `EUSKARA_GRAVITY_STUDY`. Derived CSV, JSON and PNG
products are written only under `numerical_validation/` in the study directory.
It does not rerun evolution or alter the simulation files. Agreement checks the
saved diagnostic at volume times; spectral tails and temporal associations do
not establish aliasing, causality, or convergence.

The extended validation reconstructs each saved potential using the NumPy
backend, reusing one solver per case. The VGF preparation has the same 4N
memory requirement as evolution (approximately 10 GiB at N=160). It compares
net forces and sampled force impulses with momentum changes. Two gradients
are kept separate: periodic spectral differentiation and nonperiodic second-order
finite differences. The spectral gradient of the cropped isolated potential
wraps the box and can include a seam; it is not a free-space force estimate.
Finite differences avoid that wrap but have truncation error. Neither is an
exact momentum balance for the discrete split-step map. Force tables, comparison
figures and `force_findings.md` are saved alongside the original validation.
