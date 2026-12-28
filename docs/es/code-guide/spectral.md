<a id="spectral-pipeline-profiles-to-perturbation-modes"></a>

# Pipeline espectral: perfiles a modos de perturbación

[English](../../code-guide/spectral.md) · **Español**

[Guía de código](index.md) · [Estabilidad espectral](../spectral-stability/index.md)

El cálculo espectral discretiza un problema de perturbación lineal alrededor de
perfiles radiales suministrados. No determina si resuelven las ecuaciones
estacionarias. Valida el fondo de forma independiente antes de interpretar
físicamente el espectro.

El [solucionador de multipletes escalares](../spectral-stability/index.md#ell-boson-spectrum)
recibe el resultado de `solvers.ell_boson`. [ell_boson.py](../../../euskara/spectral/ell_boson.py)
comparte la malla, los operadores radiales, la diagonalización y los residuos con
`spectrum`. Con $q$ canales, `ell_boson_spectrum` devuelve columnas de
$2q(N-1)$ elementos. El sector par resuelve un sistema acoplado. El impar
resuelve $q$ sistemas de tamaño $2(N-1)$ y ordena sus columnas en la base
completa, conservando el índice $L$ en degeneraciones. La memoria de las
columnas crece cuadráticamente con $q(N-1)$.

El recorrido siguiente usa las polarizaciones vectoriales.

```mermaid
flowchart LR
    F[Funciones de amplitud y potencial efectivo] --> O[backgroundOper]
    C[chevQuant y cheb] --> O
    O --> B[Constructor de bloques de polarización]
    B --> M[Matriz compleja ensamblada]
    M --> E[scipy.linalg.eig]
    E --> L[Lambda igual a i por mu]
    E --> R[Residuos de M v menos mu v]
    L --> S[Ordenar por módulo]
    R --> S
    S --> A[classify_modes y análisis de convergencia]
```

<a id="responsibilities-and-contracts"></a>

## Responsabilidades y contratos

| Función | Fuente | Contrato |
| --- | --- | --- |
| `cheb(N)` | [chebyshev.py](../../../euskara/spectral/chebyshev.py) | Matriz de diferenciación y puntos en `[-1,1]`, incluidos extremos: `(N+1,N+1)` y `(N+1,)`. |
| `chevQuant([J,N,R])` | [chebyshev.py](../../../euskara/spectral/chebyshev.py) | Radios transformados, matriz en la coordenada original y puntos de Chebyshev. `r=(1-x)*R/2`; la matriz no es directamente la primera derivada radial física. |
| `backgroundOper(datFunc,util,lamV,alp)` | [operators.py](../../../euskara/spectral/operators.py) | `datFunc=(f_callables,u_callables)`, `util=[J,N,R]`, `lamV=(ln,ls)`. Las funciones reciben radios interiores y devuelven muestras alineadas. Retorna siete objetos: diagonales de amplitud, potenciales efectivos, operador radial inverso, diagonal `1/r²`, segunda derivada, radios interiores y `lamStar`. |
| `linBlock`, `circBlock`, `radBlock`, `multBlock` | [blocks.py](../../../euskara/spectral/blocks.py) | Construyen bloques según polarización a partir de operadores preparados; los llama `spectrum`. Su cantidad y posición dependen de polarización. |
| `spectrum(...)` | [eigensolver.py](../../../euskara/spectral/eigensolver.py) | Ensambla matriz compleja cuadrada de tamaño `6*(N-1)` y resuelve el problema denso. Retorna cuatro objetos, cinco con `diagnostics=True`. |
| `LamJval(...)` | [eigensolver.py](../../../euskara/spectral/eigensolver.py) | Llama a `spectrum` para cada `J`, retorna autovalores y datos extra por `J`; añade diagnósticos alineados cuando se solicitan. |
| `classify_modes(...)` | [analysis.py](../../../euskara/spectral/analysis.py) | Recibe `Lambda` y residuos escalados unidimensionales alineados y tolerancias explícitas; devuelve flags booleanos superpuestos: no fiable, crecimiento, decaimiento, oscilatorio y cercano a cero. |
| `match_eigenvalues(previous, current, ...)` | [analysis.py](../../../euskara/spectral/analysis.py) | Devuelve dos vectores de parejas en orden de referencia. Con `return_indices=True` devuelve índices para alinear los residuos y las columnas de autovectores. |
| `mode_report`, `compare_mode_reports` | [modes.py](../../../euskara/spectral/modes.py) | Identifican la composición de cada modo y comparan los espectros por sector y banda. |
| `extract_mode` | [modes.py](../../../euskara/spectral/modes.py) | Recupera la columna original y los pares radiales $(A,B)$ de cada componente. Consulta el [ejemplo](../spectral-stability/index.md#mode-components-and-eigenvectors). |
| `Organize(data, Rtol, Atol)` | [analysis.py](../../../euskara/spectral/analysis.py) | Alinea las columnas espectrales de una copia de la tabla. Reserva la primera columna para metadatos. |

Hay `N-1` radios interiores. Eliminar extremos impone Dirichlet homogéneo para
perturbaciones. Cada matriz radial tiene forma `(N-1,N-1)`; cada autovector
contiene `6*(N-1)` entradas repartidas en seis sectores radiales. No es una
onda tridimensional.

Las funciones de potencial representan `u=E-phi`, según la convención del fondo.
No sustituyas directamente un arreglo dinámico `phi`. `lamStar` es
`abs(ln+alp**2*ls)`, reemplazado por uno si vale cero. Usa fondo y normalización
correspondientes a la polarización; pasar la validación de entradas no demuestra
consistencia física.

[ProcaBackground](../../../euskara/spectral/proca.py) ofrece una amplitud con signo
y una función $u=E-\Phi$ en `bg.functions`. Llama a `bg.spectrum(J, points=96)`
o inspecciona `backgroundOper` y después `linBlock`, `circBlock` o `radBlock`.
Ambas rutas usan los mismos `bg.couplings` y `bg.alpha`. Consulta la [comparación paso a paso](../spectral-stability/index.md#proca-background).

[MultifrequencyBackground](../../../euskara/spectral/multifrequency.py) prepara `functions=(sigma, u)` con tres funciones por grupo. Usa interpolación cúbica de Hermite si hay derivadas y splines cúbicos en caso contrario. `reference_energy` solo se aplica a las filas vacías. Consulta [un ejemplo completo](../spectral-stability/index.md#multifrequency-background).

<a id="return-ordering-and-time-convention"></a>

## Orden de retornos y convención temporal

`spectrum` retorna `(LambdaSorted,Lambda,eigenvectorsSorted,rInner)` y, con
`diagnostics=True`, un quinto diccionario de residuos.

- `LambdaSorted` tiene forma `(6*(N-1),)` y orden por módulo.
- `Lambda` conserva el orden original del solucionador.
- Las columnas de `eigenvectorsSorted` y todos los diagnósticos se alinean con
  `LambdaSorted`, **no** con el segundo retorno.
- `Lambda=1j*mu`. Los residuos comprueban `M*v=mu*v`; la clasificación usa
  `Lambda` con la convención `exp(Lambda*t)`.

En `LamJval`, `real=True` selecciona valores con parte real exactamente distinta
de cero. No devuelve la parte real de cada autovalor ni aplica tolerancia.
Usa `real=False` y tolerancias explícitas al inspeccionar el espectro completo.

Las rutinas construyen operadores/resultados y no escriben archivos de simulación.
`info` imprime diagnósticos, `fplot` solicita gráficos y `LamJval` muestra progreso.
Las matrices densas y todos sus autovectores pueden ser costosos al aumentar `N`;
el ejemplo pequeño evita ese costo.

<a id="minimal-executable-example"></a>

## Ejemplo mínimo ejecutable

Los perfiles analíticos son entradas sintéticas para verificar dimensiones y
alineación de residuos. No son un equilibrio calculado ni evidencia de estabilidad
física. La comprobación independiente de un polinomio verifica la diferenciación.

```python
import numpy as np
from euskara.spectral import cheb, spectrum, classify_modes, match_eigenvalues
from euskara.spectral import LamJval, mode_report, extract_mode

D, x = cheb(8)
np.testing.assert_allclose(D @ x**2, 2*x, atol=1e-12)

functions = (
    [lambda r: np.exp(-r*r)],
    [lambda r: -0.3*np.ones_like(r)],
)
N = 6
values, unsorted_values, vectors, radii, residuals = spectrum(
    functions, [0, N, 4.0], (1.0, 0.2), 0, "linear", diagnostics=True,
)
assert radii.shape == (N-1,)
assert vectors.shape == (6*(N-1), 6*(N-1))
assert np.isfinite(values).all()
assert np.isfinite(residuals["absolute_residuals"]).all()
assert np.all(residuals["scaled_residuals"] < 1e-8)
np.testing.assert_allclose(np.sort(abs(unsorted_values)), abs(values))

groups = classify_modes(
    values, residuals["scaled_residuals"], residual_tol=1e-8,
    near_zero_threshold=1e-2, oscillation_tol=1e-8,
)
assert not groups["unreliable"].any()

rows, cols = match_eigenvalues(values, unsorted_values, atol=0, return_indices=True)
assert len(rows) == len(values)
np.testing.assert_array_equal(values[rows], unsorted_values[cols])
_, extra, checks = LamJval(
    functions, 4.0, (1.0, 0.2), 0, "linear", Nptos=N, Jval=[0],
    real=False, diagnostics=True,
)
table = mode_report(extra, checks, J=0, polarization="linear")
np.testing.assert_array_equal(table["absolute_residual"], checks[0][1]["absolute_residuals"])
np.testing.assert_array_equal(table["scaled_residual"], checks[0][1]["scaled_residuals"])
index = table.loc[table["sector"] == "longitudinal"].index[0]
mode = extract_mode(extra, J=0, mode=index, polarization="linear")
A_x, B_x = mode["components"]["x"]
np.testing.assert_allclose(mode["radii"] * A_x, mode["vector"][:N-1], atol=1e-14)
print("Spectral dimensions, differentiation and residual alignment: OK")
```

Un residuo pequeño solo valida el problema discreto. Aumenta resolución y dominio,
[empareja los modos](../spectral-stability/index.md#matching-eigenvalues-across-runs)
y valida la precisión del fondo antes de interpretar crecimiento u
oscilación. Consulta [notebooks espectrales](../../../notebooks/spectral) y
[criterios de clasificación](../spectral-stability/index.md#shared-mode-classification).

Consulta los [contratos de referencia API](../reference-api.md#advanced-spectral) para firmas, formas y limitaciones de estas funciones.
