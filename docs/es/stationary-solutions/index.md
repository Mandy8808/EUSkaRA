[Inicio](../index.md) · [Estructura](../package-structure.md)

<a id="stationary-solutions"></a>

# Soluciones estacionarias

[English](../../stationary-solutions/index.md) · **Español**

Para construir perfiles, consulta [disparo, ajuste y colocación](../workflows/background-fitting.md) con amplitudes, números de partículas o condiciones mixtas.

Construye perfiles radiales, selecciona una familia y evalúa cantidades físicas
antes de usar el perfil en estabilidad o evolución. El [recorrido de fondos](../code-guide/backgrounds.md)
explica estado, shooting, retornos y transferencia entre pipelines.

<a id="quick-start"></a>

## Inicio rápido

Empieza por el [notebook de perfiles (original)](../../../notebooks/workflows/background_profile.ipynb):
integración, observables y gráficos. Es un problema inicial pequeño, no una
solución ligada convergida. Para construir soluciones sigue los notebooks
[lineal (original)](../../../notebooks/backgrounds/profile_linear.ipynb),
[radial (original)](../../../notebooks/backgrounds/profile_radial.ipynb) o
[multifrecuencia (original)](../../../notebooks/backgrounds/profile_multifrequency.ipynb).
Consulta [dependencias (original)](../../../notebooks/workflows/README.md).

<a id="theory-and-numerical-methods"></a>

## Teoría y métodos numéricos

- [Teoría de fondos](../theory/background-solutions.md): ecuaciones, familias y fronteras.
- [Contexto de fondos](../backgrounds.md): referencias y módulos.
- [Shooting](../workflows/background-shooting.md): frecuencias y nodos.
- [Fitting](../workflows/background-fitting.md) y [corrección de frontera](../methods/boundary-value-method.md).

<a id="implementation"></a>

## Implementación

```mermaid
flowchart TD
    A[Amplitudes e intervalos] --> S[Disparo]
    S --> F[Ajuste de Newton]
    F --> P[Perfiles]
    S -. Semilla .-> C[Colocación]
    I[Perfil inicial y restricciones] --> C
    C --> P
    P --> D[Control de nodos y masas]
```

El orden exacto y las etapas opcionales dependen del notebook y la familia.
La tabla ofrece navegación equivalente si el visor no admite enlaces de diagramas.

| Rutina | Papel | Implementación |
| --- | --- | --- |
| `system` | Ecuaciones radiales | [Fuente](../../../euskara/backgrounds/systems.py) |
| `solvers.shooting` | Selección de rama | [Fuente](../../../euskara/backgrounds/solvers/shooting.py) |
| `solvers.fitting` | Corrección por sensibilidades | [Fuente](../../../euskara/backgrounds/solvers/fitting.py) |
| `solvers.collocation` | Condiciones de contorno e integrales | [Fuente](../../../euskara/backgrounds/solvers/collocation.py) |
| `BackgroundResult` | Perfiles y diagnósticos | [Fuente](../../../euskara/backgrounds/solvers/result.py) |
| `profilesFromSolut` | Extraer perfiles | [Fuente](../../../euskara/backgrounds/profiles.py) |
| `fitting` | Corrección de frontera | [Fuente](../../../euskara/backgrounds/fitting.py) |
| `extend` | Extensión | [Fuente](../../../euskara/backgrounds/asymptotics.py) |
| `load_profile` | Perfiles físicos, conversión y lectura de condiciones iniciales | [initial_data.py](../../../euskara/backgrounds/initial_data.py) |
| `massVal` | Integral de masa | [Fuente](../../../euskara/observables/background_conserv_quant.py) |
| `energEng` | Autovalor energético | [Fuente](../../../euskara/observables/background_conserv_quant.py) |

<a id="physical-quantities-definition-and-calculation"></a>

## Cantidades físicas: definición y cálculo

Para radios `r` y suma de módulos cuadrados `sigtot`, `massVal` calcula

$$M=\mathrm{fac}\int_{r_{min}}^{r_{max}}r^{2(\gamma+1)}\mathrm{sigtot}(r)\,dr.$$

Por defecto `fac=4*pi`. Todos los imports públicos reciben densidad: usa
`np.abs(s)**2`, o suma de módulos cuadrados de componentes independientes.
Para un multiplete reducido usa `gamma=ell` con `abs(f)**2`.
`gamma=1` corresponde a la polarización radial de amplitud física `r*s(r)`.
Una densidad ya física usa `gamma=0`, también tras convertir un campo radial.
Por defecto interpola e integra adaptativamente. `integrationMetho="simpson"`
o `"trapezoid"` integran muestras; `"trapz"` es alias. Métodos desconocidos
se rechazan. Consulta [migración](../migration.md#radial-mass-one-density-contract).
Es integral de dominio finito: varía radio exterior y resolución al validar.

`energEng` calcula $V_0-\int r^{2\gamma+1}\mathrm{sigtot}(r)\,dr$ en el
intervalo suministrado. Ese autovalor es distinto del funcional de `Tf`, `Ff`
y `EnFuncion` del mismo módulo.

<a id="validation-and-next-steps"></a>

## Validación y pasos siguientes

Comprueba frontera, nodos y convergencia radial. Consulta [pruebas de fitting](../../../tests/test_background_fitting.py)
y [workflows científicos](../../../tests/test_scientific_workflows.py).
Continúa a [estabilidad](../spectral-stability/index.md) o usa un perfil apropiado
para [evolución](../temporal-evolution/index.md), aplicando las [convenciones](../theory/conventions.md).

El [ejemplo de empalme](../../../notebooks/backgrounds/05_asymptotic_matching.ipynb) compara la cola numérica y la analítica, mide la variación de partículas e inicializa un campo 3D. Consulta la [derivación y los criterios](../workflows/background-fitting.md).

Para un multiplete escalar sin autointeracción, consulta [fondos ℓ-bosón y sus tres normalizaciones](../workflows/background-fitting.md#ell-boson-backgrounds).
