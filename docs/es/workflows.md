<a id="practical-workflows"></a>

# Workflows prácticos

[English](../workflows.md) · **Español**

La [guía de código](code-guide/index.md) explica funciones, ejemplos completos y
contratos antes de empezar un notebook de investigación.

<a id="start-from-a-notebook"></a>

## Empezar con un notebook

Copia un [notebook](../../notebooks) y cambia parámetros físicos/numéricos necesarios,
conservando formas y salida. Hay construcción de perfiles, simulaciones Gaussianas,
solitones, ell/Proca, colisiones/multifrecuencia, visualización y frecuencias.

<a id="configure-output-explicitly"></a>

## Configurar salida explícitamente

Para reproducir, fija dirección y cadencia:

```python
from euskera.evolution import EvolutionConfig
from euskera.io import OutputConfig
from euskera.observables import DiagnosticsConfig

evolution = EvolutionConfig(gridlength=10, resol=128, tmax=1)
save_config = OutputConfig(
    address="runs/my_experiment", save_number=20,
    data_save={"grid": True, "save_rho": True, "save_psi": False,
               "save_phi": False, "save_energies": True},
)
diagnostics = DiagnosticsConfig()
```

Pasa `save_config` por `output_config`, y las otras por `evolution_config` y
`diagnostics_config` a `euskera.evolve`. Guarda configuración junto a resultados.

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
python -m compileall euskera
```

Comprobación ligera API:

```python
import euskera
from euskera.backgrounds import system

assert callable(euskera.evolve)
assert callable(system)
```

Suite incluye evolución Gaussiana determinista corta con configuración tipada
y salida temporal pytest. Comprueba potencial/densidad finitos, norma discreta,
RHS/perfiles/observables de uno y varios campos. Son pruebas pequeñas, no estudios
físicos. Cobertura notebook es ligera: celdas equivalentes de preparación/API,
no notebooks pesados completos. Para gráficos de fondos importa visualización;
usa backend Matplotlib `Agg` en automatización.
