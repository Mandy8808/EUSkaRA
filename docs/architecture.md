# Architecture and simulation flow

**English** · [Español](es/architecture.md)

## Package boundaries

EUSkaRA is one scientific package with four related scientific workflows.
The [code guide](code-guide/index.md) follows their function calls and data
contracts, including [how to extend them](code-guide/extensions.md).

| Namespace | Responsibility |
| --- | --- |
| `euskara.evolution` | Three-dimensional field evolution and potential solving |
| `euskara.backgrounds` | Radial background solutions, shooting and profile construction |
| `euskara.spectral` | Linear perturbation operators and eigenvalue analysis |
| `euskara.postprocessing` | [Analysis of saved simulations](analysis.md#postprocessing) |

These workflows are related but independent:

```mermaid
flowchart LR
    Backgrounds[Background construction]
    Simulations[Dynamical simulation]
    Spectral[Spectral stability]
    Shared[Shared observables and visualization]

    Backgrounds --> Shared
    Backgrounds -. interpolated profiles .-> Spectral
    Spectral --> Shared
    Simulations --> Shared
    Simulations --> Processing[Postprocessing]
    Backgrounds -. optional profile .-> Simulations
```

The background workflow itself separates shooting from fitting:

```mermaid
flowchart TD
    Equations[Background equations]
    Shooting[Shooting]
    Profile[Numerical profile]
    Fitting[Fitting]
    Final[Corrected profile]

    Equations --> Shooting
    Shooting --> Profile
    Profile --> Fitting
    Fitting --> Final
```

The theory and methods are documented separately:

- [Background solutions](theory/background-solutions.md) follows
  [arXiv:2412.06901](https://arxiv.org/pdf/2412.06901).
- [Spectral method](theory/spectral-method.md) follows
  [arXiv:2512.04376](https://arxiv.org/pdf/2512.04376).
- [Boundary-value method](methods/boundary-value-method.md) follows
  [arXiv:2208.13221](https://arxiv.org/pdf/2208.13221).

Shared concerns have explicit namespaces:

| Namespace | Responsibility |
| --- | --- |
| `euskara.core` | Grids and shared field primitives |
| `euskara.models` | Initial field models |
| `euskara.spectral` | Spectral discretisation, operators, and eigenvalue methods |
| `euskara.observables` | Energy, mass and conserved quantities |
| `euskara.io` | Simulation input/output |
| `euskara.visualization` | Plots and videos |

There are no compatibility packages outside these canonical namespaces;
notebooks and downstream users should import the workflow boundaries above.

## Evolution pipeline

`euskara.evolve` (also available as `euskara.evolution.evolve`) coordinates
the following stages:

1. **Model selection.** The `Models` registry resolves one or more model names
   and validates their parameter dictionaries.
2. **Grid construction.** Real-space and Fourier-space grids are built from
   `gridlength` and `resol`.
3. **Initial field.** The selected model creates the wavefunction `psi` and
   initial density `rho_i`.
4. **Initial potential.** The gravity factory prepares a periodic or isolated
   VGF solver. `Upotential` sums component densities and adds central gravity.
5. **Time evolution.** `integrators/dispatcher.py` selects `integrators/pkp.py`
   or `integrators/absorbing.py` when absorption is enabled. Both use Fourier kinetic
   evolution and the same selected [potential solver](temporal-evolution/gravity-solvers.md).
6. **Diagnostics and output.** Conserved quantities are computed according to
   `comp_conserv`; snapshots and parameters are written using the saving
   configuration.

The [absorbing-boundary guide](temporal-evolution/absorbing-boundaries.md) explains
the two paths, their half-kicks and the additional mass-balance output.

`potential.py` is the common adapter; the periodic numerical kernel lives only
in `gravity/periodic.py`, shared by the modular and legacy interfaces. VGF lives
in `gravity/vgf.py` and uses `fft_backend.py` for both preparation and
repeated FFTs. The same solver object is reused in either integrator.
See the [module and FFT lifecycle diagrams](temporal-evolution/gravity-solvers.md#how-upotential-connects-to-gravity).

The flow is intentionally composable: model construction, grid generation and
diagnostic functions can be called independently in a notebook or test.

### Evolution organization

```text
evolution/
├── evolve.py                  run preparation and coordination
├── config.py                  evolution configuration and validation
├── fft_backend.py             shared real/complex FFT preparation
├── diagnostics.py             shared sample diagnostic selection and calculation
├── output.py                  shared sample writing and successful finalization
├── preparation/               resolve inputs before numerical preparation
│   ├── configuration.py        combine and validate both configuration interfaces
│   ├── time_plan.py            named timestep, step count and base save cadence
│   ├── initial_conditions.py   model fields and spatial/Fourier grids
│   ├── gravity.py              reusable solver and initial total potential
│   ├── absorption.py           damping, initial masses and unopened history
│   └── output.py               schedule validation and writer initialization
├── absorber.py                damping profiles and application
├── potential.py               total density and potential adapter
├── integrators/               ways to advance the field in time
│   ├── grids.py               named radial and Fourier grid references
│   ├── state.py               named initial wavefunction, density and potential
│   ├── parameters.py          named non-temporal integrator settings
│   ├── dispatcher.py          choose the integration route
│   ├── pkp.py                 conservative PKP, combined half-kicks
│   └── absorbing.py           symmetric or post-step damping
└── gravity/                   ways to calculate self-gravity
    ├── factory.py             choose the potential solver
    ├── periodic.py            periodic Poisson
    └── vgf.py                 isolated VGF
```

`preparation.configuration.resolve_configuration` combines defaults, legacy
updates and new configuration inputs. Its `ResolvedConfiguration` result names
the evolution, output and diagnostic dictionaries, plus the validated
`OutputConfig` used by the output scheduler. `evolve.py` remains the coordinator;
temporal preparation delegates to `prepare_time_plan`, whose `TimePlan` names
`dt`, `num_steps` and `save_every` while retaining the existing `dtime` calculation.
The dispatcher passes the same `TimePlan` to both integrators as a required
keyword argument. Non-temporal settings travel in `IntegratorParameters`,
which replaces the old positional `param` sequence. Initial arrays travel in
`EvolutionState`, replacing `fields` without copying arrays or changing the
integrators' `(rho, phi)` return. The input container is not synchronized to
the final state. `EvolutionGrids` replaces `distDat` with named radial and
complex/real Fourier grid references, without copying or recomputing arrays. PKP retains a local `ht = time_plan.dt` alias for its original NumExpr
expressions. `prepare_initial_conditions` evaluates the prepared model and builds Fourier
grids, returning `InitialConditions` with component densities, wavefunction,
spatial coordinates, Fourier coordinates and `EvolutionGrids`. Model validation
and construction remain in `evolve.py`. `prepare_gravity` builds the selected
solver and evaluates the initial potential through `Upotential`, returning
`PreparedGravity(solver, state)`. The coordinator records the effective method
and backend. `preparation/gravity.py` assembles these components; the methods
themselves remain implemented in `evolution/gravity/`.
`prepare_absorption` returns the damping operator, initial component masses and
an unopened history context in `PreparedAbsorption`. It validates the history
without creating files; `evolve.py` enters the context after reserving output
and closes it when evolution ends. Disabled absorption uses a null context.
Damping profiles remain in `absorber.py` and stepping in `integrators/absorbing.py`.
`prepare_output` validates the scheduling choice without creating files.
`PreparedOutput.initialize_writers` creates legacy writers or initializes the
scheduled outputs only when called by `evolve.py` inside the output reservation,
after metadata writing. Initial and evolved sample writing are shared through
`evolution/output.py`; the coordinator supplies spatial coordinates at time zero.

The two selections are independent: either integrator can use periodic or
isolated gravity. `absorber.py` prepares and applies a damping operator; it is
not a separate time integrator. `evolve.py` builds these components and passes
them to the selected route.

Integrator implementations live only under `integrators/`; the former root
compatibility modules have been removed. Direct callers must use the canonical
paths in [migration](migration.md#evolution-integrator-imports).

## Model registry

The single source of built-in model definitions is
[models/registry.py](../euskara/models/registry.py). Each `ModelDefinition` brings
together a constructor, accepted parameter types, a contribution validator,
early required keys and optional constraints on resolved evolution settings.
`Models` composes them; `validate_models` validates contributions and
`validate_model_evolution` applies run constraints without model-name branches
in `evolve`. `dict_type` returns a copy of the registered schema, and the old
constructor map remains a compatibility access derived at import. See the
[extension recipe](code-guide/extensions.md#add-an-initial-model).

The built-in model names are:

| Name | Use |
| --- | --- |
| `soliton` | Radial soliton profiles |
| `gaussian_function` | One or more Gaussian field contributions |
| `ell_boson` | Ellipsoidal boson-star configurations |
| `proca` | Proca-star configurations and polarisation data |

Models are applied in the order in which they are supplied to `Models`. This
allows a base configuration and additional perturbations to be composed.

## Output flow

By default, simulations save NPZ data under the configured `address` (the
default is `Data`) and write a `parameters` file describing the run. The
`data_save` mapping controls whether full fields, planes, lines and energies
are saved. HDF5 is available through the saving API when `h5py` is installed.

Avoid writing generated output into the source directories tracked by Git.
Use a dedicated local output directory and retain the parameter file with the
resulting data.

Background plotting helpers are canonical visualization exports rather than
modules under `euskara.backgrounds`; shared Matplotlib configuration is also
centralized in `euskara.visualization.configuration`.

Initial and evolved diagnostics are shared through
`evolution.diagnostics.compute_sample_diagnostics`. Each integrator supplies
its current synchronized arrays and existing FFT plans. The helper returns
ordered values for legacy writers and a named mapping for `OutputSchedule`.
PKP still completes its pending half-kick before calling it; mass accounting
and sampling times remain in the integrators. Sample writing delegates to
`evolution.output.save_sample`, using ordered diagnostic values for legacy
writers and named values for scheduled output. `finalize_output` consolidates
or closes streams only on successful completion, preserving recoverable
snapshots on errors. The initial diagnostic preserves its original NumPy route
without wave plans; evolution reuses the integrators' prepared FFT pair. Initial
output is invoked by `evolve.py`; writer preparation stays in `preparation/output.py`.

`fft_backend.py` centralizes backend resolution, real FFT plan builders and
`RealFFT`/`ComplexFFT`. Complex wave transforms use axes `(1, 2, 3)`; real
potential transforms use `(0, 1, 2)` with explicit inverse shape. Periodic
Poisson retains its lazy plan creation and original NumExpr arithmetic. VGF
retains a temporary 4N ESTIMATE inverse and persistent 2N plans. Gravity solvers
import the shared `evolution.fft_backend` directly. Backend overrides in the
canonical integrator modules remain available; their plan construction is shared.
