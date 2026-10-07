# Changelog

## Unreleased

- Archived the ten original simulation notebooks byte for byte and prepared
  unexecuted replacements with typed configurations, explicit output rules and
  shared diagnostics. Added component-independent mass plots and guarded energy
  normalization; retained physical settings and documented missing profile input.

- Removed unused locals, an unused import and obsolete commented diagnostics;
  made NumExpr inputs and visualization re-exports explicit. Preserved legacy
  import aliases and scientific archives. Consolidated gallery placement and
  clarified English notebook navigation, historical reports and quickstart paths.

- Fixed CI inputs from Git LFS and links to local-only report exports. Added
  distribution builds, strict metadata checks, installed-archive tests, and
  bundled third-party license notices. Documented remaining release decisions.

- Added executed periodic/isolated numerical validation notebooks: independent
  momentum reconstruction, spectral-tail diagnostics, and net-force comparisons.
  Preserved completed study outputs; convergence and the cause of momentum
  drift remain unresolved and are documented explicitly.

- Added a four-case six-soliton notebook study comparing periodic/isolated VGF
  gravity with/without a common polynomial absorber, plus a comparison notebook
  with diagnostics, fluxes, radial profiles and synchronized videos. Verified
  all five notebooks on a small grid; full physical runs remain manual.

- Removed unused evolution aliases/imports and made NumExpr kinetic inputs
  explicit for static analysis. Both integration routes now report completed
  step percentages with flushed output, even without verbose logging.

- Reorganized time evolution into preparation helpers and named integrator
  inputs (`TimePlan`, `IntegratorParameters`, `EvolutionState`, `EvolutionGrids`).
  Legacy module imports remain aliases; direct integrator signatures have
  changed as described in the migration guide. Public `evolve` is unchanged.
- Centralized defaults and merging for evolution, output and diagnostics:
  partial dictionaries preserve unspecified legacy updates, while typed
  instances provide complete configurations.
- Shared diagnostics and sample writing, including the initial sample, while
  preserving PKP synchronization, absorption accounting and output lifecycle.
- Centralized complex and real FFT preparation in `evolution/fft_backend.py`.
  Reusable wave plans, periodic gravity plans and VGF preparation preserve
  normalization and buffer ownership. NumPy remains the optional-FFTW fallback.
- Absorption metadata now records the prepared gravitational boundary.

- Centralized `spectral.classify_modes`: complex oscillatory growth/decay is now
  detected independently of frequency; nonfinite modes are unreliable. Updated
  the three spectral notebooks, plot priorities, magnitude-based convergence
  filtering and documentation; cleared obsolete spectral outputs.

- Applied the selected FFT backend to VGF kernel preparation as well as
  evolution. FFTW uses a temporary ESTIMATE plan for the 4N inverse transform
  and reuses its persistent 2N forward plan for the kernel, keeping an owned
  kernel copy. Auto selection continues to fall back to NumPy.

- Consolidated periodic gravity in a single kernel extracted from the original
  Upotential implementation. Legacy calls and the modular periodic solver share
  its NumExpr operations and FFTW plan reuse, preserving legacy return values.

- Added modular self-gravity solvers and isolated Vico–Greengard–Ferrando
  quadrature, available in both evolution routes. Periodic gravity remains the
  default; resource preflight includes VGF preparation and metadata records the
  effective solver/backend. Added analytic and synchronized-output checks.

- Reviewed saved absorption studies, expanded workflow explanations and embedded
  plots regenerated from saved data without rerunning evolution. Fixed symlog
  plotting and safe reuse of an empty 3D case directory; documented analysis follow-up.

- Prepared a manual 3D absorbing-layer incidence notebook with analytical
  field/current references, return-flux histories, controls and optional refinements;
  documented the pyFFTW buffer-ownership correction and outstanding validation.

- Fixed live-field aliasing with pyFFTW inverse buffers in absorbing evolution;
  diagnostics can now reuse the FFT plans without modifying the synchronized state.
  Added comparisons with/without diagnostics and verified both FFT backends in ciencia.

- Added configurable advisory absorber width and mass-balance warnings, with
  reference-based post-run assessment that distinguishes missing measurements.
- Prepared manual convergence and warning-analysis notebooks, excluded from
  automatic smoke runs unless explicitly requested, and documented 3D incidence tests.

- Added absorbing-layer calibration notebooks for free outgoing waves and a
  self-gravitating scalar profile, with parameter sweeps, controls and saved metrics.

- Added an optional absorbing evolution route, leaving the original PKP integrator unchanged.
- Added WaveDM tanh and quintic polynomial profiles, symmetric and post-step damping,
  cumulative component mass balances, effective metadata and resource estimates.
- Added numerical and output regression tests, implementation diagrams and a
  reproducible free-packet workflow. Gravity remains periodic.

## 1.2.0rc1 — 2026-09-28

- Adapted all three didactic notebooks to real Euskera field evolution: orbital
  trajectories and measured Kepler periods, coherent/component interference,
  and Gaussian dispersion with weak-gravity analytical comparisons.
- Added boundary and numerical checks, optional orbital convergence experiments,
  and fresh-kernel CI execution of the didactic collection.
- Fixed package installation with modern setuptools by retaining the SPDX MIT
  license expression and removing its incompatible legacy classifier.
- Added resource budgets, unified output readers and reorganized the scientific
  documentation and notebook catalog.
- Removed the obsolete implementation patch and local verification artifacts.

- Added analytic spectral, kinetic, momentum and central-potential regression checks.
- Validate merged configurations and initial fields before creating run output.
- Record physical snapshot times, run metadata and optional hashed profile copies.
- Added three self-contained workflow notebooks, a fresh-kernel smoke runner and CI.

- Read Gaussian parameters by name and reject incomplete configurations.
- Store HDF5 diagnostics as named numeric datasets, preserving complex samples
  and enabled-quantity metadata; added `read_hdf5_diagnostics` and round-trip tests.

- Preserved sparse Fourier-grid axes in conserved quantities so kinetic energy
  method 2 differentiates along x, y and z correctly. Added analytic plane-wave
  checks for both kinetic methods and multiple field components.

- Replaced right-hand-side zero detection in background fitting with an
  explicit `active` field mask. Updated the background notebook pipeline and
  migration guide; added coupled-system and full augmented-ODE regression tests.

### Selective output

- Temporal rules by variable and geometry; three planes and axes for rho, psi, and phi.
- Independent diagnostic calendars, potential half-step synchronization, and preserved global indices.
- NPZ/HDF5 reading and plots with coordinates, orientation, and physical time; data_save compatibility.
- Selective output guide and notebooks, numerical tests, and a change report.

### Consolidation integration

- Integrated recoverable NPZ/HDF5 consolidation with after-success and incremental cleanup.
- Applied cleanup options to legacy and selective output, preserving original sample times during recovery.
- Fixed serialized output rules in legacy configuration, broken profile documentation links, and CI workflow-notebook LFS downloads.

## 1.1.0

- Added reproducible, lightweight smoke coverage for initial profiles, short
  Gaussian workflows, saved-data reading and basic visualisation. Heavy
  notebooks are intentionally not executed in CI.
- Added `scientific` pytest marker and small resolution-comparison tests.
  These checks validate finite results and a minimum resolution consistency;
  they are not a substitute for a production convergence study.
- Promoted the typed `EvolutionConfig`, `OutputConfig` and
  `DiagnosticsConfig` workflow API and documented the canonical imports.
- Legacy update dictionaries remain supported for migration, but new code
  should use typed configurations. No legacy directories or scientific data
  were removed.
