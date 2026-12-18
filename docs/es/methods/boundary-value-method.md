<a id="boundary-value-numerical-method"></a>

# Método numérico de frontera

[English](../../methods/boundary-value-method.md) · **Español**

<a id="reference"></a>

## Referencia

La metodología iterativa está descrita en
[arXiv:2208.13221](https://arxiv.org/pdf/2208.13221): shooting, correcciones
Newton y álgebra para condiciones exteriores. Es una referencia de método;
las ecuaciones físicas están en [fondos](../theory/background-solutions.md).

<a id="two-distinct-operations"></a>

## Dos operaciones distintas

### Shooting

[shooting.py](../../../euskara/backgrounds/shooting.py) busca intervalos de frecuencia
 e identifica nodos por cruces de eventos. Actualiza intervalos y puntos medios.

### Fitting

[fitting.py](../../../euskara/backgrounds/fitting.py) integra variables originales
y sensibilidades en un sistema aumentado, evalúa residuo exterior y llama a
`algebSyst` para corregir incógnitas iniciales. No ajusta curvas a observaciones.

<a id="fitting-iteration"></a>

## Iteración de fitting

```text
Valores iniciales y estimaciones de parámetros
                ↓
Integrar el sistema ODE aumentado
                ↓
Evaluar residuo en frontera derecha
                ↓
Construir sistema de corrección
                ↓
Actualizar incógnitas iniciales
                ↓
Repetir hasta tolerancia o límite
```

Controles: `tol` para residuo de frontera, `Rtol`/`Atol` para integración ODE,
`npt` para muestras, `klim` para iteraciones y `met` para método de `solve_ivp`.
Devuelve el vector corregido `V0` para construir perfiles.
