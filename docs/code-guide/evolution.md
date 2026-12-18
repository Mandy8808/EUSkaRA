# Evolution pipeline: configuration to saved results

**English** · [Español](../es/code-guide/evolution.md)

[Code guide](index.md) · [Temporal evolution](../temporal-evolution/index.md)

`evolve` coordinates preparation, integration and storage. Start reading at
[evolve.py](../../euskara/evolution/evolve.py), then follow the preparation
functions; their result containers name the data passed to the integrators.
`evolve` returns `None`. Saved output is the public result of a run.

```mermaid
flowchart TD
    C[Models and three configuration objects] --> V[validate_models and Models]
    V --> R[resolve_configuration]
    R --> T[prepare_time_plan and prepare_output]
    T --> P[Resource and destination preflight]
    P --> I[prepare_initial_conditions]
    I --> A[prepare_absorption]
    A --> G[prepare_gravity]
    G --> D[Initial diagnostics and finite checks]
    D --> O[Reserve output and write metadata]
    O --> Z[Initialize writers and save sample zero]
    Z --> E[run_evolution]
    E --> K[PKP or absorbing integrator]
    K --> Q[Complete step and synchronize sample]
    Q --> S[Diagnostics and save_sample]
    S --> F[finalize_output on success]
    F --> U[read_output and analysis]
```

## Preparation contracts

| Stage | Source | Responsibility and result |
| --- | --- | --- |
| Models | [registry.py](../../euskara/models/registry.py), [models.py](../../euskara/models/models.py), [validation.py](../../euskara/models/validation.py) | One definition supplies each model's constructor, schema and scientific/run validators. Validate component counts and contribution dictionaries; instantiate models in insertion order. A contribution adds amplitude to the existing field. |
| Configuration | [configuration.py](../../euskara/evolution/preparation/configuration.py) | Resolve evolution, output and diagnostics. Canonical configurations take precedence over their corresponding compatibility mappings. Defaults belong to the configuration classes. |
| Time | [time_plan.py](../../euskara/evolution/preparation/time_plan.py) | Return `TimePlan(dt,num_steps,save_every)` using `dtime`. `save_every` is measured in integration steps, not physical time. |
| Initial arrays | [initial_conditions.py](../../euskara/evolution/preparation/initial_conditions.py) | Evaluate `Models.call_model`, then prepare complex and real Fourier grids. Returns `InitialConditions`, including `psi`, per-component density, sparse spatial/Fourier coordinates and `EvolutionGrids`. |
| Absorption | [absorption.py](../../euskara/evolution/preparation/absorption.py) | Prepare damping and initial component norms, plus an unopened history context. Disabled absorption supplies a null context. |
| Gravity | [gravity.py](../../euskara/evolution/preparation/gravity.py), [potential.py](../../euskara/evolution/potential.py) | Build one reusable solver, sum component densities and add the prescribed central potential. Return solver and initial `EvolutionState(psi,rho,phi)`. |
| Output | [output.py](../../euskara/evolution/preparation/output.py) | Validate rules before writing. Initialize writers only after output reservation and metadata creation. `rules=None` selects the active classic saving path. |

## Arrays, units and ownership

| Quantity | Shape/type | Meaning |
| --- | --- | --- |
| `psi` | `(C,N,N,N)`, complex128 in built-in models | Wave amplitude, component axis first |
| `rho_i` | `(C,N,N,N)`, real | `abs(psi)**2` per component |
| `rho`, `phi`, radius | `(N,N,N)`, real | Total density, total gravitational potential, radial distance |
| `x`, `y`, `z` | `(N,1,1)`, `(1,N,1)`, `(1,1,N)` | Sparse cell-centered coordinates, broadcast onto the cube |
| Complex `k²` | `(N,N,N)` | Squared angular wavenumber in FFT order |
| Real FFT `k²` | `(N,N,N//2+1)` | Half-spectrum on the final spatial axis |
| `Vcell` | scalar | `(gridlength/N)**3` in code volume units |

Cells span `[-L/2+L/(2N), L/2-L/(2N)]`; an even grid has no cell at zero.
Wave FFTs transform axes `(1,2,3)`, preserving the component axis. Potential
FFTs operate on a three-dimensional total-density array.

`Models.apply` implementations may add to `psi` in place. Preparation containers
retain references, not copies. Integrators modify/rebind local arrays, so an
input `EvolutionState` is not a synchronized final-state object. The lower-level
integrators return `(rho,phi)` but do not return final `psi`; the coordinator
discards that return and exposes the saved data instead. Save the needed field
explicitly if it is required for later analysis.

Gravity follows `laplacian(phi)=4*pi*rho` in code units. The periodic solver
fixes its zero mode; isolated VGF has a different boundary treatment.
`Upotential` adds `-cmass/r`, with zero central contribution where `r=0`.
The wave update uses `i*d_t psi = [-laplacian/2 + phi + lambda_value*rho/2]*psi`.
Kinetic phase is `exp(-i*k²*dt/2)` and a potential half-kick is
`exp(-i*dt*(phi+lambda_value*rho/2)/2)`.
See [gravity solvers](../temporal-evolution/gravity-solvers.md) and
[absorption](../temporal-evolution/absorbing-boundaries.md) for boundary details.

## Stepping, sampling and file effects

[run_evolution](../../euskara/evolution/integrators/dispatcher.py) selects
[PKP](../../euskara/evolution/integrators/pkp.py) or the
[absorbing route](../../euskara/evolution/integrators/absorbing.py) once.
Either route uses the selected gravity solver. Absorption acts every step,
independently of what is saved. Gravity boundary and damping are separate choices.

PKP combines adjacent half-kicks between samples; before a saved diagnostic it
completes the pending half-kick. The absorbing route supplies a completed step.
[compute_sample_diagnostics](../../euskara/evolution/diagnostics.py) consumes
these synchronized arrays and existing FFT plans; it neither advances time nor
writes files. [save_sample](../../euskara/evolution/output.py) handles storage.
Keep this ordering when adding a diagnostic.

Time starts at zero (`t0` must be zero). `tmax` is a duration. The actual fixed
step and base output cadence come from `dtime`, with rounding to the requested
save count. Rules select from that base calendar; they do not change `dt`.
Read stored physical `time` and `snapshot_index` separately rather than treating
a snapshot counter as time. `Frequency` stores complex field samples at initial
density maxima; it does not directly return a fitted frequency.

The coordinator changes thread settings and may plot the initial state. Output
reservation requires an empty destination and prevents concurrent runs at that
address. Metadata and parameter files precede snapshots. On success writers
consolidate into `end_*` outputs; failures can leave recoverable partial files.
See [output planning](../output-planning.md) for resource limits and recovery.
Gravity's `potential_backend` selects gravity FFTs; wave transforms automatically
use available pyFFTW or NumPy. It is not a global switch for every numerical stage.

## Minimal executable example

This example constructs an initial field independently, checks its density,
runs a tiny simulation, and reads a final line. Its coarse grid and short duration
test the pipeline, not physical convergence. The temporary run is removed after
reading. For a retained experiment, choose a new empty output directory.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import euskara as eu
from euskara.io import SaveRule, Final, read_output

models = {"gaussian_function": [{
    "positions_gaussiana": [0.0, 0.0, 0.0],
    "amplitude": 1.0, "sigma": [1.0, 1.0, 1.0],
}]}
evolution = eu.EvolutionConfig(gridlength=4.0, resol=4, tmax=0.01)
grid, (psi, rho_i) = eu.Models(**models).call_model(
    field_components=1, parameters_simulation=evolution.to_dict(),
)
assert psi.shape == rho_i.shape == (1, 4, 4, 4)
np.testing.assert_allclose(rho_i, np.abs(psi)**2)

with TemporaryDirectory(prefix="euskara-guide-") as directory:
    address = str(Path(directory) / "run")
    output = eu.OutputConfig(address=address, save_number=1, rules=[
        SaveRule("line", ["rho", "psi"], ["x"], selection=Final()),
    ])
    result = eu.evolve(
        models, evolution_config=evolution, output_config=output,
        diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False),
    )
    assert result is None
    density = read_output(address, "line_x_rho")
    wave = read_output(address, "line_x_psi")
    assert density["data"].shape == (1, 4)  # sample, x
    assert wave["data"].shape == (1, 1, 4)  # sample, component, x
    np.testing.assert_allclose(density["data"], np.sum(abs(wave["data"])**2, axis=1))
    np.testing.assert_allclose(density["time"], [evolution.tmax])
    assert density["coordinates"]["x"].shape == (4,)
    assert np.isfinite(density["data"]).all()
    assert (Path(address) / "parameters.txt").is_file()
print("Evolution, final output, coordinates and density identity: OK")
```

For volume/plane/line field outputs the reader prepends a sample axis; `psi`
retains its component axis. Diagnostics return a mapping of arrays instead.
Use `last=` or `samples=` to limit loading. Older classic outputs may infer time
from run parameters or report it unavailable; inspect `time_source`.
Continue with [saved-run analysis](../analysis.md).

See the [API reference contracts](../reference-api.md#advanced-integrators) for signatures, shapes and limitations of these functions.
