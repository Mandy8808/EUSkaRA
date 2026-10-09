<a id="dynamical-simulation-workflow"></a>

# Workflow de simulación dinámica

[English](../../workflows/simulation.md) · **Español**

Evoluciona una configuración inicial tridimensional. Es independiente del flujo
radial, aunque un perfil calculado puede construir el modelo inicial.

```mermaid
flowchart LR
    Config[Configuración de simulación]
    Model[Modelo inicial]
    Grid[Mallas reales y Fourier]
    Potential[Potencial inicial]
    Evolution[Evolución por separación de operadores]
    Diagnostics[Cantidades conservadas]
    Output[Datos guardados]
    Analysis[Análisis y gráficos]

    Config --> Model
    Config --> Grid
    Model --> Grid
    Grid --> Potential
    Potential --> Evolution
    Evolution --> Diagnostics
    Evolution --> Output
    Output --> Analysis
```

Objetos principales de configuración pública:

```python
from euskera import DiagnosticsConfig, EvolutionConfig, OutputConfig
```

| Responsabilidad | Espacio de nombres |
| --- | --- |
| Mallas y primitivas | `euskera.core` |
| Modelos iniciales | `euskera.models` |
| Evolución y potencial | `euskera.evolution` |
| Diagnósticos | `euskera.observables` |
| Guardado y lectura | `euskera.io` |
| Gráficos | `euskera.visualization` |

Usa primero fondos si necesitas construir numéricamente un perfil radial.
Un modelo analítico puede usarse directamente.

<a id="optional-absorbing-layer"></a>

## Capa absorbente opcional

Configúrala en `EvolutionConfig`. La [guía de absorción (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md)
explica secuencia, perfiles, parámetros y balance guardado. El
[notebook (original)](../../../notebooks/workflows/absorbing_boundaries.ipynb) ejecuta un caso
pequeño y lee resultados. Absorción actúa cada paso; guardar solo selecciona lo
registrado. La gravedad periódica/VGF aislada se elige por separado; consulta
[gravedad (EN, estudio especializado)](../../temporal-evolution/gravity-solvers.md).

<a id="output-by-variable-geometry-and-time"></a>

## Salida por variable, geometría y tiempo

Consulta [salida selectiva](../selective-output.md): `SaveRule`, `All`, `Last`,
`TimeRange`, `Final`, diagnósticos independientes, planos/ejes y coordenadas reales.
