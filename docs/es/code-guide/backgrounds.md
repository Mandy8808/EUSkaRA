<a id="background-pipeline-central-values-to-radial-profiles"></a>

# Pipeline de fondos: valores centrales a perfiles radiales

[English](../../code-guide/backgrounds.md) · **Español**

[Guía de código](index.md) · [Soluciones estacionarias](../stationary-solutions/index.md)

Un cálculo de fondo resuelve un problema de frontera radial. Integrar un valor
central arbitrario produce un perfil, pero no demuestra que sea la solución
estacionaria buscada. Shooting y, opcionalmente, corrección de frontera seleccionan
los valores centrales antes del muestreo y la extensión asintótica.

```mermaid
flowchart TD
    P[Amplitudes centrales e intervalos de potencial] --> S[MultFreq_solveG2]
    S --> R[solve_ivp con systemMultifrequency]
    R --> E[Ceros de amplitudes y derivadas]
    E --> U[Actualizar intervalo del campo activo]
    U --> R
    E --> C[Potenciales centrales y radio exterior seleccionados]
    C --> F[Fitting opcional por sensibilidades]
    F --> D[profilesFromSolut]
    C --> D
    D --> Q[Diagnósticos de masa y energía]
    D --> X[Extensión asintótica e interpolación opcionales]
```

<a id="responsibilities-and-contracts"></a>

## Responsabilidades y contratos

| Etapa | Fuente y función | Contrato de datos |
| --- | --- | --- |
| Ecuaciones radiales | [systems.py](../../../euskara/backgrounds/systems.py), `systemMultifrequency` | `y` tiene `4*C` entradas: alterna `f_i, df_i` para todos los campos, después `u_i, du_i`. `arg=(C,LambT,gamma)`; devuelve derivadas en ese orden. Varios campos requieren `gamma=0`. |
| Lado derecho de un campo | [systems.py](../../../euskara/backgrounds/systems.py), `system` | Estado `[f,df,u,du]`; `arg=(sumpComp,LambT,gamma)`, donde `sumpComp` es densidad suministrada, no cantidad de campos. Usa una rama regular en `r=0`. |
| Coordinación de shooting | [solvers](../../../euskara/backgrounds/solvers/__init__.py), `MultFreq_solveG2` | `Ini0` tiene `3*C` entradas: alterna `f_i,df_i`, después `du_i`. `Uintrs` contiene `C` intervalos de dos extremos para `u_i(0)`. Devuelve `(u0,radius,amplitude_events)` o `None` al agotar iteraciones. Comprueba eventos e intervalos finales. |
| Auxiliares de intervalos | [shooting.py](../../../euskara/backgrounds/shooting.py), `shoot`, `identify`, `freq_shoot` | `shoot` toma un punto medio. Los eventos alternan ceros de amplitud y derivada. `identify` selecciona campo; `freq_shoot` devuelve intervalo nuevo y radio del evento. No integran la ODE. |
| Corrección de frontera | [fitting.py](../../../euskara/backgrounds/fitting.py), `fitting` | Corrige incógnitas de un vector inicial aumentado mediante sensibilidades y máscaras de frontera. Devuelve el vector corregido; consulta [fitting](../workflows/background-fitting.md). |
| Muestreo denso | [profiles.py](../../../euskara/backgrounds/profiles.py), `profilesFromSolut` | Integra valores centrales suministrados y devuelve la tupla de nueve elementos descrita abajo. No llama a shooting. |
| Construcción de cola | [asymptotics.py](../../../euskara/backgrounds/asymptotics.py) | Extensión dependiente del problema; elige la función de uno o varios campos y comprueba normalización y radio de unión en el ejemplo de investigación. |
| `RadialProfile`, `load_profile` | [initial_data.py](../../../euskara/backgrounds/initial_data.py) | Perfiles físicos, conversión y lectura de condiciones iniciales |
| Observables radiales | [background_conserv_quant.py](../../../euskara/observables/background_conserv_quant.py), `massVal`, `energEng` | Reciben muestras radiales y densidad según `gamma`. No escriben archivos. |

`profilesFromSolut` admite dos disposiciones:

- `mult=False`: `(f0,rmax,gamma,LambT,nodes,unused,met,Rtol,Atol,u0)`.
  El método y tolerancias incluidos prevalecen sobre sus argumentos keyword.
- `mult=True`: `(*u0,rmax,f0,nodes,LambT)`, con listas de `C` amplitudes
  centrales y cantidades de nodos; método y tolerancias vienen de keywords.

Retorna `(energy,mass,r,f,df,u,du,LambT,gamma)`. Los cuatro grupos de perfiles
son listas de `C` arreglos alineados con `r`. Si la integración termina bien,
`r.shape == (Nptos,)`. La integración debe alcanzar el extremo solicitado con datos finitos. Consulta [los tres métodos](../workflows/background-fitting.md).

Cada entrada de `mass` utiliza la **misma densidad total**, `sum(f_i**2)`.
No es una lista de masas por componente. Para obtenerlas, llama a `massVal`
con cada `f_i**2` y el mismo peso radial. `energy` usa densidad total y el
respectivo `u_i` central; no es una suma genérica de energías dinámicas.

Para `gamma=1`, `f` es amplitud reducida: la amplitud física incluye `r**gamma`.
`massVal(r,sum(f_i**2),gamma=gamma)` incorpora ese factor en
`r**(2*(gamma+1))`; no lo apliques dos veces. Reconstruye primero la amplitud
si el modelo recibe perfiles físicos.

<a id="minimal-executable-example"></a>

## Ejemplo mínimo ejecutable

Integra un problema inicial corto con valores centrales arbitrarios. Comprueba
muestreo y masa; no afirma haber encontrado una solución estacionaria decreciente.
Para la secuencia shooting/fitting completa consulta los [notebooks de fondos](../../../notebooks/backgrounds).

```python
import numpy as np
from euskara.backgrounds import profilesFromSolut
from euskara.observables import massVal

# One field: select central amplitude/potential and a short radial interval.
seed = (0.5, 1.0, 0, 0.0, [], None, "RK45", 1e-8, 1e-10, 0.0)
energy, mass, r, f, df, u, du, coupling, gamma = profilesFromSolut(
    seed, Nptos=32,
)
assert r.shape == (32,) and np.isclose(r[-1], seed[1])
assert all(np.isfinite(values).all() for values in (r, f, df, u, du))

# The returned f is amplitude. Form density once, before mass integration.
density = np.sum(np.abs(np.asarray(f))**2, axis=0)
independent_mass = massVal(r, density, gamma=gamma)
np.testing.assert_allclose(mass, [independent_mass], rtol=1e-10)

# An independent analytic density checks the radial weight and normalization.
unit_density_mass = massVal(r, np.ones_like(r), integrationMetho="simpson")
np.testing.assert_allclose(unit_density_mass, 4*np.pi/3, rtol=1e-12)
assert np.isfinite(energy).all()
print("Background sampling and radial mass: OK")
```

<a id="hand-off-to-another-pipeline"></a>

## Conexión con otro pipeline

Los operadores espectrales reciben **funciones evaluables**, no la tupla de nueve
objetos. Interpola cada `f_i` y `u_i` sobre un dominio que contenga todos los
radios de colocación y comprueba la unión de la cola antes de extrapolar.
`u` es la variable efectiva de las ecuaciones espectrales; consulta
[contratos espectrales](spectral.md).

Los modelos de evolución reciben perfiles como arreglos con paso `dr` y
parámetros específicos de escala/polarización. No consumen automáticamente el
retorno de shooting. Comprueba reconstrucción, componentes, cola y resolución
antes de llamar al modelo. Mantén gráficos y guardado en el notebook/script
consumidor; los lados derechos radiales deben seguir siendo funciones numéricas
sin efectos sobre archivos.

Consulta los [contratos de referencia API](../reference-api.md#advanced-backgrounds) para firmas, formas y limitaciones de estas funciones.

El [ejemplo de empalme](../../../notebooks/backgrounds/05_asymptotic_matching.ipynb) compara la cola numérica y la analítica, mide la variación de partículas e inicializa un campo 3D. Consulta la [derivación y los criterios](../workflows/background-fitting.md).

Para un multiplete escalar sin autointeracción, consulta [fondos ℓ-bosón y sus tres normalizaciones](../workflows/background-fitting.md#ell-boson-backgrounds).
