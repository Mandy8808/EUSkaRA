# Quickstart

**English** · [Español](es/quickstart.md)

The stable simulation entry point is `euskara.evolve`. Model selection keeps
the existing dictionary format:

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
        "gridlength": 4.0, "resol": 32, "tmax": 0.1,
    },
    salva_data_update={"address": "runs/quickstart", "save_number": 2},
)
```

Use a dedicated output directory; generated NPZ files and the `parameters`
file should not be committed. The available model names are `soliton`,
`gaussian_function`, `ell_boson` and `proca`.

Typed settings can be used for evolution, output and diagnostics:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

euskara.evolve(
    model_parameters,
    evolution_config=EvolutionConfig(gridlength=4, resol=32, tmax=0.1),
    output_config=OutputConfig(address="runs/quickstart_typed", save_number=2),
    diagnostics_config=DiagnosticsConfig(),
)
```

This does not type model parameters: `model_parameters` remains a dictionary
by design. See [migration](migration.md), [simulations](simulations.md), and
the [notebooks](../notebooks/).
