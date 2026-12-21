[Inicio](index.md)

<a id="package-structure"></a>

# Estructura del paquete

[English](../package-structure.md) · **Español**

La [guía de código](code-guide/index.md) complementa este mapa con contratos,
ejemplos completos y extensión. Flechas indican flujo conceptual y servicios
compartidos, no todos los imports. Perfiles estacionarios son entradas opcionales
a evolución; Gaussianas se construyen independientemente.

```mermaid
flowchart TD
    B[Soluciones estacionarias: backgrounds] --> S[Estabilidad espectral: spectral]
    B -. perfil .-> M[Campos iniciales: models]
    M --> E[Evolución temporal: evolution]
    G[Mallas: core] --> M
    G --> E
    B --> O[Cantidades físicas: observables]
    E --> O
    E --> I[Almacenamiento y lectores: io]
    B --> V[Visualización]
    S --> V
    I --> V
    I --> P[Posprocesamiento]
    P --> V
    click B "https://github.com/Mandy8808/EUSkaRA/blob/main/docs/es/stationary-solutions/index.md" "Stationary solutions"
    click S "https://github.com/Mandy8808/EUSkaRA/blob/main/docs/es/spectral-stability/index.md" "Spectral stability"
    click E "https://github.com/Mandy8808/EUSkaRA/blob/main/docs/es/temporal-evolution/index.md" "Temporal evolution"
    click M "https://github.com/Mandy8808/EUSkaRA/blob/main/euskara/models/registry.py" "Model definitions"
    click G "https://github.com/Mandy8808/EUSkaRA/blob/main/euskara/core/grids.py" "Grid implementation"
    click O "https://github.com/Mandy8808/EUSkaRA/blob/main/euskara/observables/__init__.py" "Observables exports"
    click I "https://github.com/Mandy8808/EUSkaRA/blob/main/euskara/io/__init__.py" "I/O exports"
    click P "https://github.com/Mandy8808/EUSkaRA/blob/main/docs/es/analysis.md" "Posprocesamiento"
    click V "https://github.com/Mandy8808/EUSkaRA/blob/main/euskara/visualization/__init__.py" "Visualization exports"
```

Mermaid usa URLs GitHub completas para no resolver rutas fuera del documento.
La tabla permite navegación local y visores sin diagramas interactivos.

| Namespace | Responsabilidad | Explicación e implementación |
| --- | --- | --- |
| `backgrounds` | Sistemas, shooting, fitting, perfiles | [Guía](stationary-solutions/index.md), [fuente](../../euskara/backgrounds) |
| `spectral` | Chebyshev, bloques, autovalores | [Guía](spectral-stability/index.md), [fuente](../../euskara/spectral) |
| `evolution` | Potencial y pasos temporales | [Guía](temporal-evolution/index.md), [fuente](../../euskara/evolution) |
| `core` | Mallas espaciales/Fourier | [Rutinas](../../euskara/core/grids.py) |
| `models` | Campos iniciales y definiciones | [API](api.md#initial-models), [registro](../../euskara/models/registry.py), [composición](../../euskara/models/models.py) |
| `observables` | Diagnósticos radiales/3D | [Radiales](stationary-solutions/index.md#physical-quantities-definition-and-calculation), [evolución](temporal-evolution/index.md#conserved-quantities-and-diagnostics), [promedios](radial-averages.md) |
| `postprocessing` | Perfiles, radios, espectros y ajustes de fondos | [Guía](analysis.md#postprocessing), [fuente](../../euskara/postprocessing/) |
| `io` | Recursos, escritura, lectura | [Salida](output-planning.md), [fuente](../../euskara/io) |
| `visualization` | Gráficos | [Guía](visualization.md), [fuente](../../euskara/visualization) |
| `tools` | Parámetros, tiempo y auxiliares | [Fuente](../../euskara/tools/tools.py) |

<a id="function-and-class-reference"></a>

## Referencia de funciones y clases

Usa [política API](api-policy.md) para elegir entradas y [inventario (referencia compartida, EN)](../api-inventory.md)
para exportaciones, consumidores y limpieza propuesta. Poder importar no equivale
a uso recomendado. Cada área enlaza rutinas a fuentes. El [mapa generado (referencia compartida, EN)](../package-map.md)
lista módulos y símbolos públicos locales. Consulta [API](api.md) y
[arquitectura](architecture.md). Firmas fuente son referencia de bajo nivel.

<a id="maintaining-the-map"></a>

## Mantener el mapa

Regenera con `python scripts/generate_package_map.py` tras cambiar código.
Actualiza área científica si cambia responsabilidad/contrato y comprueba enlaces
según [desarrollo](development.md).
