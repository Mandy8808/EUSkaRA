[Documentation home](index.md)

# Package structure

**English** · [Español](es/package-structure.md)

Follow the [code guide](code-guide/index.md) for array contracts, complete
pipeline examples and extension recipes alongside this module reference.

Use this map to move from a scientific workflow to its modules and implementations.
Arrows show conceptual data flow and shared services, not an exhaustive Python
import graph. Stationary profiles are optional inputs to temporal evolution;
Gaussian initial fields can be constructed independently.

```mermaid
flowchart TD
    B[Stationary solutions: backgrounds] --> S[Spectral stability: spectral]
    B -. profile .-> M[Initial fields: models]
    M --> E[Temporal evolution: evolution]
    G[Grids: core] --> M
    G --> E
    B --> O[Physical quantities: observables]
    E --> O
    E --> I[Storage and readers: io]
    B --> V[Visualization]
    S --> V
    I --> V
    click B "https://github.com/Mandy8808/Euskera/blob/main/docs/stationary-solutions/index.md" "Stationary solutions"
    click S "https://github.com/Mandy8808/Euskera/blob/main/docs/spectral-stability/index.md" "Spectral stability"
    click E "https://github.com/Mandy8808/Euskera/blob/main/docs/temporal-evolution/index.md" "Temporal evolution"
    click M "https://github.com/Mandy8808/Euskera/blob/main/euskera/models/registry.py" "Model definitions"
    click G "https://github.com/Mandy8808/Euskera/blob/main/euskera/core/grids.py" "Grid implementation"
    click O "https://github.com/Mandy8808/Euskera/blob/main/euskera/observables/__init__.py" "Observables exports"
    click I "https://github.com/Mandy8808/Euskera/blob/main/euskera/io/__init__.py" "I/O exports"
    click V "https://github.com/Mandy8808/Euskera/blob/main/euskera/visualization/__init__.py" "Visualization exports"
```

Diagram links use full GitHub URLs because Mermaid viewers may resolve relative
paths outside this document. The table below provides the same navigation for
local reading and viewers without interactive Mermaid support.

| Namespace | Responsibility | Explanation and implementation |
| --- | --- | --- |
| `backgrounds` | Radial systems, shooting, fitting and profiles | [Scientific guide](stationary-solutions/index.md), [source](../euskera/backgrounds/) |
| `spectral` | Chebyshev operators, perturbation blocks and eigensolvers | [Scientific guide](spectral-stability/index.md), [source](../euskera/spectral/) |
| `evolution` | Potential solving and time stepping | [Scientific guide](temporal-evolution/index.md), [source](../euskera/evolution/) |
| `core` | Spatial and Fourier grids | [Grid routines](../euskera/core/grids.py) |
| `models` | Initial fields and model definitions | [API](api.md#initial-models), [registry](../euskera/models/registry.py), [composition](../euskera/models/models.py) |
| `observables` | Radial and three-dimensional diagnostics | [Radial quantities](stationary-solutions/index.md#physical-quantities-definition-and-calculation), [evolution diagnostics](temporal-evolution/index.md#conserved-quantities-and-diagnostics), [averages](radial-averages.md) |
| `io` | Resource planning, saving and reading | [Output guide](output-planning.md), [source](../euskera/io/) |
| `visualization` | Background, spectral and simulation plots | [Plotting guide](visualization.md), [source](../euskera/visualization/) |
| `tools` | Parameter, time-step and supporting utilities | [Source](../euskera/tools/tools.py) |

## Function and class reference

Use the [API policy](api-policy.md) to select a supported entry point and the
[definition and consumer inventory](api-inventory.md) to inspect its exports,
static consumers and proposed cleanup decision. Importability is distinct from
recommended direct use.

Each scientific guide includes a table linking principal routines directly to
source definitions. The generated [package map](package-map.md) lists all modules
and their locally defined public symbols. Consult the [API guide](api.md) for
public usage and configuration, and [architecture](architecture.md) for the
simulation pipeline. Source signatures remain the reference for lower-level routines.

## Maintaining the map

Regenerate the symbol index with `python scripts/generate_package_map.py` after
code changes. Update the scientific guide when a routine's role or contract changes,
and verify documentation links as described in [development](development.md).
