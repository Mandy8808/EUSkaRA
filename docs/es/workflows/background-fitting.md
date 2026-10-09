<a id="background-fitting-workflow"></a>

# Workflow de fitting de fondos

[English](../../workflows/background-fitting.md) · **Español**

Fitting parte de una solución numérica o vector inicial y corrige incógnitas
para satisfacer condiciones en la frontera exterior. Es distinto de shooting.
La implementación está en [fitting.py](../../../euskera/backgrounds/fitting.py).

```mermaid
flowchart LR
    Initial[Vector inicial V0]
    Augmented[ODE aumentada y sensibilidades]
    Boundary[Valores en frontera derecha]
    Residual[Residuo de frontera]
    Correction[Corrección lineal]
    Active[Máscara de campos activos]
    Result[V0 corregido]

    Initial --> Augmented
    Augmented --> Boundary
    Boundary --> Residual
    Residual --> Correction
    Active --> Correction
    Correction --> Result
    Result --> Augmented
```

El estado contiene variables físicas y sensibilidades. Las máscaras `indck`,
`indXc`, `inddXc` identifican incógnitas iniciales, variables de frontera derecha
y componentes de sensibilidad, respectivamente.

<a id="active-fields"></a>

## Campos activos

`active` excluye campos idénticamente nulos: un booleano por incógnita y ecuación
seleccionada, en orden coincidente. Solo reduce la corrección algebraica; estado
aumentado y otras máscaras conservan su tamaño. Las incógnitas inactivas quedan
en cero. `active=None` resuelve todo; ceros en el lado derecho no eliminan
ecuaciones. La convergencia comprueba todas las condiciones seleccionadas.

El [notebook multifrecuencia (original)](../../../notebooks/backgrounds/profile_multifrequency.ipynb)
lleva amplitudes centrales de shooting a fitting. Con derivadas iniciales nulas,
calcula una máscara por configuración:

```python
active = np.array([p0x, p0y, p0z]) != 0
V0fit = bg.fitting(
    bg.systemMultFreqTot, V0, indck, indXc, BCind, inddXc, limit,
    argf=arg, tol=1e-18, met=met, Rtol=Rtol, Atol=Atol,
    active=active,
)
```

Para `[0.81,0.2,0]` resulta `[True,True,False]`. El estado corregido conserva
48 entradas y alimenta perfiles/extensiones existentes. Un campo no es inactivo
por cruzar cero o tener amplitud pequeña. Para otras condiciones, declara los
campos idénticamente nulos y comprueba consistencia al fijar sus incógnitas a cero.

No es ajuste estadístico: corrige residuos de condiciones de frontera de la ODE.
Las ecuaciones físicas vienen del [modelo de fondo](../theory/background-solutions.md).
