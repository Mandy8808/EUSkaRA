# Changelog

## 2.0.0 — 2026-12-30

[Software DOI](https://doi.org/10.5281/zenodo.25809677) · [Release files](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0) · [Migration from 1.x](docs/migration.md)

- Publish the bilingual [website](https://mandy8808.github.io/EUSkaRA/) and
  [simulation gallery](https://mandy8808.github.io/EUSkaRA/gallery.html) with the
  six-soliton evolution, nine historical previews and seven new renderings.
  The gallery links each rendering to its source material.

- Bundle the active notebooks and six reference profiles in ordinary Git.
  Archive the [campaigns](https://doi.org/10.5281/zenodo.25796655), [original videos](https://doi.org/10.5281/zenodo.25803911)
  and [notebooks with original outputs](https://doi.org/10.5281/zenodo.25804041) in Zenodo.
  Restore the 12 legacy notebooks with `python scripts/fetch_data.py archive`.
  Keep historical files locally before updating an older clone. See the [upgrade notes](docs/archive.md#upgrade).
- Restore a [single historical campaign](docs/archive.md) from a local ZIP or a
  versioned Zenodo record with SHA-256 verification before installing data.
  Retain modified local inputs and reject unexpected ZIP names.
- Add a bilingual catalogue, nine streamable video previews, and a worked
  example of the complex field spectrum in both PDF manuals.

- Add a [complete Proca experiment](notebooks/workflows/00_complete_scientific_workflow.ipynb)
  and its selective `workflow` download. Section 9 of the
  [English and Spanish manuals](references/README.md) compares the computed
  density spectrum with a longitudinal mode and follows the particle budget.

- Use one [comparison interval](docs/analysis.md#comparing-runs-at-shared-times)
  for mass, energy, momentum and corrected mass balance. Make multi-run radial
  averages opt-in. Preserve numeric inventory columns and group each remnant
  analysis under the same run directory as the other five notebooks.

- Add [selective downloads](docs/installation.md#notebook-and-reference-data)
  for archived notebooks and individual historical campaigns. Identify pending
  downloads before opening arrays and keep usable streams in partial runs.
  Local tests report pending inputs as skips. CI requires their contents.

- Record the imported EUSkaRA version in [run metadata](docs/simulations.md#run-provenance-and-optional-profile-copies).
  Verify the source checkout before recording Git metadata. An installed package
  inside another repository no longer inherits that repository's commit.

- Catalogue the ten [historical campaigns](runs/README.md) in place. Name new
  [simulation cases](docs/simulations.md#campaign-labels) by initial state and
  support optional variants. Show physical labels and grid sizes in the six
  [analysis inventories](docs/analysis.md#campaign-inventory).

- Connect single-frequency Proca equilibria to [linear, circular and radial spectra](docs/spectral-stability/index.md#proca-background)
  through `ProcaBackground`. Keep the individual operators and `LamJval` available.
  Compare both workflows and [vary the spin coupling at fixed circular background](notebooks/spectral/proca_circular.ipynb).

- Connect multifrequency Proca [backgrounds and spectra](docs/spectral-stability/index.md#multifrequency-background)
  with `MultifrequencyBackground`. Empty components retain the common
  gravitational potential and default to zero reference energy. Update the
  two-field collection and the [migration notes](docs/migration.md#spectral-diagnostics).
  Check bound frequencies, radial eigenvectors and the occupied growth rate.

- Restrict remnant polarization to Cartesian vectors. Read the stored
  rotation law or the model, including scalar ℓ = 1 multiplets. Undeclared
  triplets retain their profiles and probes without a polarization label.
  See the [worked example](notebooks/workflows/remnant_characterization.ipynb).

- Classify modes using the scaled residual only. Reports retain both
  `absolute_residual` and `scaled_residual`. The automatic oscillation threshold
  follows the free multiplet normalization. Grid comparisons include whole
  pairs, quartets and degenerate copies. See [migration](docs/migration.md#spectral-diagnostics).

- Interpolate signed radial amplitudes linearly in the soliton, Proca and
  ℓ-boson initializers. Select `radial_interpolation="left"` with the original
  input tables to reproduce earlier sampling. Short tables now fail before
  allocation unless `radial_extrapolation="zero"` explicitly truncates them.
  See the [migration guide](docs/migration.md#initializing-3d-fields-from-earlier-tables)
  and [radial sampling notebook](notebooks/backgrounds/08_radial_initialization.ipynb).

- Solve [free scalar ℓ-boson backgrounds](docs/workflows/background-fitting.md#ell-boson-backgrounds)
  by shooting, Newton fitting or collocation. Reuse each solution at natural
  scale, at the AGS normalization or at a prescribed total particle number.
  Add signed Coulomb tails, numeric profile exchange and two executable examples.

- Compute [even and odd perturbations of free ℓ-boson stars](docs/spectral-stability/index.md#ell-boson-spectrum)
  for any nonnegative ℓ and J. Reuse spectral operators, residuals, mode
  reports and eigenvector extraction. Two executable examples cover channel
  weights, the 60 entries in Tables 1 and 2 of arXiv:2310.18405 and an
  independent finite-difference check of odd frequencies.

- Add [orbital, spin and total angular momentum](docs/temporal-evolution/index.md#angular-momentum).
  `DiagnosticsConfig(Ji=True)` records all three vectors in classic or selective
  NPZ and HDF5 output. The model and component count determine the default
  representation. Generic scalar triplets can select `field_representation="scalar"`.
  Include [five executable examples](notebooks/angular_momentum_study/README.md)
  and the [boosted linear momentum study](notebooks/momentum_study/README.md).

- Extend [Visualization](docs/visualization.md#scientific-videos) with slice,
  component profile, volume, split and slice-to-volume movies. Polarization
  arrows are now opt-in. Use `plot2D="polarization"` with the original
  `video` method or `polarization=True` with `movie` for a Cartesian field.
  The viewer shares the NPZ and HDF5 reader with `read_output`.

- Add [multiple spectral peaks and a density spectrogram](docs/analysis.md#multiple-peaks-and-a-density-spectrogram)
  to the frequency notebook. The remnant report now distinguishes density-only
  candidates from fits supported by component profiles and signed frequencies.
  The [Fig. 6 example](notebooks/workflows/remnant_characterization.ipynb)
  demonstrates optional fraction refinement and a common potential shift.

- Validate [core and halo diagnostics](docs/analysis.md#core-validation)
  with direct Cartesian sums and comparisons across time windows. Estimate
  relaxation from both maxima and minima to suppress spurious growth or
  decay from phase-dependent detrending. The new `relaxation_r2` and
  `relaxation_extrema` fields describe accepted fits.

- Add [remnant characterization](docs/analysis.md#remnant-characterization)
  with four aperture choices, component budgets, windowed diagnostics, a
  multifrequency fraction scan, common potential correction and CSV/PNG reports.

- **Breaking import change.** Import saved-run measurements from
  `euskara.postprocessing`. The two forwarding modules under
  `euskara.observables` have been removed. See the [migration guide](docs/migration.md#saved-run-imports).
- Add [radial profiles](docs/radial-averages.md#saved-run-profiles) with a shared
  centre for all components, angular and temporal scatter, enclosed particle
  numbers, RMS and particle-fraction radii. Reuse a reduction in `core_history`.

- Include [Nyquist](docs/analysis.md#nyquist-and-sampling) once in even-length
  density spectra. `signal_spectrum` now returns `N // 2` nonzero frequency
  bins for real data. The signed complex convention is unchanged.
- Add [mode reports and eigenvector extraction](docs/spectral-stability/index.md#mode-components-and-eigenvectors)
  for all four polarizations. The Proca notebooks separate near-zero modes,
  compare sectors independently and plot the radial coefficients of a selected mode.
- Add [one-to-one eigenvalue matching](docs/spectral-stability/index.md#matching-eigenvalues-across-runs)
  in `euskara.spectral.match_eigenvalues`. Fix `Organize` losing or duplicating
  nearby modes. The three Proca notebooks use the same assignment for convergence
  and for tracking growing candidates with their residuals in each angular sector.

- Add [postprocessing](docs/analysis.md#postprocessing) for fixed-probe spectra,
  amplitude growth, linear sidebands, core and halo mass, and template fits.
- Use `import euskara` and the `EUSKARA_` environment prefix. This release
  removes the former package name and the three legacy frequency estimators.
- Write named numeric NPZ diagnostic records. Historical object arrays now
  require explicit `trusted=True` in `read_output` and `Visualization.loadData`.
  See [reading old diagnostics](docs/migration.md#numeric-diagnostics).
- Run `python -m euskara.quickstart runs/example` after installation to generate
  and check a density figure without downloading research data.
- Record software authors and distinguish the original MIT code from the
  bundled BSD-3-Clause portions of PyUltraLight.

- Removed `main_frequency`, `frequMet1` and `frequMet2`, including the
  `euskara.observables.frequency` module and package exports. Use
  `euskara.postprocessing.signal_spectrum` on each complex probe with
  `complex_phase=True`. The signed FFT convention has changed for consumers
  of the old estimators. `Frequency=True` still records the original samples.
  See [migration](docs/migration.md#frequency-analysis).

- Added `BackgroundResult.to_profile`, `export_profile` and `backgrounds.load_profile`
  for physical radial amplitudes, unit conversion and checked tail matching.
  Corrected the local decay estimate for the radial spacing. Smooth matching
  uses Tricomi’s function for the decaying solution in the exterior potential.
  See the [matching example](notebooks/backgrounds/05_asymptotic_matching.ipynb).
- Corrected the radial archive name in the simulation templates. Added a
  three-frequency example with occupied node counts (0, 1, 2) and the fixed-mass
  example. Regenerated the four [reference collections](profiles/README.md)
  under the same filenames. Preserve old inputs for exact reproduction.

- Added `backgrounds.solvers` with event-based shooting, damped sensitivity
  fitting and collocation with amplitude, particle-number or mixed constraints.
  [Worked examples](docs/workflows/background-fitting.md) include a two-field branch.
- Fixed active-field event indexing (R1). Fitting and profile sampling now reject
  truncated integration (R2). Newton exhaustion raises instead of returning
  unchecked central data. Callers should catch failures and review tolerances.

- Renamed the project to **EUSkaRA**. This is a breaking change. Reinstall
  the package, use `import euskara` and update environment variables to the
  `EUSKARA_` prefix. See the [migration guide](docs/migration.md).

## 1.2.0rc2 — 2026-10-10 (prepared; not published)

- Extended source-generated reference with 21 curated scientific and extension
  entries, preserving inventory stability levels, bilingual pipeline/tutorial
  links and explicit unresolved R1/R2 limitations. Completed radial-functional,
  shooting, gravity and integrator contracts without changing numerical code.

- Declared NumPy >=1.26.1 and SciPy >=1.15, required by the ell-model
  spherical-harmonic API and NumPy 2 reference-profile pickle compatibility.
  Added a Python 3.10 CI job exercising these exact
  lower bounds with and without optional pyFFTW.
- Synchronized package and citation versions and added release consistency
  checks. Citation authors remain pending at the maintainer's request.
- This candidate retains the background-solver failures R1/R2 documented in
  `docs/reports/repository-package-audit-2026-10-10.md`; they must be resolved
  before a final release. Preparation does not create a tag or publish artifacts.

- Added source-generated API reference pages for all 23 audited public entries,
  with bilingual navigation, real signatures, dataclass fields, public methods
  and implementation links. Expanded configuration docstrings; numerical behavior
  is unchanged and website generation does not import the numerical package.

- Added four executable bilingual extension tutorials for initial models, reference
  time integration, gravitational boundaries and absorbing profiles. Linked them
  into website navigation and extended guide execution/CI to validate both editions.

- Added a visual bilingual home page using the existing simulation montage and
  three lightweight, documented frames from historical videos, with links to
  the original exports and prominent entry points for use and extension.

- Added a bilingual Sphinx/MyST website preview from the existing Markdown guides,
  with search, diagrams, PDF downloads, strict link validation and Read the Docs
  build configuration. Publication requires connecting the repository to an account.

- Fetch collision and momentum research notebooks explicitly from Git LFS in CI
  so their static validation reads notebook content rather than pointer files.

- Closed the local documentation/code audit with a dated status and remaining-work
  record, linked from both guide editions and the report index. Distinguished
  resolved initial findings from retained compatibility, research limitations and
  release decisions; preserved the chronological audit evidence.

- Shared cell-centered grid and initial-wave construction across the four built-in
  models. Preserved model-local allocation/backend selection, reuse of supplied
  grids/waves and existing thread-configuration order. Added twelve grid/reuse
  contract cases and bilingual guidance explaining why thread setup stays local.

- Made storage-policy and halo-analysis warnings explicit test contracts, checking
  full messages, categories, counts and no-warning cases. Added a centered-peak
  halo case and bilingual guidance for treating uncaught warnings as errors.
  Closed three CSV readers in absorption tests exposed by strict ResourceWarning
  checks. Preserved production notices and scientific/storage behavior.

- Shared zero-field allocation across all four initial models and contribution
  shape checks across the three radial models through internal helpers. Kept
  model methods, local backend flags, partial direct validation and numerical
  kernels intact. Added allocation/backend regression coverage and bilingual
  extension guidance without introducing a model class hierarchy.

- Prepared centers and sampled radial profiles as NumPy arrays at the soliton,
  ell-boson and Proca builder boundaries, avoiding Numba reflected-list warnings
  while preserving sequence inputs, kernel signatures and numerical formulas.
  Added six analytic regression cases and bilingual extension guidance.

- Made all package exports explicit, replacing wildcard imports in backgrounds
  and visualization. Preserved scientific exports and all 89 root names; removed
  eight accidentally exposed plotting-dependency names from visualization.
  Added per-package Public/Advanced/Internal counts, bilingual import guidance
  and checks for wildcard boundaries, unique exports and dependency leakage.

- Removed four obsolete evolution/FFT module aliases and the dispatcher's two
  old module attributes. Migrated three workflow notebooks to canonical absorber
  imports, preserving their outputs and metadata. Removed four alias-identity
  test cases; kept integrator behavior, backend coverage and public entry points.
  Documented the import-path break and replacements in both languages.

- Removed the unused nearest-value helper and old multiprocessing ZIP writer
  with its in-memory extractor and compatibility tests. Documented NumPy
  nearest-sample selection and canonical archive consolidation in both languages.
  Kept payload/name checks in storage tests and historical archive readers.

- Removed unused single-parameter text helpers and their root/tools exports,
  compatibility tests and obsolete documentation. Use `read_run_parameters`
  with a run directory and select keys from its mapping. Preserved direct
  coverage of text literals, missing keys and JSON precedence in reader tests.
  Historical text metadata remains supported.

- Removed the unused legacy 2D plotting implementation, its two compatibility
  test cases and documentation references. Use `imagshow2D`; the main axis is
  returned as `axes[0]`. Regenerated the API inventory and package map.

- Closed the two research-notebook test failures while preserving saved results:
  static checks now compile code and reject saved errors. Added legacy contract
  checks for ZIP member names, parameter parsing and nearest
  values, plus shared FFT alias state. VGF and absorber backend tests now use
  canonical imports; existing compatibility paths and readers remain available.
  Recorded a prioritized cleanup plan in both API-policy editions.

- Added 35 connected English/Spanish guide pairs, including the three
  pipelines and extension instructions, and an English mathematical manual.
  Added language navigation, checks for links, section anchors, reachability,
  matching executable examples and manual equations, plus eight navigation
  tests. Both languages' six pipeline examples run with NumPy and pyFFTW.
  Historical reports and specialized studies retain their original language.

- Added a Spanish theoretical/mathematical manual, with equation-to-function
  mapping and explicit background/evolution normalization conversion. Added
  20 coefficient and mass-conversion checks, rebuilt both versioned PDFs and
  corrected quadrature, Fourier and propagator errata in the original SP text.
  Added a reproducible TeX build with isolated auxiliary files and documented
  the separation between practical Markdown guides and mathematical PDFs.

- Centralized initial-model constructors, schemas and validation in
  `ModelDefinition`/`MODEL_DEFINITIONS`; new models no longer require name
  branches in evolution validation. Kept `dict_type` and the compatibility
  constructor map. Removed only the shadowed duplicate ZIP consolidator body,
  preserving the remaining legacy callable and historical readers.

- Added a code guide covering background, spectral and evolution pipelines,
  array/return contracts, executable examples and current extension points.
  Corrected profile-return and real-FFT documentation and documented evolve.
  Package-map checks now detect stale documentation without rewriting it.

- Defined Public, Advanced and Internal API boundaries and a compatibility
  matrix, with explicit future cleanup candidates and no new removals or
  deprecation warnings. Added a source-based definition/export/consumer
  inventory and a reproducible checker with focused validation of re-exports,
  notebook imports across cells and shadowed definitions.

- Corrected radial mass to a single density-input implementation across all
  public imports; removed the root/tools amplitude-squaring implementation.
  Updated current simulation notebooks to pass squared amplitudes explicitly.
  This changes the old root/tools contract; see the radial-mass migration note.
  Replaced removed NumPy trapezoidal integration with SciPy, validated methods
  and input samples, and added analytic radial-mass and evolution-phase tests.
- Corrected the time-derivative sign in the dimensionless theoretical source
  to match the unchanged numerical integrators; the PDF export now includes
  the correction.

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

- Adapted all three didactic notebooks to real EUSkaRA field evolution: orbital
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
