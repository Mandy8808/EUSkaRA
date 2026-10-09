[Inicio](../index.md) · [Estructura](../package-structure.md)

<a id="temporal-evolution"></a>

# Evolución temporal

[English](../../temporal-evolution/index.md) · **Español**

Prepara un campo tridimensional, evoluciona y examina diagnósticos/salidas.
El [recorrido de código](../code-guide/evolution.md) conecta preparación,
integración y almacenamiento, contratos y ejemplo completo.

<a id="quick-start"></a>

## Inicio rápido

Sigue [simulación mínima](../quickstart.md) o [Gaussiana (original)](../../../notebooks/workflows/gaussian_simulation.ipynb).
[Visualización (original)](../../../notebooks/workflows/visualize_generated_data.ipynb) y
[salida selectiva (original)](../../../notebooks/workflows/selective_output.ipynb) muestran
inspección y selección de resultados.

<a id="theory-and-numerical-methods"></a>

## Teoría y métodos numéricos

[Workflow](../workflows/simulation.md) y [arquitectura](../architecture.md)
introducen modelos, Fourier y separación de operadores. Gravedad periódica es
default con modo cero fijado. [VGF aislado (EN, estudio especializado)](../../temporal-evolution/gravity-solvers.md) usa cuadratura
libre. PKP alterna potencial espacial/cinética Fourier e interacción configurada.
La guía de gravedad muestra parámetros, Upotential, preparación única y
actualizaciones repetidas. En ambas fases admite pyFFTW/NumPy.

<a id="optional-absorbing-boundaries"></a>

## Fronteras absorbentes opcionales

[Absorción (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md) explica apertura/cierre, combinación de
kicks, cambios por amortiguación y su aplicación en cada paso, no solo al guardar.
Los diagramas azules identifican ruta absorbente. Desactivada por defecto;
elige perfil/esquema en `EvolutionConfig`. [Ejemplo (original)](../../../notebooks/workflows/absorbing_boundaries.ipynb).
Gravedad se elige independientemente. Consulta [salida y balance (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for).

Calibra con [reflexión (original)](../../../notebooks/workflows/absorber_reflection_calibration.ipynb)
y [autogravedad (original)](../../../notebooks/workflows/absorber_self_gravity_calibration.ipynb).
[Estado de preparación (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md#calibration-notebooks-and-readiness)
separa implementación y validación física pendiente. [Convergencia manual (original)](../../../notebooks/workflows/absorber_convergence_study.ipynb)
prepara refinamientos de solitón perturbado. [Análisis de avisos (original)](../../../notebooks/workflows/absorber_warning_analysis.ipynb)
lee resultados con tolerancias editables; consulta [definiciones (EN, estudio especializado)](../../temporal-evolution/absorbing-boundaries.md#advisory-warnings-and-user-controlled-tolerances).
[Incidencia 3D (original)](../../../notebooks/workflows/absorber_incidence_3d.ipynb) ofrece caras,
aristas, esquinas y oblicuos, campos/corrientes analíticos y refinamientos. Run
inicial de 12 casos completo; consulta [resultados y recomendaciones (ES)](../../reports/absorber-3d-report-es.md),
disponibles en ambos idiomas. Los estudios especializados conservan su idioma original.

<a id="implementation"></a>

## Implementación

```mermaid
flowchart LR
    C[Configuración] --> M[Modelos y mallas]
    M --> P[Campo y potencial iniciales]
    P --> R{¿Absorción habilitada?}
    R -->|No| T[Integrador PKP original]
    R -->|Sí| A[Integrador absorbente]
    T --> D[Diagnósticos]
    T --> S[Campos guardados]
    A --> D
    A --> S
    A --> B[Balance acumulado de masa]
    classDef added fill:#DBEAFE,stroke:#2563EB,color:#172554;
    class A,B added;
    S --> V[Lectura y visualización]
```

Paso conceptual: medio potencial, cinética Fourier, recalcular densidad/potencial,
medio potencial. PKP combina kicks contiguos y cierra antes de muestrear.
Absorbente completa kicks y amortiguación antes de salida; guardar no añade pasos.

| Rutina | Papel | Fuente |
| --- | --- | --- |
| `evolve` | Coordinar configuración y run | [evolve.py](../../../euskera/evolution/evolve.py) |
| `Models` | Validar/construir campos | [models.py](../../../euskera/models/models.py) |
| `RealGrid`, `KGrid` | Mallas | [grids.py](../../../euskera/core/grids.py) |
| `Upotential` | Densidad total, autogravedad y central | [potential.py](../../../euskera/evolution/potential.py) |
| `run_evolution` | Elegir integrador | [dispatcher.py](../../../euskera/evolution/integrators/dispatcher.py) |
| `absorbing_step` | Paso completo y pérdidas | [absorbing.py](../../../euskera/evolution/integrators/absorbing.py) |
| `PKP` | Avanzar sin absorción y muestrear | [pkp.py](../../../euskera/evolution/integrators/pkp.py) |
| `Conserv` | Despachar diagnósticos | [simulation_conserv_quant.py](../../../euskera/observables/simulation_conserv_quant.py) |
| `StoreSolution` | Guardar muestras | [save_data.py](../../../euskera/io/save_data.py) |

<a id="conserved-quantities-and-diagnostics"></a>

## Cantidades conservadas y diagnósticos

Integradores en `integrators/`, independientes de `gravity/`. Consulta
[estructura](../architecture.md#evolution-organization) e [imports legacy](../migration.md#evolution-integrator-imports).
`Npar` calcula $N_a=\Delta V\sum_{ijk}|\psi_{a,ijk}|^2$, con
$\Delta V=(\mathrm{gridlength}/\mathrm{resol})^3$, y retorna total/componentes.
`Energ` suma cinética, potencial externo, autogravedad e interacción con volumen.
`Pi` usa derivadas Fourier. [Implementación](../../../euskera/observables/simulation_conserv_quant.py).
`Ji` no implementado, se rechaza.

Compara cambios relativos si inicial no cero, absolutos si cero. Conservación
depende de ecuaciones/potencial externo. Con absorción compara masa restante
más absorbida acumulada con inicial en CSV; restante sola debe disminuir.
Deriva pequeña no prueba convergencia espacial/temporal.

<a id="outputs-and-visualization"></a>

## Salidas y visualización

- [Configuración y almacenamiento](../simulations.md).
- [Recursos y lectores](../output-planning.md).
- [Guardado selectivo](../selective-output.md).
- [Visualización](../visualization.md).
- [Promedios angulares/temporales](../radial-averages.md).

<a id="validation"></a>

## Validación

[Convergencia](../../../tests/test_convergence.py), [energía cinética](../../../tests/test_kinetic_energy.py),
[regresiones científicas](../../../tests/test_scientific_regressions.py) y
[desarrollo](../development.md). La [revisión de experimentos (EN)](../../reports/absorption-workflow-review.md)
separa convergencia, efectos absorbentes y prueba inicial 3D con límites de
calibración. Consulta [análisis (original)](../../../notebooks/analysis/README.md).

<a id="six-soliton-halo-comparison"></a>

## Comparación de halo de seis solitones

[Estudio manual (original)](../../../notebooks/absorbing_boundary_study/README.md): tres
simulaciones comparables (periódica, tanh, polinómica) y notebook comparativo.
Preserva campos iniciales, guarda onda completa para flujos por cara y compara
masa, energía, momento, perfiles y videos sincronizados. Preparados, todavía sin
ejecutar; halo y parámetros necesitan validación física/numérica.
La [guía de análisis](../analysis.md) conecta cinco entradas a resultados.

<a id="progress-display"></a>

### Progreso

Ambas rutas muestran barra después de cada paso, también con `info=False`.
Porcentaje=pasos completos/total. Salida inmediata; `info=True` añade tiempos.
Preparación de campos, planes y kernels VGF sucede antes de esa barra.

<a id="time-and-phase-convention"></a>

## Convención temporal y de fase

$$i\partial_t\psi_a=\left[-\frac12\nabla^2+\phi+\frac{\lambda}{2}\rho\right]\psi_a,
\qquad\rho=\sum_a|\psi_a|^2.$$

Un modo Fourier con V constante evoluciona como `exp(-i*(k_squared/2+V)*t)`;
medio kick `exp(-i*dt*V/2)`. Ambas rutas usan ese signo. Absorción amortigua,
no invierte fase. Se corrigió `-i` a `+i` en [fuente teórica](../../../references/main.tex)
sin cambiar integradores. [Derivación regenerada](../../../references/SP_system.pdf)
y [manual](../../../references/Euskera_manual.pdf) incluyen corrección. Consulta
[normalizaciones](../theory/conventions.md). [Pruebas de fase](../../../tests/test_evolution_phase_convention.py)
cubren cinética, potencial, interacción, backends, absorción cero y cadencias.
