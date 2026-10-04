# Migration and compatibility

This release does **not** migrate the model API. `model_parameters` continues
to be a dictionary mapping existing model names to lists of model-specific
parameter dictionaries:

```python
model_parameters = {"gaussian_function": [{...}]}
```

Keep existing calls using `simulation_parameters_update`,
`salva_data_update` and `comp_conserv_update`; they remain supported.

Typed configuration is intentionally limited to:

- `EvolutionConfig` for numerical evolution settings;
- `OutputConfig` for output location and cadence;
- `DiagnosticsConfig` for conserved quantities and analyses.

These objects may be passed alongside dictionary model parameters. When both
legacy mappings and typed settings are supplied, explicit typed settings win
on overlapping evolution/output/diagnostic keys. No model names or numerical
algorithms changed. See [API](api.md) and [simulations](simulations.md).

For evolution settings, defaults come from `EvolutionConfig`. Legacy
`simulation_parameters_update` values are applied first, then an
`evolution_config` dictionary updates only its supplied keys. For example,
`simulation_parameters_update={"resol": 256}` together with
`evolution_config={"num_threads": 4}` preserves both changes. An
`EvolutionConfig` instance supplies a complete configuration, including its
defaults, and takes priority over legacy values. The merged settings are
validated before numerical preparation. Output settings follow the same order: `OutputConfig` defaults, then
`salva_data_update`, then `output_config`, followed by validation. An
`output_config` dictionary updates only supplied keys; an `OutputConfig`
instance supplies all settings. An explicit `data_save` dictionary replaces
that selection as a whole rather than enabling omitted default outputs.
If `data_save` is omitted, the earlier selection is retained. `OutputConfig`
instances retain their existing constructor behavior of completing `data_save`
with defaults. Output rules continue to use the validated `OutputConfig`.
Diagnostics follow the same order: `DiagnosticsConfig` defaults, then
`comp_conserv_update`, then `diagnostics_config`, followed by validation.
A dictionary updates only supplied diagnostic flags; a `DiagnosticsConfig`
instance supplies all flags. Unknown keys, nonboolean values and unsupported
`Ji=True` are rejected before output preparation.

## Evolution integrator imports

Integrator implementations now live together under `euskera.evolution.integrators`.
The public `euskera.evolve`, `euskera.PKP`, and `euskera.Upotential` calls remain
available. For direct module imports, use:

| Existing import | Canonical import |
| --- | --- |
| `euskera.evolution.evolut_routines` | `euskera.evolution.integrators.pkp` |
| `euskera.evolution.absorbing_evolution` | `euskera.evolution.integrators.absorbing` |
| `euskera.evolution.dispatcher` | `euskera.evolution.integrators.dispatcher` |

The existing paths remain aliases to the same module objects, including their
backend state. They do not contain separate implementations. The integration
algorithms are preserved.

The redundant standalone `num_steps` argument has been removed from `PKP`,
`integrators.absorbing.evolve` and `run_evolution`, including their old module
aliases. Direct callers must omit the argument between `distDat` and `obj`;
temporal values now come from a required keyword argument `time_plan`.
Direct callers of `PKP`, `integrators.absorbing.evolve` and `run_evolution`
should supply `TimePlan(dt=ht, num_steps=num_steps, save_every=its_per_save)`
from `euskera.evolution.preparation`. The old `param` sequence is replaced by `params`, an `IntegratorParameters`
instance imported from `euskera.evolution.integrators`:

```python
params = IntegratorParameters(
    opening_half_kick=halfstepornot,
    num_threads=num_threads,
    cmass=cmass,
    resol=resol,
    lambda_value=lambda_value,
    sample_positions=max_pos,
)
```

Pass this object as the third positional argument, or as `params=params`.
`sample_positions` contains a three-dimensional grid index per component,
or `None` when frequency diagnostics are disabled.
The former `fields = [phisp, psi, rho]` argument is now `state`, an
`EvolutionState` imported from `euskera.evolution.integrators`:

```python
state = EvolutionState(psi=psi, rho=rho, phi=phisp)
```

Pass it as the second positional argument or as `state=state`. It holds the
original array references without copying. Integrators keep their local array
updates and return `(rho, phi)`; this input object is not synchronized to the
final state.

The old `distDat` list is replaced by `grids`, an `EvolutionGrids` instance
imported from `euskera.evolution.integrators`:

```python
grids = EvolutionGrids(
    radius=distarray,
    k_squared=karray2,
    real_fft_k_squared=rkarray2,
)
```

Pass it as the fourth positional argument or as `grids=grids`. These are
references to the existing arrays; `kvec` remains a separate argument.
The public `euskera.evolve` interface is unchanged.

New absorption metadata derives `gravity_boundary` from the prepared gravity
solver. Earlier runs with isolated VGF may have recorded `periodic` in this
absorption field despite using an isolated solver; their files are not rewritten.
For those runs, check `evolution.potential_boundary` and `evolution.potential_solver`
in the same run metadata.

## Explicit active fields in background fitting

`fitting` now accepts `active=None` as its final optional argument and passes
it to `algebSyst`. The latter replaces `remNul` with `active`: replace
`remNul=False` with `active=None`; replace `remNul=True` with a boolean mask
such as `active=[True, True, False]`, based on the physical configuration.
Update positional calls as well; a single boolean is not an active-field mask.

Omitting the mask now solves the complete correction system, even when the
right-hand side contains zeros. Configurations with inactive fields must pass
their mask explicitly to avoid a singular full system. The augmented ODE state
and downstream profile format are unchanged. See the
[fitting workflow](workflows/background-fitting.md) for the notebook pipeline.

## Gaussian inputs and HDF5 diagnostics

Gaussian dictionary keys may appear in any order. Every Gaussian must explicitly
supply position, amplitude and widths; incomplete entries now raise `ValueError`.

HDF5 diagnostics now use named numeric datasets inside versioned snapshot groups.
Use `read_hdf5_diagnostics` instead of treating `save_energies_<index>` as a single
array. Direct HDF5 diagnostic writers must supply `diagnostic_names`; the
simulation pipeline does this automatically. NPZ diagnostics are unchanged.
See [simulation output](simulations.md#hdf5-diagnostics).


## Validated runs and physical time

Nonzero `t0` is now rejected rather than silently ignored. `tmax` remains the
simulation duration starting at zero. Unknown saving flags/formats, nonfinite
parameters and invalid model configurations fail before output is created.
`OutputConfig(copy_profiles=True)` optionally archives input radial arrays.

Saved `t` retains its legacy counter meaning. Prefer the new `time` dataset
for physical times and `snapshot_index` for indices. Direct storage callers
must pass `physical_time` to obtain a `time` dataset. Existing NPZ/HDF5 readers
can continue using their old keys; readers that enumerate every archive entry
as a snapshot should filter by snapshot name and exclude metadata datasets.
Every new simulation also writes `run_metadata.json`; see
[run provenance](simulations.md#run-provenance-and-optional-profile-copies).

## Simulation data directories

Reference datasets have moved from `simulation_data/<name>/` to `runs/<name>/`
without changing their contents. New research notebook output uses
`runs/local/<name>/` to protect the reference files, while small workflows use
`runs/workflows/<notebook>/`. See the [dataset inventory](../runs/README.md).
The local n=0 runs were removed during cleanup and must be regenerated before
running their legacy analyses. No numerical algorithms changed in this move.

## Resource budgets and existing output directories

`evolve` now rejects nonempty output directories before allocating the 3D model
and reserves an empty destination during writing. There is no overwrite or
simulation-resume switch. Use a new address for each experiment; low-level
consolidation recovery is unchanged.

`OutputConfig.max_output_bytes` defaults to 2 GiB; choose a larger positive byte
budget explicitly for large experiments, or `None` to disable this limit.
`max_memory_bytes` optionally limits the working-array estimate. Free-disk checks
include consolidation scratch space. See [output planning](output-planning.md).
`read_output` now accepts classic NPZ/HDF5 and legacy field-name aliases as well
as selective output. Its existing selections and result fields remain supported.
