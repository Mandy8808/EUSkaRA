<a id="new-absorber-profile"></a>

# Añadir un perfil absorbente

[English](../../../code-guide/tutorials/new-absorber-profile.md) · **Español**

[Guía de extensión](../extensions.md) · [Guía de código](../index.md)

Implementa una tasa cúbica compacta de amortiguamiento y entrega sus factores al
paso absorbente avanzado. Cambia el operador disipativo, no la frontera de
Poisson. El ejemplo ejercita directamente el operador; añadir su nombre a
`evolve` público requiere todavía los cambios de fuente descritos aquí.

<a id="implementation-files"></a>

## 1. Localizar perfil y validación

Implementa `cubic_rate` junto a `polynomial_rate` en `euskara/evolution/absorber.py`.
[Implementación](../../../../euskara/evolution/absorber.py) selecciona actualmente dos nombres literales. Añade `"cubic"` a esa
selección y a los valores admitidos de `absorber_profile` en `evolution/config.py`.
No existe un registro de perfiles ni un campo de configuración que acepte funciones.
No sustituyas una función incorporada bajo su nombre anterior: los metadatos serían incorrectos.

<a id="rate-and-factor-contract"></a>

## 2. Definir tasa y factores exactos

La tasa `W(x,y,z)` es real, finita, no negativa y tiene forma `(N,N,N)` después
del broadcasting de coordenadas dispersas. Sus unidades son inverso del tiempo
de código. La rampa cúbica deja un interior exactamente libre de amortiguamiento
y tiene transición C1; la rampa quíntica existente es C2. La suma de tres paredes
puede alcanzar tres veces `strength` en una esquina.

Para duración `tau`, multiplica amplitud por `exp(-W*tau)` y calcula pérdida de
masa con `-expm1(-2*W*tau)`. El factor dos corresponde a la pérdida de densidad.
La absorción simétrica usa `tau=dt/2` dos veces por paso; post-step usa `tau=dt`
una vez. Prepara ambos arrays una sola vez y conserva el paso temporal.

<a id="full-step-and-ledger"></a>

## 3. Conservar sincronización y balance

Usa `Absorber(rate, factor, loss_weight, scheme, dt)` con `absorbing_step`.
Su callback de potencial recibe la onda actual y devuelve `(rho, phi)`; este
orden es distinto del de `Upotential`. Densidad/potencial deben reflejar cada
subpaso disipativo. Acumula pérdidas por componente en el historial existente;
no interpretes esa pérdida de masa como error del integrador. Mantén la ruta
desactivada sin reservar absorción.

En `evolution/evolve.py`, revisa el metadato de anchura: la rama actual no-tanh
indica “compact layer width”, compatible con este perfil. Otra semántica exige
descripción propia. La estimación extra actual contempla tasa estática y dos
factores; amortiguamiento temporal o por componente requiere otro contrato y
revisión de recursos.

<a id="acceptance-checks"></a>

## 4. Validar pérdidas y reflexión por separado

El ejemplo comprueba soporte interior, simetría, no negatividad, fuerza cero,
amplitud disipativa exacta y balance por componente. Después llama al paso
avanzado real con cinética Fourier y autogravedad cero para ambos esquemas.
Tras editar las fuentes, añade pruebas `evolve` del nombre nuevo, metadatos,
ruta desactivada, historial CSV y salida NPZ/HDF5. Usa las pruebas existentes
de absorbedores y salida de absorción como plantilla.

Un balance de pérdidas exacto no mide reflexión. Antes de recomendar parámetros,
varía resolución, anchura, paso, fuerza y ángulo de incidencia en un estudio
separado de convergencia de paquetes de ondas.

<a id="complete-executable-example"></a>

## Ejemplo ejecutable completo

Ejecuta el bloque completo en un proceso nuevo desde la raíz del repositorio. El registro temporal y la salida se restauran/eliminan al terminar.

```python
import numpy as np
from euskara.core import RealGrid
from euskara.evolution.absorber import Absorber, apply_absorber, component_masses
from euskara.evolution.integrators.absorbing import absorbing_step


def cubic_rate(x, y, z, length, width, strength):
    if (not np.isfinite([length, width, strength]).all()
            or not 0 < width < length/2 or strength < 0):
        raise ValueError("Require finite L>0, 0<width<L/2 and strength>=0")
    def side(coord):
        q = np.clip((np.abs(coord)-(length/2-width))/width, 0., 1.)
        return q*q*(3-2*q)
    return strength*(side(x)+side(y)+side(z))


n, length, width, strength, dt = 16, 8., 2., .7, .02
(x, y, z), _ = RealGrid(length, n)
rate = cubic_rate(x, y, z, length, width, strength)
assert rate.shape == (n, n, n) and np.isfinite(rate).all()
assert np.all(rate >= 0) and np.max(rate) <= 3*strength
interior = (np.abs(x) <= length/2-width) & (np.abs(y) <= length/2-width) & (np.abs(z) <= length/2-width)
assert np.all(rate[interior] == 0)
for axis in range(3):
    np.testing.assert_allclose(rate, np.flip(rate, axis))
np.testing.assert_array_equal(cubic_rate(x, y, z, length, width, 0.), 0.)
cell_volume = (length/n)**3
initial = np.ones((2, n, n, n), dtype=np.complex128)
initial[1] *= 1+2j

for scheme in ("symmetric", "post_step"):
    tau = dt/2 if scheme == "symmetric" else dt
    absorber = Absorber(rate, np.exp(-tau*rate), -np.expm1(-2*tau*rate), scheme, dt)
    wave = initial.copy()
    removed = apply_absorber(wave, absorber.factor, absorber.loss_weight, cell_volume)
    np.testing.assert_allclose(wave, initial*np.exp(-tau*rate), atol=1e-14)
    np.testing.assert_allclose(component_masses(wave, cell_volume)+removed,
                               component_masses(initial, cell_volume), rtol=1e-13)

    # A full advanced step: real Fourier kinetics, zero self-gravity/coupling.
    k = 2*np.pi*np.fft.fftfreq(n, d=length/n)
    k2 = k[:, None, None]**2+k[None, :, None]**2+k[None, None, :]**2
    def forward(a):
        return np.fft.fftn(a, axes=(-3, -2, -1))
    def inverse(a):
        return np.fft.ifftn(a, axes=(-3, -2, -1))
    def potential(a):
        return np.sum(np.abs(a)**2, axis=0), np.zeros((n, n, n))
    rho, phi = potential(initial)
    wave, rho, phi, losses = absorbing_step(
        initial.copy(), rho, phi, dt=dt, absorber=absorber, fft=forward, ifft=inverse,
        exp_k=np.exp(-.5j*dt*k2), update_potential=potential,
        lambda_value=0., cell_volume=cell_volume)
    np.testing.assert_allclose(rho, np.sum(np.abs(wave)**2, axis=0))
    np.testing.assert_allclose(component_masses(wave, cell_volume)+losses,
                               component_masses(initial, cell_volume), rtol=1e-13)
print("Absorber: profile, exact loss and synchronized full steps passed.")
```

Consulta los [contratos de referencia API](../../reference-api.md#advanced-integrators) para firmas, formas y limitaciones de estas funciones.
