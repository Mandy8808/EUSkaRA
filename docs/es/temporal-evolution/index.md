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
| `evolve` | Coordinar configuración y run | [evolve.py](../../../euskara/evolution/evolve.py) |
| `Models` | Validar/construir campos | [models.py](../../../euskara/models/models.py) |
| `RealGrid`, `KGrid` | Mallas | [grids.py](../../../euskara/core/grids.py) |
| `Upotential` | Densidad total, autogravedad y central | [potential.py](../../../euskara/evolution/potential.py) |
| `run_evolution` | Elegir integrador | [dispatcher.py](../../../euskara/evolution/integrators/dispatcher.py) |
| `absorbing_step` | Paso completo y pérdidas | [absorbing.py](../../../euskara/evolution/integrators/absorbing.py) |
| `PKP` | Avanzar sin absorción y muestrear | [pkp.py](../../../euskara/evolution/integrators/pkp.py) |
| `Conserv` | Despachar diagnósticos | [simulation_conserv_quant.py](../../../euskara/observables/simulation_conserv_quant.py) |
| `StoreSolution` | Guardar muestras | [save_data.py](../../../euskara/io/save_data.py) |

<a id="conserved-quantities-and-diagnostics"></a>

## Cantidades conservadas y diagnósticos

Integradores en `integrators/`, independientes de `gravity/`. Consulta
[estructura](../architecture.md#evolution-organization) e [imports legacy](../migration.md#evolution-integrator-imports).
`Npar` calcula $N_a=\Delta V\sum_{ijk}|\psi_{a,ijk}|^2$, con
$\Delta V=(\mathrm{gridlength}/\mathrm{resol})^3$, y retorna total/componentes.
`Energ` suma cinética, potencial externo, autogravedad e interacción con volumen.
`Pi` usa derivadas Fourier. [Implementación](../../../euskara/observables/simulation_conserv_quant.py).

| Régimen | $N$ y $N_a$ | Energía $E$ | Momento lineal $P_i$ |
| --- | --- | --- | --- |
| Gravedad periódica sin masa externa, sin absorción | Constantes salvo redondeo en los pasos unitarios | Vigilar la deriva del integrador | Se espera conservación por simetría de traslación. Revisar aliasing y resolución. |
| Gravedad aislada VGF sin masa externa, sin absorción | Mismo balance unitario | Vigilar la deriva y los efectos del dominio finito | Probar la sensibilidad al tamaño de caja y a la frontera. El paso cinético sigue siendo periódico. |
| Masa central fija, sin absorción | Constantes | Incluir la energía del potencial externo estático | La fuerza externa puede cambiar el momento del campo. |
| Absorción con cualquier frontera | Comparar $N(t)+N_{\rm abs}(t)$ con $N(0)$ | El campo restante intercambia energía | La capa puede retirar momento. |

La autointeracción local real con acoplamiento constante mantiene la simetría
de fase. Para $Q(0)\ne0$ registra $(Q(t)-Q(0))/|Q(0)|$. Usa diferencias
absolutas si el valor inicial es nulo o muy pequeño. En una salida tardía,
indica el primer instante disponible y usa el mismo origen para la pérdida
acumulada en `absorption_history.csv`. Una deriva pequeña por sí sola no
demuestra convergencia. Repite el cálculo variando malla, caja y paso temporal.
El diagnóstico de momento angular es opcional.

<a id="linear-momentum-in-a-boosted-collision"></a>

### Momento lineal en una colisión con velocidad común

Dos solitones en fase, ambos en el estado base, parten de $x=-10$ y $x=10$
con $v_x=0.55$ y $v_x=-0.25$, respectivamente. Al sumar una velocidad
común de $0.15$, el momento total inicial es distinto de cero. En una
colisión frontal simétrica, los errores de signo opuesto pueden cancelarse.
Ambas simulaciones usan gravedad periódica, $L=64$, autointeracción nula,
sin masa central ni absorción.

Se usó [interpolación lineal de amplitudes](../simulations.md#muestreo-de-amplitudes-radiales)
con `dr=0.005` y `Plim=8`. Para comparar, la [serie del método anterior](../../../notebooks/momentum_study/boosted_collision_left.csv)
usa `radial_interpolation="left"`. Al cambiar de malla, la diferencia absoluta
de $N(0)$ fue $2.17\times10^{-8}$ con `linear` y $7.21\times10^{-3}$ con `left`.

EUSkaRA 2.0 realizó 640 pasos de $\Delta t=0.0625$. En cada uno de los
81 instantes guardados $t_j=j/2$ calculamos
$\epsilon_P(t_j)=\lVert\mathbf{P}(t_j)-\mathbf{P}(0)\rVert_2/N(0)$.
Esta deriva tiene unidades de velocidad. En cada malla usamos el momento
y el número de partículas iniciales medidos en esa misma simulación.

| Malla | Máximo de $\epsilon_P$ | Instante del máximo | $\epsilon_P(40)$ |
| --- | ---: | ---: | ---: |
| $96^3$ | $5.171\times10^{-3}$ | $28.5$ | $4.996\times10^{-3}$ |
| $128^3$ | $3.877\times10^{-4}$ | $18.5$ | $3.636\times10^{-4}$ |

El máximo entre las muestras disminuyó por un factor de 13.34 a paso
temporal fijo. La deriva relativa máxima de la energía aumentó ligeramente,
de $3.05\times10^{-3}$ a $3.42\times10^{-3}$.
La comparación muestra la sensibilidad a la resolución
espacial en esta colisión. Dos mallas no permiten establecer un orden de
convergencia ni aislar el origen de la deriva. En ambas simulaciones, una
suma independiente en Fourier mediante la identidad de Parseval reprodujo
cada componente de `Pi` en $t=0$ y $t=40$ con diferencias inferiores a $10^{-12}$.

Consulta los [parámetros de reproducción](../../../notebooks/momentum_study/README.md)
y las [series temporales de los diagnósticos](../../../notebooks/momentum_study/boosted_collision.csv).

<a id="angular-momentum"></a>

### Momento angular

Activa `Ji=True` para calcular $\mathbf J=\mathbf L+\mathbf S$ respecto al
centro de la caja. Pasa `diagnostics` a `evolve` mediante `diagnostics_config`.
Para el guardado selectivo incluye `rule` en `OutputConfig(rules=[rule], ...)`.
La salida clásica utiliza `save_energies`. Ambos formatos devuelven tres
arreglos reales de forma `(nt, 3)` en el orden $x,y,z$.

```python
import euskara as eu

diagnostics = eu.DiagnosticsConfig(Pi=True, Ji=True)
rule = eu.SaveRule("diagnostics", ["Pi", "Ji"], save_initial=True)

def angular_history(run):
    result = eu.read_output(run, "save_energies_Ji")
    data = result["data"]
    return result["time"], data["orbital_momentum"], data["spin"], data["angular_momentum"]
```

El término orbital integra el producto vectorial de la posición con la
corriente que utiliza `Pi`. Ambos diagnósticos comparten las derivadas
espectrales en los instantes comunes. En una base cartesiana dextrógira
el término intrínseco es
$\mathbf S=-i\int\boldsymbol\psi^*\times\boldsymbol\psi\,d^3x$.
Para calcularlo basta el campo complejo, sin indicar la polarización.

| Entrada con `field_representation="auto"` | Interpretación |
| --- | --- |
| `proca` | Vector cartesiano de tres componentes |
| `ell_boson`, incluido $\ell=1$ | Multiplete escalar, $\mathbf S=0$ |
| Modelo genérico o arreglo suelto | Tres componentes se interpretan como vector cartesiano. Para cualquier otra cantidad de componentes se asumen campos escalares. |

Para tres escalares independientes en un modelo genérico, usa
`EvolutionConfig(field_representation="scalar")`. La convención de la tabla
para tripletes genéricos se aplica a `Ji` y `Si`. Con `Ji=False`, un triplete sin
declaración conserva `"auto"`. Usa `"vector"` para componentes cartesianas conocidas.
La evolución registra la representación del modelo incluso con `Ji` desactivado
y rechaza declaraciones incompatibles antes de escribir archivos.
El [análisis del remanente](../analysis.md) utiliza esa representación.
Si una componente cartesiana se anula, conserva su arreglo
de ceros. Al analizar un volumen guardado, pasa la representación registrada a
`eu.Ji(psi, gridlength, field_representation=..., origin=(0, 0, 0))`.
Usa `eu.Li` o `eu.Si` para obtener una sola contribución. Un plano de densidad
es insuficiente.

Al trasladar el origen en $\mathbf a$ dentro del mismo sistema de coordenadas,
el término orbital cambia en $-\mathbf a\times\mathbf P$. Una caja periódica
cúbica carece de simetría rotacional continua. Comprueba el tamaño de caja y
la materia cerca de las caras, además de la malla y del paso temporal.
La absorción puede retirar momento angular. En el [estudio de colisión
descentrada](../../../notebooks/angular_momentum_study/README.md), al pasar
de $L=48$ a $L=60$ con $\Delta x=0.75$ y $\Delta t=0.0625$ fijos, el máximo
muestreado de $\lVert\mathbf J(t)-\mathbf J(0)\rVert_2/N(0)$ bajó de 0.00958
a 0.00306. La comparación corresponde al estado inicial y al intervalo estudiados.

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
y [manual](../../../references/EUSkaRA_manual.pdf) incluyen corrección. Consulta
[normalizaciones](../theory/conventions.md). [Pruebas de fase](../../../tests/test_evolution_phase_convention.py)
cubren cinética, potencial, interacción, backends, absorción cero y cadencias.
