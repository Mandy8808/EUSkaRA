# Dynamical simulation workflow

**English** · [Español](../es/workflows/simulation.md)

The simulation workflow evolves a three-dimensional initial configuration in
time. It is independent from the radial background workflow, although a
background profile can be used to build the initial model.

```mermaid
flowchart LR
    Config[Simulation configuration]
    Model[Initial model]
    Grid[Real and Fourier grids]
    Potential[Initial potential]
    Evolution[Split-step evolution]
    Diagnostics[Conserved quantities]
    Output[Saved data]
    Analysis[Analysis and plots]

    Config --> Model
    Config --> Grid
    Model --> Grid
    Grid --> Potential
    Potential --> Evolution
    Evolution --> Diagnostics
    Evolution --> Output
    Output --> Analysis
```

The principal public configuration objects are:

```python
from euskara import DiagnosticsConfig, EvolutionConfig, OutputConfig
```

The relevant implementation namespaces are:

| Responsibility | Namespace |
| --- | --- |
| Grids and shared field primitives | `euskara.core` |
| Initial models | `euskara.models` |
| Time evolution and potential | `euskara.evolution` |
| Simulation diagnostics | `euskara.observables` |
| Saving and loading | `euskara.io` |
| Simulation plots | `euskara.visualization` |

Use the background workflow first when the initial condition must be a
numerically constructed radial profile. Otherwise, an analytic model can be
used directly.


## Optional absorbing layer

Use the existing `EvolutionConfig` to select an absorbing layer. The
[absorbing-boundary guide](../temporal-evolution/absorbing-boundaries.md) explains
the step sequence, both profiles, configuration and saved mass balance. The
[executable notebook](../../notebooks/workflows/absorbing_boundaries.ipynb) runs a
small case and reads its outputs. Absorption acts every integration step; field
output selection controls only what is recorded. Gravity can be periodic or
isolated VGF, independently of absorption; see
[gravity selection](../temporal-evolution/gravity-solvers.md).

## Output by variable, geometry, and time

See [selective output](../selective-output.md) for `SaveRule`, `All`, `Last`, `TimeRange`, `Final`, independent diagnostics, all three planes and axes, and reading actual coordinates.
