[Inicio](../index.md) · [Estructura](../package-structure.md)

<a id="spectral-stability"></a>

# Estabilidad espectral

[English](../../spectral-stability/index.md) · **Español**

Estudia perturbaciones lineales de un fondo estacionario, discretizando
operadores radiales y resolviendo autovalores. El [recorrido espectral](../code-guide/spectral.md)
precisa dimensiones, alineación y conversión de autovalores a modos.

<a id="quick-start"></a>

## Inicio rápido

Para un multiplete escalar, consulta [ambas paridades y sus autovectores](#ell-boson-spectrum).
Para campos vectoriales usa los notebooks [Proca lineal](../../../notebooks/spectral/proca.ipynb),
[circular](../../../notebooks/spectral/proca_circular.ipynb),
[radial](../../../notebooks/spectral/proca_radial.ipynb) o
[multifrecuencia](../../../notebooks/spectral/proca_multifrequency.ipynb).
Parte de un fondo [de frecuencia única](#proca-background) o [multifrecuencia](#multifrequency-background).
Los cuatro notebooks se ejecutan en las
[pruebas espectrales](../development.md#executable-notebook-examples).

<a id="theory-and-numerical-methods"></a>

## Teoría y métodos numéricos

El [método espectral](../theory/spectral-method.md) conecta perfiles, Chebyshev,
bloques y autovalores. Consulta [fondos estacionarios](../stationary-solutions/index.md).

<a id="implementation"></a>

## Implementación

```mermaid
flowchart LR
    P[Funciones de perfil de fondo] --> O[Operadores radiales]
    C[Diferenciación Chebyshev] --> O
    O --> B[Bloques de polarización]
    B --> E[Autovalores y autovectores]
    E --> D[Comprobaciones de residuos y gráficos]
```

| Rutina | Papel | Fuente |
| --- | --- | --- |
| `cheb` | Malla y diferenciación Chebyshev | [chebyshev.py](../../../euskara/spectral/chebyshev.py) |
| `ProcaBackground`, `MultifrequencyBackground` | Preparar las funciones de fondo para las perturbaciones | [Una frecuencia](../../../euskara/spectral/proca.py) y [varias frecuencias](../../../euskara/spectral/multifrequency.py) |
| `backgroundOper` | Operadores de fondo | [operators.py](../../../euskara/spectral/operators.py) |
| `linBlock`, `circBlock`, `radBlock`, `multBlock` | Bloques de polarización | [blocks.py](../../../euskara/spectral/blocks.py) |
| `spectrum` | Ensamblar y resolver | [eigensolver.py](../../../euskara/spectral/eigensolver.py) |
| `match_eigenvalues` | Emparejar autovalores entre dos cálculos | [analysis.py](../../../euskara/spectral/analysis.py#L9) |
| `mode_report` | Identificar componentes y pesos | [modes.py](../../../euskara/spectral/modes.py) |
| `extract_mode` | Extraer el autovector y los pares radiales | [modes.py](../../../euskara/spectral/modes.py) |
| `compare_mode_reports` | Comparar la convergencia por sector y banda | [modes.py](../../../euskara/spectral/modes.py) |
| `Organize` | Alinear las columnas espectrales de una tabla | [analysis.py](../../../euskara/spectral/analysis.py#L55) |
| `plotImag` | Graficar | [spectral_plot.py](../../../euskara/visualization/spectral_plot.py) |

<a id="results-and-validation"></a>

## Resultados y validación

Interpreta autovalores según la convención de perturbación; no asignes crecimiento
a un número complejo sin ella. Los residuos comprueban el problema discreto;
variar resolución/dominio comprueba persistencia de modos. El solver incluye
residuos de $Mv-\mu v$. Consulta [pruebas numéricas](../../../tests/test_spectral_numerics.py),
[estructura](../../../tests/test_spectral_structure.py) y
[regresiones científicas](../../../tests/test_scientific_regressions.py).
Los residuos no son cantidades conservadas del fondo.

<a id="shared-mode-classification"></a>

## Clasificación compartida de modos

`euskara.spectral.classify_modes` supone `exp(lambda*t)`: parte real es crecimiento,
imaginaria frecuencia angular. Usa `Lambda` retornada, no `mu` de la matriz;
`spectrum` ya aplica `Lambda=1j*mu`.

```python
from euskara.spectral import classify_modes

groups = classify_modes([0.05 + 1j], [1e-12],
                        residual_tol=1e-8, near_zero_threshold=1e-2,
                        oscillation_tol=1e-8)
assert groups["growing"][0] and groups["oscillatory"][0]
```

| Flag | Criterio para modo fiable |
| --- | --- |
| `growing` | `Re(lambda) >= near_zero_threshold` |
| `decaying` | `Re(lambda) <= -near_zero_threshold` |
| `oscillatory` | `abs(Im(lambda)) >= oscillation_tol` |
| `near_zero` | `abs(lambda) < near_zero_threshold` |

Para el problema discreto $Mv_i=\mu_i v_i$, con $\lambda_i=i\mu_i$, el informe conserva dos medidas de error por columna.

$$
r_i=\|Mv_i-\mu_i v_i\|_2,\qquad
\epsilon_i=\frac{r_i}{\|M\|_2\,\|v_i\|_2}.
$$

`absolute_residual` muestra $r_i$ en las unidades del operador. `scaled_residual` muestra el error adimensional $\epsilon_i$. Solo se compara $\epsilon_i$ con `residual_tol` (por defecto $10^{-8}$). Si alcanza el umbral, el modo se marca como `unreliable`. También se descartan autovectores inválidos y valores no finitos. Las demás marcas de un modo descartado quedan desactivadas.

Para llamar a `classify_modes` directamente, pasa `diagnostics["scaled_residuals"]` en el mismo orden que los autovalores. Se admiten vectores vacíos. Los residuos deben ser no negativos y las tolerancias positivas y finitas. Un error pequeño mide la precisión algebraica en esa malla. Comprueba por separado la convergencia con el grado y el radio.

Los flags se superponen: oscilación puede coexistir con crecimiento, decaimiento
o módulo cercano a cero. Oscilar no demuestra estabilidad; cercanía a cero no
demuestra simetría ni artefacto. El umbral también fija crecimiento/decaimiento
mínimo reportado; tasas menores quedan sin resolver. Elige tolerancias y verifica
convergencia.

Los cuatro notebooks de Proca grafican una muestra de modos fiables por sector y banda.
Cada modo se dibuja una vez, dando prioridad al crecimiento o decaimiento.

<a id="mode-components-and-eigenvectors"></a>

## Componentes de los modos y autovectores

`mode_report` utiliza los autovectores de `extra` y los residuos de `diagnostics`
de una misma llamada a `LamJval(..., real=False, diagnostics=True)`. El índice
`mode` de cada fila identifica la columna original. Usa la polarización y el
sector angular de ese cálculo. Al cambiar la malla, los filtros o el orden de
los resultados, puede cambiar también el índice.

| Polarización | Componentes en el orden del solver | Sectores que se comparan |
| --- | --- | --- |
| Lineal | `x`, `y`, `z` | Longitudinal respecto al eje $x$ del fondo y transversal en $y,z$ |
| Circular | `x`, `y`, `z` | En el plano $x,y$ y normal al plano en $z$ |
| Radial | `radial`, `poloidal`, `toroidal` | Las componentes radial y poloidal se acoplan en el sector polar. La toroidal se desacopla. |
| Multifrecuencia | `x`, `y`, `z` | Usa `occupied=bg.occupied`. En el ejemplo de dos campos devuelve `("x", "y")`. Si omites el argumento, el informe considera ocupadas las tres componentes. |

Para un fondo radial, $J$ representa el momento angular total. En $J=0$ solo
existe el armónico radial. La matriz completa conserva los demás bloques y la
tabla los identifica como auxiliares. En la expansión cartesiana, $J$ indica
el armónico orbital de cada componente.

La [formulación espectral](https://arxiv.org/abs/2512.04376) define las bases
en las ecuaciones (27) y (32) y el orden del autovector en (C11). Cada par
almacena $rA_c,rB_c$. El peso `w_` de la componente $c$ se obtiene integrando
$|rA_c|^2+|rB_c|^2$ y dividiendo por la suma de las integrales de todas las
componentes. Se usa la regla trapezoidal sobre la malla no uniforme de
Chebyshev con valores nulos en los extremos. El signo `+` une el conjunto
mínimo de componentes que explica al menos el 99,9 % de la norma por defecto
(`component_tol=1e-3`). La tabla conserva los tres pesos. Estos pesos dependen
de la base y pueden cambiar al rotar un subespacio degenerado sin que cambie
el autovalor.

<a id="extract-one-column"></a>

### Extraer una columna

Este ejemplo sintético ilustra el formato de los datos. Para trabajar con un
fondo calculado, usa el [notebook radial](../../../notebooks/spectral/proca_radial.ipynb).
Tras filtrar la tabla, `polar.index[0]` conserva el índice original.

```python
import numpy as np
from euskara.spectral import LamJval, mode_report, extract_mode

functions = ([lambda r: r*np.exp(-r*r)], [lambda r: -0.3*np.ones_like(r)])
_, extra, diagnostics = LamJval(
    functions, 4.0, (0.0, 0.0), 0, "radial", Jval=[1], Nptos=12,
    real=False, diagnostics=True,
)
table = mode_report(extra, diagnostics, J=1, polarization="radial")
polar = table.loc[(table["sector"] == "polar") & ~table["unreliable"]]
i = polar.index[0]
mode = extract_mode(extra, J=1, mode=i, polarization="radial")
A_r, B_r = mode["components"]["radial"]
A_p, B_p = mode["components"]["poloidal"]
r = mode["radii"]
np.testing.assert_allclose(r * A_r, mode["vector"][:len(r)], atol=1e-14)
print(table.loc[i, ["eigenvalue", "component", "w_radial", "w_poloidal"]])
```

`mode["vector"]` contiene la columna compleja completa. En `mode["components"]`
se guardan los pares $(A_c,B_c)$ en los radios interiores positivos. Se
conservan la fase y la normalización del solver. En los notebooks lineal, radial y multifrecuencia ajusta
`J_MODE`, `COMPONENT` y, si lo deseas, `MODE_ID` para ver las partes real e
imaginaria y la reconstrucción del coeficiente radial mediante la ecuación
(20). La perturbación espacial también requiere la base angular y elegir $M$.

![Modo radial y poloidal con sus coeficientes y la perturbación en t=1](../../spectral-stability/figures/radial-mode-j1.png)

La figura usa el fondo radial $n=1$ con $J=1$, $N=96$ y $R=100$. Uno de los
candidatos crecientes presenta un peso radial del 40,02 % y poloidal del
59,98 %. El cálculo corresponde a la teoría lineal. La tasa de crecimiento
en la evolución 3D no lineal requiere una validación independiente.

<a id="matching-eigenvalues-across-runs"></a>

## Cómo emparejar autovalores entre cálculos

Compara el mismo fondo, polarización y sector angular $J$. Al cambiar la
resolución, dos modos con módulos casi iguales pueden intercambiar posiciones.
`match_eigenvalues` empareja los autovalores uno a uno y minimiza la suma de
las distancias $|\lambda_i-\lambda'_j|$ en el plano complejo. Si un autovalor
se repite, cada aparición cuenta por separado.

En este ejemplo, el modo $2i$ pasa del último lugar al primero. Los índices
permiten recuperar también el residuo que corresponde a cada modo.

```python
import numpy as np
from euskara.spectral import match_eigenvalues

previous = np.array([1j, 1.008j, 2j])
current = np.array([2j, 1.001j, 1.007j])
residuals = np.array([3e-12, 1e-12, 2e-12])
rows, cols = match_eigenvalues(previous, current, return_indices=True)
np.testing.assert_array_equal(rows, [0, 1, 2])
np.testing.assert_array_equal(cols, [1, 2, 0])
np.testing.assert_array_equal(residuals[cols], [1e-12, 2e-12, 3e-12])
```

Por defecto, la función devuelve dos vectores de autovalores emparejados en el
orden de la referencia. Las entradas deben ser unidimensionales y finitas.
Sin un límite de distancia, cada elemento del vector más corto recibe una
pareja, incluso si el desplazamiento es grande. Si una entrada está vacía,
se devuelven dos vectores vacíos.

Para limitar los desplazamientos, indica `rtol` o `atol`. La tolerancia omitida
vale cero. Las partes real e imaginaria deben cumplir **por separado**
`abs(current - previous) <= atol + rtol * abs(previous)`. El algoritmo maximiza
primero el número de parejas admisibles y después minimiza su distancia total.
Los resultados omiten los valores sin pareja.

`Organize(data, Rtol=1e-2, Atol=1e-3)` aplica esta regla a una copia del
DataFrame. Conserva la primera columna como metadato y alinea las demás con la
primera fila completa cuyos autovalores sean finitos. Los valores sin pareja,
incluidos los datos ausentes, ocupan las columnas libres en su orden original.
Si falta una fila de referencia, la copia queda intacta. Para distinguir los
emparejamientos aceptados de los valores que se conservan para completar la
tabla, usa los índices del ejemplo.

<a id="comparing-mode-reports"></a>

### Comparar dos resoluciones

Este ejemplo continúa el cálculo sintético anterior. Se conserva el fondo,
el sector angular y el radio exterior. Solo cambia el grado de Chebyshev.
Para repetir la prueba con un perfil del repositorio, usa las tablas
`nptos_runs` y `r_max_runs` de los notebooks.

```python
from euskara.spectral import compare_mode_reports

_, fine_extra, fine_checks = LamJval(
    functions, 4.0, (0.0, 0.0), 0, "radial", Jval=[1], Nptos=18,
    real=False, diagnostics=True,
)
fine = mode_report(fine_extra, fine_checks, J=1, polarization="radial")
changes = compare_mode_reports(table, fine, n_modes=4, rtol=1e-4)
print(changes[["sector", "near_zero", "pairs", "max_relative", "status"]])
```

Para el mismo fondo y $J$, los modos cercanos a cero se comparan por cambio absoluto dentro de cada sector. Fuera de esa banda, `n_modes` fija el mínimo de autovalores solicitados por sector. El cálculo incluye la última familia completa, con sus multiplicidades. Las familias cuyo módulo coincide en el corte dentro de `family_rtol` se conservan y se emparejan por separado.

- Un autovalor real o imaginario puro suele tener la pareja $\pm\lambda$. Un modo complejo puede formar el cuarteto $\{\lambda,-\lambda,\lambda^*,-\lambda^*\}$.
- `mode_report` agrupa en el primer cuadrante mediante $(|\Re\lambda|,|\Im\lambda|)$. La distancia al representante debe ser como máximo `family_rtol` (por defecto $10^{-7}$) por su módulo. `family` es el menor índice de la familia **en ese informe**. `family_size` cuenta sus columnas y `family_complete` detecta miembros rechazados o multiplicidades incompatibles. Los modos cercanos a cero tienen `family=-1`. Conserva `real=False` para disponer de ambas ramas.
- `compare_mode_reports` empareja primero los centros de familias de igual tamaño y después sus miembros individuales en el plano complejo. `max_relative` divide cada cambio por el módulo actual. `rtol` evalúa la convergencia entre mallas. En un cruce de ramas conviene inspeccionar también los autovectores.

Para $\ell=J=3$ y paridad par, los dos primeros cuartetos están separados por un par. Con grados 120 y 150, `n_modes=8` compara diez autovalores y reproduce el resultado de `n_modes=10`. Consulta `previous`, `current` y `pairs` para conocer los recuentos efectivos.

| Estado | Cómo leerlo |
| --- | --- |
| `within tolerance` / `above tolerance` | El máximo cambio relativo de la muestra completa es menor o igual a `rtol` o lo supera, respectivamente. |
| `absolute only` | La banda cercana a cero se compara mediante `max_absolute`. Dividir por un módulo diminuto puede exagerar el cambio. |
| `band changed` | Cambió el número de modos bajo el umbral. Revisa los valores que lo cruzaron antes de comparar el resto. |
| `incomplete` / `unavailable` | Faltan emparejamientos o no hay ninguna pareja. Un cambio ausente no equivale a cero. |

<a id="proca-background"></a>

## Del equilibrio de un campo al espectro de Proca

Tras comprobar la rama, los residuos y la cola del resultado de disparo, ajuste o
colocación, usa `bg = ProcaBackground(result, "linear")` y `bg.spectrum(0, points=96)`.
También puedes pasar un perfil guardado con su potencial gravitatorio. Elige la
polarización explícitamente. Un mismo perfil de polarización constante puede
corresponder a polarización lineal o circular.

| Polarización | Entrada del solver | Bloque para inspeccionar | Amplitud del fondo |
| --- | --- | --- | --- |
| `"linear"` | $\gamma=0$ | `linBlock` | $f$ a lo largo de $x$ |
| `"circular"` | $\gamma=0$ | `circBlock` | $f$ para el vector rotante completo |
| `"radial"` | $\gamma=1$ | `radBlock` | $\sigma=rf$ |

Por defecto se supone interacción de espín nula, con `couplings=(acoplamiento del fondo, 0)`.
Si hay interacción de espín, indica `couplings=(lambda_n, lambda_s)` siguiendo la
[normalización de ambos coeficientes](../theory/spectral-method.md#proca-equilibrium).

Ejecuta este ejemplo desde la raíz del repositorio con la colección de referencia
descargada mediante Git LFS. Reserva `trusted=True` para archivos históricos de confianza.
Para un perfil individual exportado en formato numérico usa `load_profile(path)`.

```python
from euskara.backgrounds import load_profile
from euskara.spectral import (
    ProcaBackground, LamJval, match_eigenvalues, mode_report, extract_mode,
)

profile = load_profile("profiles/profiles_const_lam_0_n_0_1.npz", index=0, trusted=True)
bg = ProcaBackground(profile, "circular")
values, extra, checks = bg.spectrum([0, 1], points=96, r_max=60.)

manual, _, _ = LamJval(
    bg.functions, 60., bg.couplings, bg.alpha, bg.polarization,
    Nptos=96, Jval=[0], real=False, diagnostics=True,
)
a, b = match_eigenvalues(dict(values)[0], dict(manual)[0])
print(len(a), max(abs(a - b)))

table = mode_report(extra, checks, J=0, polarization=bg.polarization)
selected = table.loc[~table.unreliable & ~table.near_zero & (table.sector == "in-plane")
                     & (table.eigenvalue.to_numpy().imag > 0)]
k = abs(selected.eigenvalue).idxmin()
mode = extract_mode(extra, J=0, mode=k, polarization=bg.polarization)
A_x, B_x = mode["components"]["x"]
print(k, mode["eigenvalue"])
```

La llamada directa calcula $J=0,1$. La llamada explícita a `LamJval` repite $J=0$,
con 570 autovalores emparejados para grado 96. Las últimas líneas seleccionan la
frecuencia positiva más baja en el plano fuera de la banda cercana a cero y recuperan
los coeficientes $x$ de su autovector. El [notebook circular](../../../notebooks/spectral/proca_circular.ipynb)
también construye los interpolantes, llama a `backgroundOper` y ensambla `circBlock`.

El radio exterior por defecto es el extremo del perfil en unidades de fondo.
Para ampliar el intervalo, prepara `result.to_profile(outer_radius=...)` mediante
[empalme asintótico](../../../notebooks/backgrounds/05_asymptotic_matching.ipynb)
antes de construir `bg`. Repite el cálculo con mayor grado y otro radio
para comprobar la convergencia.

<a id="multifrequency-background"></a>

## Del fondo al espectro multifrecuencia

`MultifrequencyBackground(result)` acepta el resultado validado de `shooting`, `fitting` o `collocation` sin exportarlo. Usa un fondo cartesiano con $\gamma=0$, $\lambda_s=0$ y acoplamiento de densidad normalizado a $0,\pm1$. Verifica la rama, los residuos y la cola antes de interpretar el espectro. Un disparo convergente según el recuento de nodos puede necesitar refinamiento.

Desde la raíz del proyecto también puedes leer el perfil numérico de masa fija. El adaptador convierte sus unidades a las del fondo. Para $N=43.5$ y $N_y/N=0.6$, el umbral $10^{-4}$ permite detectar una tasa de crecimiento inferior a $10^{-2}$.

```python
from euskara.backgrounds import load_profile
from euskara.spectral import MultifrequencyBackground, mode_report, extract_mode

profile = load_profile("profiles/multifrequency_N43p5_fraction0p6.npz")
bg = MultifrequencyBackground(profile, reference_energy=0.)
values, extra, checks = bg.spectrum([0, 1], points=96)
modes = mode_report(extra, checks, J=0, polarization="multifrequency",
                    occupied=bg.occupied, near_zero_threshold=1e-4)
z = modes.loc[(modes.sector == "unoccupied") & ~modes.unreliable]
for energy in bg.energies[:2]:
    target = 1j * abs(energy - bg.energies[2])
    k = abs(z.eigenvalue - target).idxmin()
    mode = extract_mode(extra, J=0, mode=k, polarization="multifrequency")
    A_z, B_z = mode["components"]["z"]
    print(k, mode["eigenvalue"], abs(mode["eigenvalue"] - target))
```

Las filas se asignan a $x,y,z$ en ese orden. Las filas nulas conservan su posición y las que faltan al final se completan con amplitud cero. `bg.occupied` identifica las componentes pobladas. `bg.functions` contiene los dos grupos de funciones para `LamJval`. El método `spectrum` devuelve las tres colecciones de `LamJval` con `real=False` y `diagnostics=True`. `points` es el grado de Chebyshev y `r_max` toma por defecto el extremo del perfil en unidades de fondo.

En $J=0$ las dos frecuencias ligadas de $z$ asociadas a los perfiles ocupados son $0.45730273$ y $0.26405784$ para la referencia por defecto. Hay más niveles. Busca los valores predichos por la [ecuación de la componente desocupada](../theory/spectral-method.md#empty-component) y comprueba los autovectores.

Para aumentar el radio, usa `MultifrequencyBackground(result.to_profile(outer_radius=200.))` con un resultado convergido. El adaptador rechaza muestras fuera de la malla. El [ejemplo de masa fija](../../../notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb) compara el dominio original con el [empalme asintótico](../../../notebooks/backgrounds/05_asymptotic_matching.ipynb). Para la pareja creciente de $x,y$ obtenemos

| Radio | Grado | $\Gamma$ | $\lvert\omega\rvert$ |
| --- | --- | --- | --- |
| 60 | 64, 96 | 0.00706679 | 0.20827013 |
| 120, 160, 200 | 160, 192, 224 respectivamente | 0.00564622 | 0.20771301 |

El acuerdo entre grados a radio fijo puede ocultar un error de dominio. El [notebook espectral](../../../notebooks/spectral/proca_multifrequency.ipynb) muestra cómo separar los sectores incluso con la colección antigua.

Consulta las [pruebas de emparejamiento](../../../tests/test_spectral_numerics.py)
y las [pruebas de los notebooks](../../../tests/test_spectral_classification.py).

Consulta el [alcance de los modelos con momento angular](../simulations.md#ell-boson-scope) para distinguir la inicialización tridimensional y los sectores de perturbación.

<a id="ell-boson-spectrum"></a>

## Espectro de estrellas ℓ-bosón por paridad

Pasa la [solución radial](../workflows/background-fitting.md#ell-boson-backgrounds)
directamente a `ell_boson_spectrum`. El fondo fija $\ell$ y el número de nodos
radiales. Elige el momento angular total $J$ de la perturbación y una paridad
por llamada. `ell_boson_channels(ell, J, parity)` devuelve los índices orbitales
$L$ en orden creciente. Si $J=0$ o $\ell=0$ la tupla impar está vacía.
Omítela al recorrer varios sectores. Resolver un sector vacío produce `ValueError`.

```python
from euskara.backgrounds import solvers
from euskara import spectral as sp

b = solvers.ell_boson(2, nodes=0, normalization="ags")
even = sp.ell_boson_spectrum(b, J=2, parity="even", points=150, r_max=200.)
odd = sp.ell_boson_spectrum(b, J=2, parity="odd")
report = sp.mode_report(even)
growing = report.loc[report["growing"]]
print(growing[["eigenvalue", "absolute_residual", "scaled_residual", "w_L0", "w_L2", "w_L4"]])
if not growing.empty:
    mode = sp.extract_mode(even, mode=growing.index[0])
    A2, B2 = mode["components"][2]
    r = mode["radii"]
print(sp.mode_report(odd).head(6))
```

Para $\ell=J=2$ se mezclan los canales pares $L=0,2,4$. El modo creciente tiene
$\Gamma\simeq0.00644373$ en unidades AGS. Los tres pesos de norma integrada
son aproximadamente 24,48 %, 75,22 % y 0,30 %. Las primeras frecuencias
angulares positivas de los canales impares $L=1,3$ son 0,05971010 y 0,06401174.
Cada uno tiene un único canal activo. Los pesos describen el autovector en esta
base y carecen de interpretación como fracciones del número de partículas.

`EllBosonSpectrum` guarda todos los autovalores ordenados por módulo con sus
autovectores y residuos alineados. Usa el índice `mode` original del informe.
La columna cruda agrupa primero todos los $rA_L$ y después todos los $rB_L$.
Las claves enteras de `components` seleccionan los coeficientes físicos en
radios interiores. La fase global es arbitraria. Se omite la repetición por $M$.

Se admiten las tres normalizaciones del fondo sin conversión a unidades 3D.
El valor `points=150` es el grado de Chebyshev. Para la escala
$s=N_B/[4\pi(2\ell+1)]$, el radio por defecto es $200(n+1)/s$ con $n$
nodos radiales. Un `r_max` explícito usa las unidades del fondo. Para radios
mayores que el último del perfil se empalma la cola decreciente. Varía el radio
y el grado por separado, sobre todo para estados extensos. Usa
`compare_mode_reports` con iguales $\ell,n,J$, paridad y número de partículas.
Los umbrales automáticos son $10^{-4}s^2$ para `near_zero_threshold` (también limita el crecimiento reportado) y $10^{-8}s^2$ para `oscillation_tol`. Los valores explícitos se interpretan en las unidades del fondo. Para comparar normalizaciones, mantén fijo $sR$ y compara $\lambda/s^2$. El ejemplo de $\ell=J=2$ recupera $\Gamma/s^2\simeq0.006443733$ incluso con $s=200$. Para Proca se mantienen $10^{-2}$ y $10^{-8}$.

Consulta las [ecuaciones y convenciones](../theory/spectral-method.md#ell-boson-equations),
el [ejemplo de paridad y autovectores](../../../notebooks/spectral/01_ell_boson_parity.ipynb)
y la [validación numérica](../../../notebooks/spectral/02_ell_boson_validation.ipynb).
El [CSV de referencia](../../../notebooks/spectral/ell_boson_reference.csv)
transcribe los modos pares de las [tablas 1 y 2](https://arxiv.org/html/2310.18405#S5.T1).
Con $N=150$ y $R=200$ en AGS, el emparejamiento uno a uno da una diferencia
absoluta máxima de $1.58\times10^{-8}$ para 53 entradas alejadas del origen.
En las siete estacionarias, el máximo $|\lambda|$ calculado es inferior a
$2.30\times10^{-6}$. Se comprueba también el solapamiento con el autovector
estacionario. La validación impar compara las tres primeras frecuencias de
cada canal $L=1,3$ en $\ell=J=2$ con una matriz tridiagonal independiente
construida por diferencias finitas.
