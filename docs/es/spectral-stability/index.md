[Inicio](../index.md) · [Estructura](../package-structure.md)

<a id="spectral-stability"></a>

# Estabilidad espectral

[English](../../spectral-stability/index.md) · **Español**

Estudia perturbaciones lineales de un fondo estacionario, discretizando
operadores radiales y resolviendo autovalores. El [recorrido espectral](../code-guide/spectral.md)
precisa dimensiones, alineación y conversión de autovalores a modos.

<a id="quick-start"></a>

## Inicio rápido

Usa los notebooks [Proca lineal (original)](../../../notebooks/spectral/proca.ipynb),
[radial (original)](../../../notebooks/spectral/proca_radial.ipynb) o
[multifrecuencia (original)](../../../notebooks/spectral/proca_multifrequency.ipynb).
Sigue su preparación del fondo antes de ensamblar el espectro. Son ejemplos de
investigación, separados de las [pruebas pequeñas](../development.md#executable-notebook-examples).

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
| `cheb` | Malla y diferenciación Chebyshev | [chebyshev.py](../../../euskera/spectral/chebyshev.py) |
| `backgroundOper` | Operadores de fondo | [operators.py](../../../euskera/spectral/operators.py) |
| `linBlock`, `radBlock`, `multBlock` | Bloques de polarización | [blocks.py](../../../euskera/spectral/blocks.py) |
| `spectrum` | Ensamblar y resolver | [eigensolver.py](../../../euskera/spectral/eigensolver.py) |
| `Organize` | Organizar resultados | [analysis.py](../../../euskera/spectral/analysis.py) |
| `plotImag` | Graficar | [spectral_plot.py](../../../euskera/visualization/spectral_plot.py) |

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

`euskera.spectral.classify_modes` supone `exp(lambda*t)`: parte real es crecimiento,
imaginaria frecuencia angular. Usa `Lambda` retornada, no `mu` de la matriz;
`spectrum` ya aplica `Lambda=1j*mu`.

```python
from euskera.spectral import classify_modes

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

Es no fiable si residuo alcanza `residual_tol` o autovalor/residuo no es finito;
los demás flags quedan falsos. Entradas unidimensionales alineadas, residuos
no negativos y tolerancias positivas finitas; admite espectros vacíos.

Los flags se superponen: oscilación puede coexistir con crecimiento, decaimiento
o módulo cercano a cero. Oscilar no demuestra estabilidad; cercanía a cero no
demuestra simetría ni artefacto. El umbral también fija crecimiento/decaimiento
mínimo reportado; tasas menores quedan sin resolver. Elige tolerancias y verifica
convergencia.

Los tres notebooks usan esta implementación. Al graficar priorizan no fiables,
crecimiento/decaimiento, cerca de cero y oscilación; cada punto se dibuja una vez.
Convergencia excluye módulos completos menores al umbral, incluidas oscilaciones
lentas, reportadas aparte. Todos los candidatos crecientes entran en comparación
de resolución/dominio. Se limpiaron salidas tras ese cambio: ejecuta nuevamente
antes de interpretar conteos. No se recalcularon espectros físicos completos como
parte de ese cambio. Consulta [pruebas de clasificación](../../../tests/test_spectral_classification.py).
