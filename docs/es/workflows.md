<a id="practical-workflows"></a>

# Workflows prácticos

[English](../workflows.md) · **Español**

La [guía de código](code-guide/index.md) explica funciones, ejemplos completos y
contratos antes de empezar un notebook de investigación.

<a id="complete-experiment"></a>

## Una estrella a través de los tres cálculos

Abre [00_complete_scientific_workflow.ipynb](../../notebooks/workflows/00_complete_scientific_workflow.ipynb)
con el kernel donde instalaste EUSkaRA. Desde el repositorio con Git LFS,
estos comandos descargan solo el cuaderno e instalan sus dependencias.

```bash
python scripts/fetch_data.py workflow
python -m pip install -e ".[notebooks]"
```

Ejecuta todas las celdas en orden. El cuaderno calcula el estado fundamental
de Proca con polarización lineal y sin autointeracción. Usa la misma solución
para obtener el espectro en $J=0$ e iniciar una evolución perturbada en
$40^3$ puntos. Cada ejecución crea una carpeta en `runs/workflows/complete/`.
El [manual en español](../../references/EUSkaRA_manual.pdf) explica los resultados en las páginas 26–27.

| Archivo | Qué revisar |
| --- | --- |
| `equilibrium.npz` y `mode.npz` | Perfil sin perturbar en unidades de evolución y autovector longitudinal en unidades del fondo. |
| `evolution/run_metadata.json` y `evolution/input_profiles.npz` | Parámetros efectivos, versión, sumas de comprobación y tablas iniciales perturbadas. |
| `density_and_spectrum.png` y `summary.json` | El pico de densidad en $0.38965$ y el modo en $0.41049$ distan unos $0.21$ bins. La frecuencia de fase con signo tiene otra interpretación. |
| `remnant/ranking.csv` y `remnant/stability.csv` | Compara los ajustes de densidad y las dos ventanas del núcleo. Esta simulación corta deja indeterminada la tasa de relajación. |

Para reutilizar la simulación, copia el `RUN_PATH` impreso en los
[cuadernos de análisis](analysis.md). Si prolongas la observación, duplica
la duración y el número de guardados. Comprueba la convergencia espacial
y temporal antes de extraer conclusiones físicas.

<a id="start-from-a-notebook"></a>

## Empezar con un notebook

Copia un [notebook](../../notebooks) y cambia parámetros físicos/numéricos necesarios,
conservando formas y salida. Hay construcción de perfiles, simulaciones Gaussianas,
solitones, ell/Proca, colisiones/multifrecuencia, visualización y frecuencias.

<a id="configure-output-explicitly"></a>

## Configurar salida explícitamente

Para reproducir, fija dirección y cadencia:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

evolution = EvolutionConfig(gridlength=10, resol=128, tmax=1)
save_config = OutputConfig(
    address="runs/my_experiment", save_number=20,
    data_save={"grid": True, "save_rho": True, "save_psi": False,
               "save_phi": False, "save_energies": True},
)
diagnostics = DiagnosticsConfig()
```

Pasa `save_config` por `output_config`, y las otras por `evolution_config` y
`diagnostics_config` a `euskara.evolve`. Guarda configuración junto a resultados.

<a id="select-conserved-quantities"></a>

## Elegir cantidades conservadas

Defaults incluyen partículas/energía. Puedes habilitar diagnósticos adicionales:

```python
diagnostics = DiagnosticsConfig(Pi=True, Frequency=True)
```

Pasa por `diagnostics_config`; habilita los costosos solo si los necesitas,
especialmente a alta resolución. También se admite `comp_conserv_update`.

<a id="optional-fourier-acceleration"></a>

## Aceleración Fourier opcional

NumPy es fallback. Instala dependencia opcional:

```bash
python -m pip install ".[fftw]"
```

Sin pyFFTW se avisa y sigue con NumPy. FFmpeg es separado, solo para video.

<a id="validate-a-change"></a>

## Validar cambios

Desde raíz:

```bash
python -m pytest
python -m compileall euskara
```

Comprobación ligera API:

```python
import euskara
from euskara.backgrounds import system

assert callable(euskara.evolve)
assert callable(system)
```

Suite incluye evolución Gaussiana determinista corta con configuración tipada
y salida temporal pytest. Comprueba potencial/densidad finitos, norma discreta,
RHS/perfiles/observables de uno y varios campos. Son pruebas pequeñas, no estudios
físicos. Cobertura notebook es ligera: celdas equivalentes de preparación/API,
no notebooks pesados completos. Para gráficos de fondos importa visualización;
usa backend Matplotlib `Agg` en automatización.
