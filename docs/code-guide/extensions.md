# Extending a pipeline

**English** · [Español](../es/code-guide/extensions.md)

[Code guide](index.md) · [Development checks](../development.md)

Start at the narrowest stage that owns the new behavior. A new measurement
usually belongs in analysis/observables; a different initial field belongs in
models. A new physical evolution term may require changes to stepping and its
energy diagnostics, rather than a model builder alone.

Initial models now share one definition registry. Diagnostics, storage and
resource estimates still have their own supported-name lists. The integration
steps below describe the current code; a new initial-condition model does not
automatically introduce a new observable, evolution term or storage format.

## Add an initial model

1. Implement the model in `euskara/models/`, following the
   [Gaussian model](../../euskara/models/gaussiana_model.py) for analytic fields
   or the [soliton model](../../euskara/models/soliton_model.py) for sampled profiles.
   Its constructor receives the aggregated dictionary created by
   `update_parameters`, not the original list of contribution dictionaries.
   Every parameter value in that aggregated dictionary is a list across contributions.
2. Implement `apply(field_components, parameters_simulation, grid_data=None,
   psi=None) -> (grid_data, psi, rho_i)`. When both optional inputs are absent,
   build the cell-centered grid and allocate the wave. When both are supplied,
   reuse their coordinates and add the new contribution to the existing wave.
   Reject supplying only one. Return density from the complete updated wave,
   including interference within a component. See [array contracts](evolution.md).
3. Add one `ModelDefinition` to `MODEL_DEFINITIONS` in
   [registry.py](../../euskara/models/registry.py), with its constructor,
   `parameter_types`, `validate_configuration` and, when appropriate,
   `required_parameters` and `validate_evolution`. Use a lowercase canonical name.
   `Models`, `dict_type` and evolution validation consult this definition;
   no model-name branches need to be added to those consumers.
4. The configuration validator receives `(config, components, prefix)`, where
   `config` is one original contribution dictionary. Check finite values, shapes,
   component restrictions and scientific constraints; raise a descriptive error
   before any field allocation. `parameter_types` controls accepted keys/types
   during aggregation. `required_parameters` checks completeness during
   `Models` construction, before the component count is known. Existing radial
   constructors retain their historical partial-configuration acceptance at
   construction; `evolve` performs full validation before allocation. Direct
   `Models.call_model` still relies on the builder's checks; call
   `validate_models` when using that specialist route with external inputs.
5. `validate_evolution(settings)`, if supplied, receives the resolved evolution
   dictionary. Put model-dependent run restrictions here, such as requiring
   `Plim < rmax` when radial overlap handling is enabled. A new analytic model
   does not inherit radial-profile requirements merely from having a new name.
6. Verify an isolated contribution and composition with an existing model.
   Check component counts, density identity, finite values, reuse of the grid,
   invalid inputs before output allocation, and one short saved run. Use
   [Gaussian configuration tests](../../tests/test_gaussian_configuration.py)
   and [scientific workflow tests](../../tests/test_scientific_workflows.py)
   as examples of consumer behavior to protect. The
   [registry tests](../../tests/test_model_registry.py) demonstrate a new analytic
   model, composition in both orders, its own validators and an end-to-end run.

`ModelDefinition` and `MODEL_DEFINITIONS` are advanced exports from
`euskara.models`. The supported development recipe is to add a source definition
and restart/reimport the package, not to hot-swap models during a running
simulation. The legacy `models.models.MODEL_REGISTRY` constructor dictionary is
derived at import; it preserves constructor overrides for known names but is
not an independent place to register a complete model. `dict_type` returns a
fresh dictionary so callers cannot accidentally mutate the central schema.

An additive perturbation model changes the initial condition only. A new
nonlinear interaction must also define its time update and observables.

### Shared allocation and radial shape checks

The four built-in model classes delegate zero-field allocation to
[internal initialization helpers](../../euskara/models/_initialization.py).
Their `initialize_wavefunction` methods retain backend selection: NumPy allocates
ordinary arrays and pyFFTW allocates aligned arrays. A scratch field has shape
`(N,N,N)`; a field with C components has shape `(C,N,N,N)`. Each call owns a fresh
zero-filled `complex128` buffer. A custom model can implement the same contract
without inheriting a base class or importing these internal helpers.

The three radial classes also share contribution-vector length checks. These
checks accept partial mappings in direct calls; they do not replace the registry's
complete configuration and scientific validators. Model-specific angular,
polarization and overlap restrictions stay with their owning implementations.
[Allocation tests](../../tests/test_model_initialization.py) protect backend
fallback, alignment, independent buffers and the direct shape-error contract.

### Grid reuse and thread configuration

For a new field, all four built-in models use the same internal
`create_grid_and_wavefunction` helper: `RealGrid` creates cell-centered sparse
coordinates and the full radius array, then the owning model allocates the
component wave. The caller keeps responsibility for simulation-setting defaults
and required keys. This helper does not select a backend or configure threads.

When composing models, `apply` must reuse both `grid_data` and `psi`; supplying
only one raises before allocation or thread changes. Reuse may still allocate
a radial scratch buffer. Contributions are added to the existing wave and density
is recalculated from the combined amplitude, including interference.
[Grid contract tests](../../tests/test_model_initialization.py) check coordinates,
object reuse, no replacement component allocation, unchanged grid arrays and
combined density for all four models.

Thread configuration retains its existing call order. Gaussian `apply` sets
NumExpr and Numba before grid/field construction, using a default of one thread.
Radial addition methods set Numba before their kernels; radial `apply` sets
NumExpr after addition, before the final density calculation. These setters
change library thread state and do not restore it. Moving all setters into grid
preparation would change direct-call behavior, so thread setup stays with the
owning methods. A new model should state its threading behavior explicitly.

### Numba input boundary

The sampled-profile builders (`build_soliton`, `build_ell`, `build_proca`)
accept Python sequences or NumPy arrays for the center and radial profile.
They use `np.asarray` before calling Numba, preserving existing array dtypes
and avoiding deprecated reflected-list compilation. Follow this boundary when
adding a compiled model: prepare arrays in the Python builder, outside the
parallel loops. The advanced kernels themselves expect NumPy arrays for these
inputs; their signatures and numerical formulas are unchanged.

The [input-boundary tests](../../tests/test_model_kernel_inputs.py) check lists
and arrays against an analytic field with a cutoff, scaling, velocity and phase,
and treat Numba's pending-deprecation warnings as errors.

## Add an observable or diagnostic

For a quantity calculated from saved data, first implement a pure function in
`euskara/observables/` or the analysis layer. Specify axes, units, output shape,
required coordinates and whether the quantity consumes amplitude or density.
Expose it at the intended [API level](../api-policy.md), and show a saved-run
example. This route needs no change to integration or storage formats.

For a quantity recorded during evolution, also connect these consumers:

| Consumer | Required change |
| --- | --- |
| [DiagnosticsConfig](../../euskara/observables/config.py) | Add and validate the enable flag; preserve old defaults. |
| [Conserv](../../euskara/observables/simulation_conserv_quant.py) | Add the calculation and its evaluation context; document numeric shape and component order. |
| [compute_sample_diagnostics](../../euskara/evolution/diagnostics.py) | Preserve ordered classic values and named scheduled values. Use current synchronized arrays and the prepared FFT plans. |
| [SaveRule](../../euskara/io/schedule.py), [OutputSchedule](../../euskara/io/selected_output.py) | Extend diagnostic allowlists and selection flags; a rule must also have its diagnostic enabled. |
| [save_data.py](../../euskara/io/save_data.py) | Extend accepted diagnostic names and `_diagnostic_datasets` numeric encoding for NPZ/HDF5. |
| [reading.py](../../euskara/io/reading.py) | Map the diagnostic to stable numeric dataset names; keep historical readers working. |
| [planning.py](../../euskara/io/planning.py) | Account for saved bytes per diagnostic sample and any additional work arrays. |

Verify the initial sample and evolved samples, classic and selective output,
NPZ and HDF5, disabled behavior, and selective diagnostic cadence. Check an
independent analytic case rather than repeating the formula in a test.
`Ji` currently rejects `True` because it is unimplemented; the existence of
that configuration field is not evidence of a working diagnostic.

## Add an output or geometry

For existing fields, prefer a `SaveRule` to new writer code: `volume`, `plane`
and `line` already support `rho`, `psi` and `phi`, temporal selections and all
Cartesian plane/line orientations. See [selective output](../selective-output.md).

A new derived stored field requires validation in `SaveRule`, field selection
in `OutputSchedule.save`, metadata describing axes and fixed coordinates, byte
estimates and reader support. A new geometry also requires its slicing and
coordinate semantics. A new file format requires writer lifecycle, consolidation,
failure recovery and reader dispatch changes; adding the format string to
`OutputConfig` alone is insufficient. Preserve sample indices and physical time.
Test one round trip with known coordinates/values and one interrupted-write
recovery case. Historical outputs should remain readable independently of
whether an old writer is eventually retired.

## Add a gravity solver or stepping method

A gravity solver follows [PotentialSolver](../../euskara/evolution/gravity/base.py):
`solve(rho)` consumes total real density `(N,N,N)` and returns an owned float64
potential of the same shape, solving `laplacian(phi)=4*pi*rho`. Instances reuse
preparation and FFT plans but are not thread safe. External potentials are added
by `Upotential`, not folded into the self-gravity solver.

Register a boundary/method pair in
[gravity/factory.py](../../euskara/evolution/gravity/factory.py), define `auto`
selection if applicable, and review configuration validation, resource estimates
and provenance. Test against an independent reference with the same boundary
condition and test both integration routes. Use the
[gravity tests](../../tests/test_gravity_solvers.py) as the reference contract.

A stepping method belongs under `evolution/integrators/`. Follow the dispatcher
inputs (`EvolutionState`, `EvolutionGrids`, `IntegratorParameters`, `TimePlan`,
prepared solver and writers) and explicitly add selection/validation for the new
method; the current dispatcher only selects by absorption. Preserve complete
state synchronization before diagnostics, physical sample times, finalization
on success and recovery on failure. Validate the phase sign with a plane wave
and constant potential, then test the expected convergence order. See
[phase tests](../../tests/test_evolution_phase_convention.py).

## Extend radial or spectral equations

For a new background system, define its state ordering, regular-origin limits,
central parameters and boundary residuals first. Add compatible events, shooting
updates and, if used, sensitivity equations for fitting. The existing profile
sampler calls `systemMultifrequency` directly; it is not a generic arbitrary-RHS
adapter. A new equation may need its own sampler or a deliberately designed
generalization. Keep reduced/physical amplitude conventions explicit.

For a spectral polarization, add its block construction in
[blocks.py](../../euskara/spectral/blocks.py), the validation, builder selection,
`extras` arguments and placement pattern in
[eigensolver.py](../../euskara/spectral/eigensolver.py). The current assembly
assumes three pairs of sectors and a `6*(N-1)` matrix. A different number of
fields/sectors requires changing that assembly contract, not only adding a name.
Verify block dimensions, an independently solvable limit, aligned eigenvectors
and residuals, and resolution/domain convergence for physical conclusions.

## Finish the integration

Document the new input/return contract and a minimal consumer example. Update
the walkthrough that calls it, choose exports according to the API policy, and
regenerate both references:

```bash
python scripts/generate_package_map.py
python scripts/audit_api_surface.py
python scripts/generate_package_map.py --check
python scripts/audit_api_surface.py --check
python scripts/check_markdown_links.py
python scripts/run_code_guide.py
```

Run the focused tests for the changed stage, then the required project checks.
Changes to numerical meaning or saved schemas also need migration notes.
Compatibility candidates remain available until their users are migrated;
consult the inventory before removing an old name.

## Worked extension tutorials

- [Initial model](tutorials/new-model.md).
- [Time integrator](tutorials/new-integrator.md).
- [Gravitational boundary](tutorials/new-gravity-boundary.md).
- [Absorbing profile](tutorials/new-absorber-profile.md).
