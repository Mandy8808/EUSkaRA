<a id="quickstart"></a>

# Inicio rápido

[English](../quickstart.md) · **Español**

La entrada estable para simulaciones es `euskera.evolve`. La selección de modelos
conserva el formato de diccionario:

```python
import euskera

model_parameters = {
    "gaussian_function": [{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
}

euskera.evolve(
    model_parameters,
    simulation_parameters_update={
        "gridlength": 4.0, "resol": 32, "tmax": 0.1,
    },
    salva_data_update={"address": "runs/quickstart", "save_number": 2},
)
```

Utiliza un directorio de salida propio; los NPZ generados y el archivo
`parameters` no deben añadirse a Git. Los modelos disponibles son `soliton`,
`gaussian_function`, `ell_boson` y `proca`.

Puedes usar configuración tipada para evolución, salida y diagnósticos:

```python
from euskera.evolution import EvolutionConfig
from euskera.io import OutputConfig
from euskera.observables import DiagnosticsConfig

euskera.evolve(
    model_parameters,
    evolution_config=EvolutionConfig(gridlength=4, resol=32, tmax=0.1),
    output_config=OutputConfig(address="runs/quickstart_typed", save_number=2),
    diagnostics_config=DiagnosticsConfig(),
)
```

Esto no cambia el tipo de los parámetros del modelo: `model_parameters` sigue
siendo un diccionario por diseño. Consulta [migración](migration.md),
[simulaciones](simulations.md) y los [notebooks](../../notebooks).
