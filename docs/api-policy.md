# API boundaries and compatibility policy

**English** · [Español](es/api-policy.md)

Updated 21 December 2026 for `2.0.0`,
including the stage-1 radial-mass correction. The
[definition and consumer inventory](api-inventory.md) records each reviewed
function/class, implementation, package exports, static consumers and decision.
This page is the recommended boundary for usage and future cleanup.

## Levels of use

| Level | Intended use | Maintenance rule |
| --- | --- | --- |
| **Public** | Normal simulation configuration, model composition, resource planning, common reading and selected numerical quantities | Preserve the documented contract. Any incompatible correction requires a migration note and tests of the scientific meaning. |
| **Advanced** | Direct solvers, integrators, field builders, diagnostics, research analysis and plotting | Supported specialist entry points with explicit shapes, conventions and lifecycle requirements. They do not have the same isolation from internal changes as `evolve`; signature changes require migration notes. |
| **Internal** | Coordination, validation, FFT plumbing, writer scheduling and numerical helpers | Implement the package. New notebooks should use Public/Advanced entry points rather than depend on these services. Existing exported services remain accessible until an explicit migration. |
| **Deprecation candidate** | A proposed cleanup decision, independently of the current level | Not an active deprecation. Do not remove a name or emit a warning solely because this review lists it as a candidate. Record its replacement, migrate consumers and select a release before withdrawal. |

The package is a release candidate. “Public” identifies the contract to preserve;
it is not a retroactive guarantee that every earlier release accepted identical
arguments. The stage-1 correction to root/tools `massVal` is explicitly recorded
in [migration](migration.md#radial-mass-one-density-contract).

`__all__` records exported names, not their scientific maturity or stability.
Many low-level kernels are currently exported. This classification does not
remove exports, change signatures or change numerical results.

Every package now declares `__all__`; the generated
[export table](api-inventory.md#exports-by-package) counts each level by package.
See [frequency migration](migration.md#frequency-analysis) for the removed scientific exports. Eight accidental third-party names were
removed from `visualization`; [migration](migration.md#explicit-package-exports)
records the direct dependency imports to use instead.

## Recommended public surface

The 23 definitions below are the preferred general-use boundary. Root imports
are conveniences when already exported; imports through the owning namespace
make responsibility clearer. Both refer to the same objects.

| Responsibility | Preferred symbols and location | Contract to preserve |
| --- | --- | --- |
| Run a simulation | `evolution.evolve`, `evolution.EvolutionConfig` | Validate configuration, prepare the model, evolve and write selected results. `evolve` returns `None`; use readers for saved data. |
| Choose diagnostics/output | `observables.DiagnosticsConfig`, `io.OutputConfig` | Validated settings; dictionaries remain accepted by the coordinator. Instances provide all fields, partial dictionaries update supplied keys. |
| Compose initial models | `models.Models` | Ordered composition; initial models remain dictionaries mapping names to lists of parameter dictionaries. Definitions, schemas and evolution validators are centralized in `models.registry`. |
| Build coordinate grids | `core.RealGrid`, `core.KGrid` | Existing coordinate order, sparse coordinate representation and Fourier normalization. |
| Radial mass | `observables.massVal` | Integrate density without squaring it again; explicit radial representation and finite-domain limits. |
| Plan resources | `io.estimate_resources`, `io.ResourceEstimate` | Estimate selected output and working arrays without preparing 3D fields or writing a run. An estimate is not a measured RAM peak. |
| Select saved outputs | `io.SaveRule`, `io.All`, `io.Last`, `io.TimeRange`, `io.Final` | Choose geometry, variables and physical-time selection on the base calendar. Saving choices do not change integration steps. |
| Discover/read results | `io.available_outputs`, `io.read_run_parameters`, `io.read_grid`, `io.read_output`, `io.align_outputs` | Inspect actual files, select payloads before loading, retain original coordinates/indices/times and align only compatible snapshots. |
| Radial/time averages | `observables.angular_average`, `observables.temporal_average` | Complete-shell averaging and physical-time quadrature with explicit centers/windows. |
| Classify spectral modes | `spectral.classify_modes` | Explicit `exp(lambda*t)` convention, residual/tolerance masks and overlapping growth/oscillation classifications. |

All names in this table are prefixed by `euskara.`. For example:

```python
from euskara.evolution import evolve, EvolutionConfig
from euskara.io import OutputConfig, SaveRule, Final, read_output
from euskara.observables import DiagnosticsConfig, massVal
```

## Advanced surface by workflow

These are current specialist interfaces, not scheduled removals. The inventory
lists every definition in these groups and its actual consumers.

| Workflow | Entry points | Required understanding |
| --- | --- | --- |
| Construct radial backgrounds | `backgrounds.system`, `systemMultifrequency`, `systemMultFreqTot`, `MultFreq_solveG2`, `MultFreq_solveG2_vO`, `profilesFromSolut` | ODE state/parameter ordering, integration interval, radial representation and distinction between a short IVP and a converged bound state. |
| Radial solvers | `backgrounds.solvers.shooting`, `fitting`, `collocation`, `BackgroundResult` | Method-specific diagnostics, branch selection, radial units and [constraints](workflows/background-fitting.md). |
| Shooting and fitting | `backgrounds.shoot`, `freq_shoot`, `freq_shoot2`, `identify`, `identify2`, `fitting`, `algebSyst`, `MatrizDXDu` | Bracketing/events, unknown/equation masks, sensitivities, active fields and residual tolerances. |
| Extend profiles | `backgrounds.mainExt`, `extend`, `sParam`, `Asy_uProf`, `Asy_sProf`, `Asy_sProf_v2`, `extend_Met1`, `extend_Met2` | Tail assumptions, frequency and mass normalization, component structure and matching radius. |
| Spectral stability | `spectral.cheb`, `cheb2`, `chevQuant`, `backgroundOper`, `linBlock`, `circBlock`, `radBlock`, `MultMii`, `MultMij`, `multBlock`, `spectrum`, `LamJval`, `match_eigenvalues`, `mode_report`, `extract_mode`, `compare_mode_reports`, `Organize`, `Reference_row`, `Organize_row`, `sep` | Boundary elimination, block ordering, spectral scaling, eigenvalue conversion and convergence. |
| Initial field building | `models.Soli_Model`, `ell_Model`, `Gaussiana_Model`, `proca_Model`, `build_soliton`, `build_ell`, `build_proca`, `build_1d_gaussian`, `add_gaussian`, `compute_sph_harm_grid`, `compute_polarization_vec`, `solitonProf` | Array shapes, component counts, normalization, profile interpolation and composition. |
| Integration | `evolution.PKP`, `evolution.integrators.absorbing_step`, `run_evolution`, `IntegratorParameters`, `EvolutionState`, `EvolutionGrids`, `evolution.preparation.TimePlan`; direct `integrators.absorbing.evolve` is an internal route | Prepared inputs, synchronized sampling, ownership of buffers, required time plan, writer lifecycle and absorption ledger. Prefer the coordinator for complete runs. |
| Gravity | `evolution.Upotential`, `evolution.gravity.GravityGrid`, `PotentialSolver`, `build_potential_solver` | Component vs total density, potential gauge/boundary, reusable solver ownership and FFT requirements. |
| Observables | `observables.Npar`, `Energ`, `Pi`, `Conserv`, `centpotetE`, `selfinterCondensateE`, `selfinterFieldE`, `kintE`, `energEng`; direct `background_conserv_quant.Tf`, `Ff`, `EnFuncion` | Physical conventions, synchronized fields, cell volume, external/self-potential energy weights and radial measures. |
| Saved-run analysis | `io.analysis.discover_runs`, `select_run`, `iter_output`, `mass_history`; `postprocessing.radial_history`, `radial_profiles`, `core_history`, `signal_spectrum`, `probe_spectra`, `mode_sidebands`, `fit_growth`, `match_profiles`, `stability_report`, `remnant_candidates`, `identify_remnant`, `potential_offset`, `characterize_remnant`, `visualization.postprocessing.plot_remnant` | Actual stream coverage, bounded-memory reading, missing ledgers, peak following, frequency sampling and gauge conventions. Direct-module entry points are intentional. |
| Absorber assessment | `observables.AbsorptionTolerances`, `AbsorptionValidationWarning`, `assess_absorption` | Advisory thresholds, calibration geometry and distinctions between mass balance and adequate absorption. |
| Storage | `io.StoreSolution`, `data_Objgenerator`, `fdata_save`, `nameData`, `JoinFilesInOneZip`, `read_hdf5_diagnostics`; direct `save_data.JoinFilesInOneHDF5` | Formats, physical times vs counters, diagnostic schema, source snapshots and recoverable consolidation. |
| Plotting/video | `visualization.plot_output`, `Visualization`, background/spectral/simulation plotting functions and configuration helpers | Required stream geometry, figure/axes returns, global Matplotlib settings and optional video dependencies. See the inventory for individual functions. |
| Supporting utilities | `tools.dtime`, `overlap`, `overlap_check`, `progressbar`, `update_simulation_parameters`; `models.update_parameters`, `dict_type`; exported initialization kernels | Low-level behavior remains available; schema handling and kernels are candidates for a narrower future boundary after consumer review. |

No universal replacement is proposed for direct scientific methods. In particular,
`spectrum` and the radial solvers remain supported even though they require more
preparation than `evolve`. Algorithm choice cannot be inferred from a name's age.

## Internal coordination

New application code should not assemble these services independently:

- Configuration resolution and `ResolvedConfiguration`; `prepare_*` functions
  and `InitialConditions` / `PreparedGravity` / `PreparedAbsorption` /
  `PreparedOutput`. Their package re-exports support coordination and tests;
  they are not a promise that each stage is an independent user workflow.
- `SampleDiagnostics`, `compute_sample_diagnostics`, `save_sample`,
  `finalize_output`, `OutputSchedule`, `preflight`, `reserve_output` and
  `write_run_metadata`.
- `RealFFT`, `ComplexFFT`, plan-building functions, `periodic_poisson`, concrete
  gravity solver implementations and validation helpers. Use the documented
  gravity factory/protocol for an extension.
- Absorber preparation/application internals and `AbsorptionHistory`. A custom
  integrator may need them, but normal simulations configure absorption through
  `EvolutionConfig`.

The advanced integrator containers and `TimePlan` remain documented because
current direct calls require them. Class methods used as part of a documented
contract inherit that class's level; the compatibility methods below are
explicit exceptions in intended usage, not separate algorithms.

## Compatibility matrix

| Existing surface | Type and current consumers | Replacement or preferred usage | Decision / withdrawal condition |
| --- | --- | --- | --- |
| Root exports such as `PKP`, builders and Numba initialization kernels | Existing public import paths, also exposed through owning packages | Use owning namespace for responsibility; prefer `evolve` for a whole simulation | Keep Advanced exports. Do not silently make previously exported kernels private. |
| `tools.massVal` / `tools.tools.massVal` | Re-export of the canonical density integral after stage 1 | `observables.massVal` or root `massVal` | Keep harmless aliases; no duplicate formula remains. Old amplitude callers must pass density explicitly. |
| `simulation_parameters_update`, `salva_data_update`, `comp_conserv_update` | Accepted coordinator arguments; used by regression tests and archived notebooks | `evolution_config`, `output_config`, `diagnostics_config` | Keep supported. Typed instances and partial dictionaries have distinct merge behavior; migration must preserve it. |
| `model_parameters` dictionaries | Primary current model interface, not an obsolete adapter | Same dictionary API through `Models` / `evolve` | Retain. Centralized definitions preserve this dictionary interface and built-in names. |
| Config `from_legacy()` / `to_dict()` | Used in current preparation, resource planning, absorber setup and tests | Keep validated mapping conversion | Retain despite the name. A future clearer alias may be added with migration, but no removal is proposed. |
| `OutputConfig.data_save`, `rules=None`, classic writers | Active default output route; preparation selects it when rules are absent | Explicit `SaveRule` lists for new selective-output examples | Keep supported. Unifying writers requires equivalent calendars, diagnostics, formats and recovery. |
| Legacy stream names `save_rho`, `save_plane_rho`, `save_line_rho` and psi/phi variants | Normalized by `io.reading.canonical_name`; reader regressions cover them | `volume_rho`, `plane_xy_rho`, `line_x_rho` and corresponding psi/phi streams | Preserve reading aliases. Classic geometry is xy plane / x line; do not invent other orientations. |
| NPZ/HDF5 classic output, `parameters.txt`, legacy counters `t` | Common readers and visualization support existing results | Prefer stored physical `time`, `snapshot_index`, JSON metadata and selective manifest where present | Preserve supported reading. Physical-time reconstruction is allowed only for the legacy layouts covered by readers/tests. Unknown time stays unavailable. |
| HDF5 diagnostic schema 1 | Named groups/datasets consumed by `read_hdf5_diagnostics` and common readers | Keep schema-aware reader | Preserve schema 1. Arbitrary older unversioned encodings are not promised by this policy. |
| NPZ diagnostics and profiles | Numeric reads by default | Named numeric diagnostic records since 2.0.0 | Legacy objects require `trusted=True`. See [migration](migration.md#numeric-diagnostics). |
| `Upotential(obj=None)` / FFT plan pair | Direct API returns three values without prepared solver, two with `obj`; backend/solver tests exercise both | Prepared `PotentialSolver` for extensions | Keep both contracts. Do not merge return signatures silently. |
| `pyfftwOpt` flags / module `pyfftw` overrides | Backend tests force fallback through some of these; model flags also govern allocation | Configured potential backend and shared FFT service where applicable | Internal controls to simplify only after equivalent fallback/FFTW coverage. Potential backend selection does not by itself select every model/wave allocation route. |
| `Ji` diagnostic flag | Explicitly rejected when true | None implemented | Document as unsupported; do not advertise as an observable or silently interpret true as false. |
| Old direct-integrator positional lists / standalone `num_steps` | Already replaced in canonical integrators | Named containers and required `time_plan` | Already migrated; retain the migration record. |
| `fitting(remNul=...)` / nonzero `t0` | Already replaced/rejected | Explicit `active` mask / start at zero | Retain documented restrictions and regression coverage. |
| Archived notebooks | Original code and outputs, with simulation archive manifest | Current notebooks; adapt a working copy if running an archive | Retain provenance. Historical stored outputs do not establish current executability. |

## Cleanup candidates and completed removals

Consumer evidence below excludes re-exports and same-file self-use. Zero detected
cross-file references do not establish absence of downstream users. Full counts
and representative locations are in the inventory.

| Candidate | Evidence and responsibility | Proposed action | Required before removal |
| --- | --- | --- | --- |
| Exported model initialization kernels | Called locally by builders; root/models exports expose numerical details. | Consider a narrower future API; keep working exports now. | Inventory downstream uses and provide supported builders with equivalent scientific contracts. |

The supported frequency workflow records complex probes with
`DiagnosticsConfig(Frequency=True)` and analyses them with
`euskara.postprocessing.signal_spectrum`. The
[migration guide](migration.md#frequency-analysis) explains the sign convention,
the dictionary result and the removal of the earlier estimators.

## Cleanup review and priority

The unused nearest-value helper and old multiprocessing ZIP route have been
removed. See [migration](migration.md#archive-consolidation) for the canonical
archive writer and [nearest-value recipe](migration.md#nearest-sampled-value).
[Storage tests](../tests/test_save_data.py) cover payload preservation, member
names, duplicate rejection, source cleanup and recovery after failures. They
use temporary fixtures and do not modify scientific results.

VGF and the absorber workflows now use canonical imports. Four obsolete module
paths and the dispatcher's old module attributes have been removed; see
[import migration](migration.md#evolution-integrator-imports).
Configuration adapters, old output readers and exported
initialization kernels remain supported. Completed plotting and parameter-reader
cleanup is recorded in
[migration](migration.md#run-parameters). The remaining candidates have
no assigned removal version or deprecation warning.

## Audit closure and remaining work

The local documentation, contracts and compatibility audit is closed as of
9 October 2026 for the working `1.2.0rc1` tree. The
[dated closure report](reports/documentation-code-audit-2026-10-07.md#cierre-final-y-pendientes--9-de-octubre-de-2026)
records completed changes, evidence and scope limits; earlier report sections
preserve the original findings and intermediate test counts.

| Area | Completed outcome |
| --- | --- |
| Scientific contracts | One density-based radial mass integral, working trapezoidal integration, reconciled phase/normalization conventions and analytic checks. |
| Understanding and extension | Three executable pipeline walkthroughs, function/array contracts, a central model-definition registry and extension recipes. |
| Documentation | Connected English/Spanish current guides and mathematical manuals, versioned TeX sources, reproducible PDF build instructions and drift checks. |
| Cleanup | Reviewed unused helpers and module aliases removed with migrations; explicit package exports; shared model allocation, radial shape checks and grid construction. Thread setup retains its existing order. |
| Validation | Both FFT environments checked, warning contracts explicit and research notebook outputs preserved. Detailed counts belong to the dated report. |

The [compatibility matrix](#compatibility-matrix) remains in force: configuration
adapters, classic output, historical readers and advanced
scientific kernels are supported. No further removal is scheduled. An absence
of static consumers is not evidence that downstream code can be broken safely.

Remaining work is separate from closing this audit: physical convergence and
momentum-drift investigation for research runs; downstream migration assessment
before any new API withdrawal; and the author/version/publication decisions in
[release preparation](releasing.md). Remote CI and publishing are not certified
by the local checks. Mathematical reconciliation covers the documented implemented
sectors, not every derivation or arbitrary physical model. Ongoing changes must
keep both guide editions, numerical contracts and relevant tests synchronized.

## Rules for changes and maintenance

For a numerical correction, record the quantity, old/new behavior, consumers and
analytic checks. For deprecation, first record a complete replacement and its
limitations, add an actionable warning where appropriate, migrate maintained
examples/tests, and choose a release for removal. Import compatibility, argument
compatibility and file-reading compatibility have separate withdrawal decisions.
Completed changes are recorded in the migration guide; proposed future
withdrawals remain unscheduled.

Methods with no detected current consumers can still be scientifically useful.
Do not remove a solver or change a physical convention based on a static count.
Preserve readable scientific data independently of whether old writers remain.

Maintain the inventory with:

```bash
python scripts/audit_api_surface.py
python scripts/audit_api_surface.py --check
python scripts/check_markdown_links.py
```

The first command regenerates the snapshot; `--check` compares without writing.
Update the editorial classifications in that script when the reviewed API
boundary changes, and update this policy in the same change. The inventory is
an index of definitions and consumer evidence; the [API guide](api.md) remains
responsible for usage and the [migration guide](migration.md) for existing users.
