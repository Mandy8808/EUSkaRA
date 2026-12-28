# Migration and compatibility

**English** · [Español](es/migration.md)

## Moving to EUSkaRA

[Reinstall the package](installation.md) in the environment that runs your
scripts or notebooks, then restart any active kernels. Use `import euskara`
and the `EUSKARA_` prefix for environment variables such as
`EUSKARA_PROJECT_ROOT`. The previous names have no aliases. For GitHub Pages,
set the repository variable [`EUSKARA_PAGES_ENABLED`](website.md).

The [API policy and compatibility matrix](api-policy.md#compatibility-matrix)
distinguish supported adapters from future cleanup candidates. Candidate status
does not introduce a deprecation warning or removal date. This page records
actual interface changes and how to adapt existing code.

## Spectral diagnostics

Replace `table["residual"]` in older notebooks with `table["absolute_residual"]` to display the original error. Use `table["scaled_residual"]` for classification. The second argument of `classify_modes` is named `scaled_residuals` and takes `diagnostics["scaled_residuals"]`. If only absolute errors were saved, rerun the solver with `diagnostics=True`. Dividing by the eigenvalue cannot recover the operator norm.

For [grid comparisons](spectral-stability/index.md#comparing-mode-reports), `n_modes` is a minimum target per sector. Use `pairs` for the actual count and `mode` to retrieve each eigenvector.

Existing calls to `backgroundOper`, the polarization blocks, `spectrum` and `LamJval` remain valid.
[ProcaBackground](spectral-stability/index.md#proca-background) uses the profile derivatives
for cubic Hermite interpolation when available and cubic splines otherwise. If an earlier
notebook used linear interpolation or zero padding, compare modes on the same grid
within the profile or use a matched tail. Pass `couplings=(lambda_n, lambda_s)` to retain
a nonzero spin coupling. The default assumes $\lambda_s=0$.

Earlier versions of `profiles_multifrequency.npz` stored zeros for $u_z$. Recover the common potential with `load_profile(path, index=0, trusted=True)` only for trusted historical collections and pass the result to [MultifrequencyBackground](spectral-stability/index.md#multifrequency-background). Occupied amplitudes and energies are preserved. Recompute spectra that included the empty block and identify modes by sector and eigenvector again. Column indices can change. At zero couplings and $J=0$, the earlier values $(n\pi/R)^2$ were free box levels.

## Numeric diagnostics

Since 2.0.0 classic and selective NPZ diagnostics store one numeric record per
snapshot with the same field names as HDF5. Snapshot keys and the mapping
returned by `read_output` are preserved. Replace raw positional NPZ indexing
with named reads. Set `run` to the output directory.

```python
from euskara.io import read_output

mass = read_output(run, "save_energies_Numb_Part")
print(mass["time"], mass["data"]["mass_total"])
```

Historical NPZ object diagnostics require `trusted=True` in `read_output`,
`iter_output` or `mass_history`. Verify file origin and integrity first.
Pickle can execute code. The flag never enables pickle for field or grid streams.
Keep the original diagnostic order in classic run metadata.
`Visualization.loadData` and `load_profile` also require explicit trust
for old object arrays. With lazy NPZ loading, errors can occur on member access.

## Saved-run imports

Replace `euskara.observables.analysis` and `euskara.observables.postprocessing`
with `euskara.postprocessing` in your imports. Both old modules have been removed.
Keep the same function calls and saved data.

```python
from euskara.postprocessing import (
    radial_history, signal_spectrum, core_history, probe_spectra,
    fit_growth, mode_sidebands, match_profiles,
)
```

Run discovery and reading still use `euskara.io.analysis`.

## Frequency analysis

`main_frequency`, `frequMet1` and `frequMet2` have been removed from the root,
`euskara.observables` and the deleted `euskara.observables.frequency` module.
There are no aliases. The simulation option `DiagnosticsConfig(Frequency=True)`
and the stored `frequency_samples` arrays are unchanged. Existing runs with
these probes and known physical times can be analysed directly.

Use [`signal_spectrum`](analysis.md#frequency-probes) with one component at a
time. Pass the physical times first, then the one-dimensional signal.
For a complex field $\psi=A e^{-iEt}$, `complex_phase=True` gives the signed
FFT peak in `peak_omega` and $-d\arg\psi/dt$ in `phase_omega`. The old FFT
would report the opposite sign. Its padding and window also differed, so
recompute from the original complex samples. Fitting the real part alone
could not determine the sign. Fit parameters and covariance matrices are
no longer returned. For real density oscillations use the default mode.

For density spectra with an even number of samples, `omega` and `power`
now include the [Nyquist endpoint](analysis.md#nyquist-and-sampling).
Their length increases by one to `N // 2`. Plot against the returned
frequencies. The simulation file format is unchanged.

## Explicit package exports

All packages declare `__all__`. The [current export table](api-inventory.md#exports-by-package)
lists the available root names, advanced model kernels and preparation services. The background package retains existing entries and adds `RadialProfile` and `load_profile`.

Visualization exposes 21 explicit EUSkaRA helpers. Its accidental dependency
names `np`, `plt`, `mpl`, `font_manager`, `mcolors`, `cycler`,
`LinearSegmentedColormap` and `LineCollection` have been removed from that
package namespace. Import the dependencies directly:

```python
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
import matplotlib.font_manager as font_manager
import matplotlib.colors as mcolors
from cycler import cycler
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.collections import LineCollection
```

`from euskara.visualization import *` now imports only its declared helper
functions/classes, excluding dependencies and submodule objects. Direct submodule
imports such as `from euskara.visualization import simulation_plots` remain
available. See the [API guide](api.md#choosing-an-import) for recommended usage
and the [generated export table](api-inventory.md#exports-by-package) for levels.

## Nearest sampled value

For a nonempty one-dimensional array of finite real samples, use NumPy directly.
The first minimum is selected on a tie; keep the value and index separately:

```python
import numpy as np

values = np.asarray([2., 4., 4.])
target = 3.
index = int(np.argmin(np.abs(values - target)))
nearest = values[index]
```

The unused standalone nearest-value helper has been removed. This recipe is
for sampled values, not interpolation, and assumes the input conditions above.

## Archive consolidation

Use `JoinFilesInOneZip` from `euskara.io` to consolidate NPZ snapshots. The
unused multiprocessing writer and in-memory extractor have been removed.
The current writer verifies the archive, publishes it and then deletes source
snapshots by default (`cleanup_policy="after_success"`). On failure, keep sources
and recovery files and retry with the same destination and policy. Duplicate
members are rejected. See [storage tests](../tests/test_save_data.py).

NPY members lose the `.npy` suffix while their payload bytes are preserved;
other suffixes are retained. Code expecting every member name to be shortened
by four characters must adapt to these actual names. The current writer does
not reproduce that old transformation for arbitrary ZIP contents. The optional
`incremental` policy deletes verified batches before publication and has weaker
recovery guarantees if the partial archive becomes corrupt.

Reading historical result archives remains supported. Retiring an unused writer
does not require rewriting existing research files.

## Run parameters

Use `read_run_parameters` from `euskara.io` (also exported at the package root).
The unused single-parameter text helpers and their root/tools exports have been
removed. Pass the run directory, then select a key from the returned mapping:

```python
from euskara.io import read_run_parameters

parameters = read_run_parameters("runs/my_simulation")
resolution = parameters["resol"]
optional_value = parameters.get("optional_key")
```

The reader prefers `run_metadata.json` and falls back to `parameters.txt` when
JSON is absent. It parses text literals, preserving fractional values and lists;
it does not force integer conversion from a fixed key table. Missing keys are
absent from the mapping; indexing raises `KeyError`, while `.get()` returns its
default. A run with neither metadata file returns an empty mapping. Supported
historical text metadata remains readable.

<a id="2d-plotting"></a>

## 2D plotting

Use `imagshow2D` from `euskara.visualization` (also exported at the package root).
The unused legacy 2D implementation has been removed. The supported function
returns `(fig, axes)`; the main axis is `axes[0]`, including single-panel plots.
Use `filename`, `dpi` and `v_vals` to configure saving and color limits.

## Central model definitions

Built-in model names, configuration dictionaries, ordered composition and
numerical builders are unchanged. `ModelDefinition` and `MODEL_DEFINITIONS`
are new advanced exports from `euskara.models`; model-specific validation and
run constraints now live beside each constructor/schema in
[registry.py](../euskara/models/registry.py).

For a new initial model, follow the
[extension recipe](code-guide/extensions.md#add-an-initial-model): add one
definition rather than independent name branches in `dict_type`, model
validation and `evolve`. `dict_type(name)` remains available and returns a new
dictionary. The legacy `models.models.MODEL_REGISTRY` is derived at import and
preserves constructor overrides for known models; editing it alone does not
register a complete model schema. Restart the interpreter after source changes.
Direct builders retain their own checks for specialist use; full pre-allocation
validation is performed by `evolve`.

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
instance supplies all flags. Unknown keys and nonboolean values are rejected before output preparation.
`Ji=True` now enables [angular momentum](temporal-evolution/index.md#angular-momentum).
It remains off by default. Existing time series do not gain additional samples.

## Evolution integrator imports

Integrator implementations now live together under `euskara.evolution.integrators`.
The public `euskara.evolve`, `euskara.PKP`, and `euskara.Upotential` calls remain
available. For direct module imports, use:

| Removed import | Canonical import |
| --- | --- |
| `euskara.evolution.evolut_routines` | `euskara.evolution.integrators.pkp` |
| `euskara.evolution.absorbing_evolution` | `euskara.evolution.integrators.absorbing` |
| `euskara.evolution.dispatcher` | `euskara.evolution.integrators.dispatcher` |
| `euskara.evolution.gravity.fft_backend` | `euskara.evolution.fft_backend` |

The four old module paths have been removed in the current `2.0.0` working
version. Update direct imports before using this checkout. The dispatcher's old
module attributes have also been removed: import `pkp` or `absorbing` from
`euskara.evolution.integrators` directly. Apply backend overrides to the canonical
modules. Three maintained absorber notebooks now use the canonical imports;
their saved results and metadata were preserved. Numerical algorithms and
public convenience calls are unchanged.

The redundant standalone `num_steps` argument has been removed from `PKP`,
`integrators.absorbing.evolve` and `run_evolution`. Direct callers must omit the
argument between `distDat` and `obj`;
temporal values now come from a required keyword argument `time_plan`.
Direct callers of `PKP`, `integrators.absorbing.evolve` and `run_evolution`
should supply `TimePlan(dt=ht, num_steps=num_steps, save_every=its_per_save)`
from `euskara.evolution.preparation`. The old `param` sequence is replaced by `params`, an `IntegratorParameters`
instance imported from `euskara.evolution.integrators`:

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
`EvolutionState` imported from `euskara.evolution.integrators`:

```python
state = EvolutionState(psi=psi, rho=rho, phi=phisp)
```

Pass it as the second positional argument or as `state=state`. It holds the
original array references without copying. Integrators keep their local array
updates and return `(rho, phi)`; this input object is not synchronized to the
final state.

The old `distDat` list is replaced by `grids`, an `EvolutionGrids` instance
imported from `euskara.evolution.integrators`:

```python
grids = EvolutionGrids(
    radius=distarray,
    k_squared=karray2,
    real_fft_k_squared=rkarray2,
)
```

Pass it as the fourth positional argument or as `grids=grids`. These are
references to the existing arrays; `kvec` remains a separate argument.
The public `euskara.evolve` interface is unchanged.

New absorption metadata derives `gravity_boundary` from the prepared gravity
solver. Earlier runs with isolated VGF may have recorded `periodic` in this
absorption field despite using an isolated solver; their files are not rewritten.
For those runs, check `evolution.potential_boundary` and `evolution.potential_solver`
in the same run metadata.

## Explicit active fields in background fitting

The low-level `backgrounds.fitting` retains `active=None` and adds keyword-only
`history` and `residual_rtol`. It raises on failure or exhaustion. Use
`backgrounds.solvers.fitting` for automatic masks and a sampled result.
In `algebSyst`, replace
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

The [ten historical campaigns](../runs/README.md) keep their original names.
Current templates write to `runs/simulations/<family>/<experiment>/<case>/`,
with an optional variant. For example, `vector/proca_radial/n1` replaces
`vector/proca_radial/default` for the supplied first excited state.
Use `RUN_PATH` to read previous `default` or `runs/local` directories in place.
[Campaign labels](simulations.md#campaign-labels) are optional. Missing node
counts remain unknown. Workflows keep `runs/workflows/<notebook>/`.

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

## Remnant polarization

Older summaries may contain `direction_tensor` for three scalar fields.
`identify_remnant` requires a reduction marked as a Cartesian vector.
Rerun `radial_profiles(run, edges, components=True)` or `characterize_remnant(run)`.
If the representation is `"unknown"`, check the original basis before passing
`field_representation="scalar"` or `"vector"` to either function. See the
[Proca and scalar multiplet example](../notebooks/workflows/remnant_characterization.ipynb).

## Radial mass: one density contract

`euskara.massVal`, `euskara.observables.massVal` and the compatibility imports
`euskara.tools.massVal` / `euskara.tools.tools.massVal` now refer to the **same
function**, defined in `observables/background_conserv_quant.py`. It integrates
`sigtot` as density without squaring it. The separate amplitude-squaring
implementation has been removed.

This is a deliberate correction to the root/tools API. If an old call passed a
radial amplitude `s`, change it to:

```python
mass = euskara.massVal(r, np.abs(s)**2)
```

If it already passed density, do **not** square it again. For independent field
components use `np.sum(np.abs(profiles)**2, axis=0)`, with profiles shaped
`(components, radii)`. For coherent contributions to one component, sum their
amplitudes before forming density. Use `gamma=ell` for the squared reduced multiplet profile
with amplitude `r**ell*f(r)`, `gamma=1` for radial polarization and `gamma=0` for physical density.

`quad` interpolates the density samples. This can differ at finite resolution
from the removed implementation, which squared an interpolated amplitude.
Recompute any derived mass values and check radial convergence when comparing
old and new results. Current simulation notebooks now form density explicitly;
check any unmigrated legacy notebook before running it. Background profile construction already supplied squared profiles.

`integrationMetho` accepts `quad`, `simpson`, `trapz` and `trapezoid`; the last two
select the same SciPy trapezoidal implementation. Unknown methods now raise
`ValueError`. Radii must be finite, nonnegative and strictly increasing; density
must be finite, real, nonnegative and match the radial array. The default
quadratic interpolator requires at least three samples.

## Radial export and matching

The four reference collections have been regenerated with the same filenames
and array layouts. Smooth matching can change samples and integrated masses.
Keep earlier files to reproduce previous runs. To replace a collection from
its notebook, set `EXPORT=True` and `OVERWRITE_PROFILE=True`. Export is off by default.

The local fit divides by the radial step and the Coulomb fit normalizes with the
component energy. Use `result.export_profile` and `load_profile` for a single
configuration. The distributed radial profile is `profiles_rad_lam_0_n_0_1.npz`.
See the [matching guide](workflows/background-fitting.md).

### Initializing 3D fields from earlier tables

The new default `radial_interpolation="linear"` changes how profiles appear on
the grid. To reproduce an earlier campaign, use `radial_interpolation="left"` and
the original table. Both methods now reject short tables by default. Choose
`radial_extrapolation="zero"` only for deliberate truncation. Review the initial
conditions of older runs that repeated the endpoint beyond the table. Preserve
the actual tables with `OutputConfig(copy_profiles=True)`. See the
[sampling contract](simulations.md#sampling-radial-amplitudes).
