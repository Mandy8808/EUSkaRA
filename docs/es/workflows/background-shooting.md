<a id="background-shooting-workflow"></a>

# Workflow de shooting de fondos

[English](../../workflows/background-shooting.md) · **Español**

Construye soluciones radiales con las ecuaciones y fronteras de
[soluciones de fondo](../theory/background-solutions.md).

```mermaid
flowchart TD
    Parameters[Parámetros físicos]
    System[Sistema radial]
    Guess[Frecuencia o estimación inicial]
    Integrate[Integración radial]
    Events[Detección de nodos y eventos]
    Update[Actualizar intervalo o punto medio]
    Profile[Perfil de fondo]

    Parameters --> System
    System --> Guess
    Guess --> Integrate
    Integrate --> Events
    Events --> Update
    Update --> Integrate
    Events --> Profile
```

Shooting y fitting son operaciones distintas. Shooting selecciona frecuencia o
intervalo con la estructura deseada de nodos/eventos. Fitting corrige incógnitas
iniciales mediante el [método de frontera](../methods/boundary-value-method.md).

Módulos relevantes:

```python
from euskara.backgrounds import solvers
seed = solvers.shooting([1.], [0], [[0.001, 2.]], r_max=12.)
print(seed.summary())
```

Inspecciona observables y gráficos del perfil antes de transferirlo a evolución.
