# Public API guide

**English** · [Español](es/api.md)

For radial profiles, see [shooting, fitting and collocation](workflows/background-fitting.md) with amplitudes, particle numbers or mixed constraints.

Start with the [API boundaries and compatibility policy](api-policy.md) to
distinguish recommended public entry points, specialist interfaces and internal
services. The [definition and consumer inventory](api-inventory.md) lists each
function/class, its current exports and repository consumers.

Many evolution helpers are re-exported from `euskara`; other workflows and
saved-run analysis also have namespace or direct-module entry points. An
exported name alone does not establish its level of support.

```python
from euskara.evolution import evolve
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig
from euskara.backgrounds import system
from euskara.core import RealGrid
from euskara.observables import massVal
```

## Choosing an import

Choose by responsibility and required preparation:

| Level | Intended use | Examples |
| --- | --- | --- |
| Public | Configure runs, compose models, read results and compute selected quantities | `evolution.evolve`, `models.Models`, `io.read_output`, `observables.massVal`, `spectral.classify_modes` |
| Advanced | Work directly with scientific solvers, builders, prepared integrators or plots | `backgrounds.system`, `spectral.spectrum`, `models.build_soliton`, `evolution.integrators.PKP`, `visualization.imagshow2D` |
| Internal | Coordinate preparation, buffers and output lifecycle | `evolution.preparation.prepare_initial_conditions`, `evolution.preparation.prepare_output` |

All examples are prefixed by `euskara.`. Advanced methods remain supported;
their caller must supply the shapes, conventions and lifecycle described in the
[code guide](code-guide/index.md). Internal preparation exports remain available
for existing coordination and tests; use `evolve` for a complete run.

The root has 87 declared names encompassing 22 Public and 56 Advanced function/class
bindings, eight workflow namespaces and version metadata. Use
[`euskara.postprocessing`](analysis.md#postprocessing) for saved-run analysis
and `classify_modes` from `euskara.spectral` for mode classification. The generated
[package export table](api-inventory.md#exports-by-package) records all 15
packages. Every package now declares `__all__` explicitly; the 21 visualization
helpers are EUSkaRA functions/classes, not re-exports of NumPy or Matplotlib.
Import those external libraries directly as described in
[migration](migration.md#explicit-package-exports).

## Running a simulation

### `euskara.evolve`

```python
euskara.evolve(
    model_parameters,
    field_components=1,
    salva_data_update=None,
    simulation_parameters_update=None,
    comp_conserv_update=None,
    evolution_config=None,
    output_config=None,
    diagnostics_config=None,
    info=False,
)
```

`model_parameters` maps a model name to a list of update dictionaries. For
example, a Gaussian initial condition can be configured as follows:

```python
import euskara

model_parameters = {
    "gaussian_function": [{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
}

euskara.evolve(
    model_parameters,
    simulation_parameters_update={
        "gridlength": 4.0,
        "resol": 64,
        "tmax": 0.5,
    },
    salva_data_update={
        "address": "runs/local/gaussian_run",
        "save_number": 5,
    },
)
```

For new code, typed configurations validate values at construction time:

```python
evolution = EvolutionConfig(gridlength=4.0, resol=64, tmax=0.5)
output = OutputConfig(address="runs/local/gaussian_run", save_number=5)
diagnostics = DiagnosticsConfig(Numb_Part=True, Energ=True)
euskara.evolve(model_parameters, evolution_config=evolution,
               output_config=output, diagnostics_config=diagnostics)
```

The canonical configurations take precedence over the compatibility mapping
arguments `simulation_parameters_update`, `salva_data_update` and
`comp_conserv_update` when both are supplied. These mappings remain supported
unchanged. `to_dict()` and `from_legacy()` bridge dataclasses and
the dictionaries consumed by the numerical kernels.

Important simulation options include `lambda_value`, `num_threads`,
`gridlength`, `resol`, `step_factor`, `t0`, `tmax`, `rmax`, `Plim`,
`cmass`, `plott0`, `Boverlap` and `methodEnerg`. The defaults are defined in
`EvolutionConfig`, `OutputConfig` and `DiagnosticsConfig`; the preparation
resolver combines these defaults with supplied inputs.

## Initial models

`euskara.Models` validates and composes model configurations:

```python
models = euskara.Models(
    gaussian_function=[{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
)
grid_data, (psi, rho_i) = models.call_model(
    field_components=1,
    parameters_simulation={"gridlength": 4.0, "resol": 32},
)
```

The lower-level builders `build_soliton`, `build_ell`, `build_proca` and
`build_1d_gaussian` are available for specialised workflows. Use the model
registry when possible so parameter validation remains consistent.

New initial models are defined once in `euskara.models.registry.MODEL_DEFINITIONS`
using `ModelDefinition` (also exported from `euskara.models`). Its schema and
validators feed composition and pre-allocation evolution checks. See the
[model extension recipe](code-guide/extensions.md#add-an-initial-model).

## Radial mass

`massVal(r, sigtot, gamma=0, fac=4*np.pi, kind="quadratic",
fill_value="extrapolate", integrationMetho="quad")` integrates **density**, not
amplitude. All public import paths share the same implementation. For a radial
amplitude `s`, pass `np.abs(s)**2`; for independent components, sum their squared
magnitudes. Methods are `quad`, `simpson`, `trapezoid` (alias `trapz`).
See [mass conventions](stationary-solutions/index.md#physical-quantities-definition-and-calculation)
and the [breaking root/tools correction](migration.md#radial-mass-one-density-contract).

## Grids, potentials and diagnostics

The main numerical helpers are:

- `RealGrid(gridlength=10, resol=128)` for real-space coordinates;
- `KGrid(gridlength=10, resol=128, realspace=False)` for Fourier-space data;
- `Upotential(...)` for the Poisson potential;
- `euskara.evolution.gravity.build_potential_solver(...)` for prepared
  [periodic and isolated solvers](temporal-evolution/gravity-solvers.md);
- `Npar(psi, Vcell)` for particle number;
- `Energ(...)` and the component energy helpers for energy diagnostics;
- `DiagnosticsConfig(Frequency=True)` to record complex field probes and
  [`euskara.postprocessing.signal_spectrum`](analysis.md#frequency-probes)
  to analyse each probe on its own saved time grid.

These functions operate on arrays produced by the grid and model stages.
The [evolution walkthrough](code-guide/evolution.md) specifies their shapes,
units, ownership, time sampling and saved-output contracts. The
[background](code-guide/backgrounds.md) and [spectral](code-guide/spectral.md)
walkthroughs cover the other numerical pipelines. Use the notebooks for full
research configurations after reading those contracts.

Gravity is configured with `EvolutionConfig(potential_boundary="isolated",
potential_solver="vgf", potential_backend="auto")` for VGF; periodic gravity
remains the default. Backend `auto` selects pyFFTW if installed, otherwise NumPy,
for both kernel preparation and updates. `Upotential` accepts a prepared solver
through `obj`, or legacy FFT plan tuples. It returns `(phi, rho, fft_objects)`
when `obj=None`, and `(phi, rho)` otherwise. Both periodic entry points delegate
to the same original numerical kernel. See the [gravity configuration and
contracts](temporal-evolution/gravity-solvers.md).

## Background workflow

`BackgroundResult.to_profile()` reconstructs physical amplitudes and `export_profile(path)` writes a numeric configuration. `euskara.backgrounds.load_profile` returns a `RadialProfile` in evolution units by default. See the [matching and export guide](workflows/background-fitting.md).

`euskara.backgrounds` provides the independent background-solution workflow.
Its
main entry points include:

- `system`, `systemMultifrequency` and `systemMultFreqTot` for background
  systems;
- `shoot` and `freq_shoot` for shooting procedures;
- `profilesFromSolut` for extracting profiles;

Chebyshev discretisation (`cheb`) and spectral operators belong to
`euskara.spectral`. Radial `energEng` and `massVal` belong to
`euskara.observables`; these are distinct namespaces from the background solvers.

The canonical modules are `euskara.backgrounds.systems`, `.solvers`,
`.shooting`, `.asymptotics`, `.initial_data`, `.profiles` and `.fitting`:

```python
from euskara.backgrounds import system
system(...)
```

The background API is lower-level than `euskara.evolve`; use the relevant
notebook or source docstring when selecting a solver.

`fitting(..., active=None)` solves the full boundary correction by default.
For identically zero fields, supply a boolean mask in matching unknown and
boundary-equation order, for example `active=[True, True, False]`.
`algebSyst(arg, active=None, info=False)` applies that mask only to the linear
solve; inactive unknowns are zero and the augmented state retains its shape.
See the [fitting workflow](workflows/background-fitting.md) and
[migration notes](migration.md) for replacing `remNul`.

Spectral methods are available from `euskara.spectral`; spectral diagnostic
plots are provided by `euskara.visualization.spectral_plot`.

### Background plotting

`euskara.visualization` provides `plotUsingPerf`, `plotUsingDiscSol`,
`plotUsingSol` and `plotPerf`. They consume discrete profile arrays or
`solve_ivp` results and return the created figure and axes (or axes for plotUsingPerf). Plot settings are
centralized in `euskara.visualization.configuration`.

### Reading HDF5 diagnostics

`euskara.io.read_hdf5_diagnostics(path)` reads schema-1 diagnostic groups and
returns `{snapshot_index: {quantity_name: value}}`, sorted by numeric index.
`StoreSolution(..., diagnostic_names=...)` and
`data_Objgenerator(..., comp_conserv=...)` support named diagnostic writing.
`evolve` supplies the metadata automatically. See
[HDF5 diagnostics](simulations.md#hdf5-diagnostics) for the layout and examples.


### Run validation and timing

`evolve` validates merged configuration and initial fields before creating
output. `t0` must be zero; `tmax` specifies duration. `OutputConfig` accepts
`copy_profiles: bool = False`. `StoreSolution.save_file(data, ti,
physical_time=None)` and `fdata_save(..., physical_time=None)` accept physical
timestamps separately from counters. See [simulations](simulations.md).

## Output by variable, geometry, and time

See [selective output](selective-output.md) for `SaveRule`, `All`, `Last`, `TimeRange`, `Final`, independent diagnostics, all three planes and axes, and reading actual coordinates.

## Angular and temporal averages

See [angular and temporal density averages](radial-averages.md) for
`angular_average`, `temporal_average`, their numerical implementation, and
examples using full density volumes and physical output times.

## Resource planning and common readers

See [output planning](output-planning.md) for `estimate_resources`, configurable
output/RAM budgets, protection of existing results, and a common reader for
classic/selective NPZ and HDF5 output.

## Source reference

See the [generated API reference](reference-api.md) for signatures, defaults, docstrings and source links.

For a free scalar multiplet, see [ℓ-boson backgrounds and their three normalizations](workflows/background-fitting.md#ell-boson-backgrounds).

[Spectra by parity](spectral-stability/index.md#ell-boson-spectrum) with `spectral.ell_boson_channels`, `spectral.ell_boson_spectrum` and `spectral.EllBosonSpectrum`.
