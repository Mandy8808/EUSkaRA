<a id="quickstart"></a>

# Inicio rápido

[English](../quickstart.md) · **Español**

<a id="from-initial-condition-to-figure"></a>

## De la condición inicial a una figura

En un directorio con permisos de escritura, elige una ruta de salida nueva.
El ejemplo solo necesita el paquete instalado.

```bash
python -m euskara.quickstart runs/example
```

Abre `runs/example/density.png`. Las curvas muestran la densidad sobre el eje
$x$ en $t=0$ y $t=0.5$. El ejemplo parte de $\psi=\exp(-r^2/2)$ en una malla
$25^3$ de lado 12, con gravedad periódica y sin absorción. Guarda 17 muestras.
Comprueba el corte inicial $\rho(x,0,0)=\exp(-x^2)$ y exige una deriva relativa
máxima de la norma inferior a $10^{-10}$. Debes obtener $N(0)\simeq5.568328$.
Esta prueba verifica la instalación y la lectura de la salida. La convergencia
física exige variar la malla, el dominio y el paso temporal.
Consulta [el código](../../euskara/quickstart.py) y el
[análisis de frecuencias](analysis.md#frequency-probes). El ejemplo también guarda volúmenes de densidad para el [análisis del núcleo](analysis.md#postprocessing).

<a id="python-configuration"></a>

## Configuración en Python

La entrada estable para simulaciones es `euskara.evolve`. La selección de modelos
conserva el formato de diccionario:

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

Utiliza un directorio de salida propio; los NPZ generados y el archivo
`parameters` no deben añadirse a Git. Los modelos disponibles son `soliton`,
`gaussian_function`, `ell_boson` y `proca`.

Puedes usar configuración tipada para evolución, salida y diagnósticos:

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

Esto no cambia el tipo de los parámetros del modelo: `model_parameters` sigue
siendo un diccionario por diseño. Consulta [migración](migration.md),
[simulaciones](simulations.md) y los [notebooks](../../notebooks).
