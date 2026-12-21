<a id="spectral-method-and-stability"></a>

# Método espectral y estabilidad

[English](../../theory/spectral-method.md) · **Español**

<a id="scope"></a>

## Alcance

La formulación radial/espectral sigue [arXiv:2512.04376](https://arxiv.org/pdf/2512.04376).
No equivale a construir un fondo con shooting o fitting. Recibe un fondo,
discretiza con Chebyshev, construye bloques y resuelve autovalores.

<a id="computational-flow"></a>

## Flujo de cálculo

```mermaid
flowchart LR
    Profile[Perfil de fondo]
    Grid[Malla Chebyshev]
    Operators[Operadores radiales]
    Blocks[Bloques de polarización]
    Spectrum[Autovalores y modos]

    Profile --> Grid
    Grid --> Operators
    Operators --> Blocks
    Blocks --> Spectrum
```

<a id="code-correspondence"></a>

## Correspondencia con código

| Papel | Módulo |
| --- | --- |
| Puntos y diferenciación | [spectral.chebyshev](../../../euskara/spectral/chebyshev.py) |
| Operadores radiales | [spectral.operators](../../../euskara/spectral/operators.py) |
| Bloques de polarización/multifrecuencia | [spectral.blocks](../../../euskara/spectral/blocks.py) |
| Ensamblaje y solución | [spectral.eigensolver](../../../euskara/spectral/eigensolver.py) |
| Organización | [spectral.analysis](../../../euskara/spectral/analysis.py) |
| Gráficos | [visualization.spectral_plot](../../../euskara/visualization/spectral_plot.py) |

Entradas numéricas públicas:

```python
from euskara.spectral import LamJval, backgroundOper, cheb, spectrum
```

<a id="interpretation"></a>

## Interpretación

Los autovalores describen modos lineales de un fondo construido previamente.
Valida el fondo antes de interpretar estabilidad. El cálculo espectral no
sustituye al solver radial ni ajusta sus datos. Con `exp(lambda*t)`, crecimiento
y oscilación son independientes. Consulta [clasificación](../spectral-stability/index.md#shared-mode-classification)
para los umbrales y las máscaras superpuestas. Al variar la resolución o el
dominio, [empareja los autovalores](../spectral-stability/index.md#matching-eigenvalues-across-runs)
dentro de cada sector angular antes de estimar el cambio relativo.

Para interpretar una mezcla radial y poloidal, consulta la
[extracción de autovectores](../spectral-stability/index.md#mode-components-and-eigenvectors)
y la [comparación de resoluciones](../spectral-stability/index.md#comparing-mode-reports).
El [manual](../../../references/EUSkaRA_manual.pdf) detalla la normalización
de los pares radiales y la reconstrucción temporal.
