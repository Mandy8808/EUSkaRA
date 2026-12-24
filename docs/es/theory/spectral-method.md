<a id="spectral-method-and-stability"></a>

# Método espectral y estabilidad

[English](../../theory/spectral-method.md) · **Español**

<a id="scope"></a>

## Alcance

Los [multipletes escalares](#ell-boson-equations) usan canales orbitales.
La formulación vectorial sigue [arXiv:2512.04376](https://arxiv.org/pdf/2512.04376).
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
| Canales por paridad | [spectral.ell_boson](../../../euskara/spectral/ell_boson.py) |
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

<a id="ell-boson-equations"></a>

## Multipletes escalares sin autointeracción

Seguimos las [ecuaciones 74–81 de arXiv:2310.18405](https://arxiv.org/html/2310.18405#S5.E74).
Para el multiplete completo usamos $\sigma=r^\ell f$, $u=E_B-\Phi_B$ y
$(a_L,b_L)=r(A_L,B_L)$. Fijado $J$, se cumple $|J-\ell|\le L\le J+\ell$.
Ambos coeficientes se anulan en $0,R$. Con dependencia temporal $e^{\lambda t}$
las ecuaciones radiales son

$$
\begin{aligned}
D_L &= \partial_r^2+u-\frac{L(L+1)}{r^2}, &
G_J &= \left(\partial_r^2-\frac{J(J+1)}{r^2}\right)^{-1}, \\
c_L &= \sqrt{\frac{2L+1}{2J+1}}\,\langle L0,\ell0\mid J0\rangle, &
Z_{LL'} &= c_L c_{L'} .
\end{aligned}
$$

$$
\begin{aligned}
 D_L b_L &= -i\lambda a_L, \\
 D_L a_L-2\sigma c_L\,G_J\left[\sigma\sum_{L'}c_{L'}a_{L'}\right]
 &= -i\lambda b_L .
\end{aligned}
$$

En el sector par, $\ell+J+L$ es par. El acoplamiento angular tiene rango uno,
por lo que basta un único $G_J$ para todos los canales. En el impar $c_L=0$.
Cada $-D_L$ es un hamiltoniano radial real y autoadjunto en el continuo.
Cada nivel $\epsilon$ genera $\lambda=\pm i\epsilon$. Si $J\le 2\ell$,
el canal $L=\ell$ admite $a_L=0$ y $b_L=r\sigma$, con el resto de los canales
nulos. Este modo estacionario tiene la paridad de $J$. La caja finita y los
errores numéricos pueden desdoblarlo cerca de cero. El modo bajo de traslación
del sector par con $J=1$ también es sensible al radio exterior.

El problema matricial devuelve $\lambda=i\mu$. La convención del fondo
`en = 2 E_B` se aplica solo a la energía. Al reescalar desde AGS por $s$
se obtiene $r=r_{\rm AGS}/s$ y $\lambda=s^2\lambda_{\rm AGS}$. Consulta el
[ejemplo y las verificaciones](../spectral-stability/index.md#ell-boson-spectrum).
