<a id="background-solutions"></a>

# Soluciones de fondo

[English](../../theory/background-solutions.md) · **Español**

<a id="scope"></a>

## Alcance

El problema radial y sus familias siguen [arXiv:2412.06901](https://arxiv.org/pdf/2412.06901).
Es independiente de evolución tridimensional. Un perfil puede servir después
como modelo inicial, pero construirlo no requiere simular. Antes de transferirlo,
consulta [normalizaciones](conventions.md) y [manual matemático](../../../references/EUSkaRA_manual.pdf).

<a id="mathematical-problem"></a>

## Problema matemático

Las configuraciones estacionarias/multifrecuencia acoplan perfiles radiales y
potencial gravitatorio. [systems.py](../../../euskara/backgrounds/systems.py)
representa las ecuaciones. Se imponen regularidad en origen y decaimiento o
energía finita exterior. Amplitud central, frecuencias y polarización eligen familia.

| Polarización | `gamma` | `alpha` |
| --- | ---: | ---: |
| Lineal | 0 | 0 |
| Circular | 0 | 1 |
| Radial | 1 | 0 |

Multifrecuencia usa perfiles acoplados y densidad total.

<a id="code-correspondence"></a>

## Correspondencia con código

| Papel | Módulo |
| --- | --- |
| Ecuaciones y datos de frontera | [backgrounds.systems](../../../euskara/backgrounds/systems.py) |
| Frecuencias y nodos | [backgrounds.shooting](../../../euskara/backgrounds/shooting.py) |
| Corrección de parámetros de frontera | [backgrounds.fitting](../../../euskara/backgrounds/fitting.py) |
| Perfiles y observables | [backgrounds.profiles](../../../euskara/backgrounds/profiles.py) |
| Masa y energía | [observables.background_conserv_quant](../../../euskara/observables/background_conserv_quant.py) |

<a id="references"></a>

## Referencias

- Chávez Nambo y colaboradores, [arXiv:2412.06901](https://arxiv.org/pdf/2412.06901): fondos y observables.
- La estabilidad se describe en [método espectral](spectral-method.md).

Consulta los [contratos de referencia API](../reference-api.md#advanced-functionals) para firmas, formas y limitaciones de estas funciones.

Para un multiplete escalar sin autointeracción, consulta [fondos ℓ-bosón y sus tres normalizaciones](../workflows/background-fitting.md#ell-boson-backgrounds).
