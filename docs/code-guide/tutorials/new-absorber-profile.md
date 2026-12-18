# Add an absorbing profile

**English** · [Español](../../es/code-guide/tutorials/new-absorber-profile.md)

[Extension guide](../extensions.md) · [Code guide](../index.md)

Implement a compact cubic damping rate and pass its prepared factors to the
advanced absorbing step. This changes the dissipation operator, not the
Poisson boundary. The example exercises the operator directly; adding a new
profile name to public `evolve` still requires the source edits described here.

## 1. Locate both profile and validation

Implement `cubic_rate` beside `polynomial_rate` in `euskara/evolution/absorber.py`.
[Implementation](../../../euskara/evolution/absorber.py) currently selects two literal profile names. Add `"cubic"` to that
selection and to the allowed `absorber_profile` values in `evolution/config.py`.
There is no profile registry or callable configuration field. Do not silently
replace a built-in function under its old name: saved provenance would be false.

## 2. Define rate and exact factors

The rate `W(x,y,z)` is finite, nonnegative, real and shaped `(N,N,N)` after
broadcasting sparse coordinates. It has inverse-code-time units. This cubic
ramp has an exactly undamped interior and a C1 transition; the existing quintic
polynomial ramp is C2. The sum of three wall contributions can reach three times
`strength` at a corner.

For substep duration `tau`, amplitude is multiplied by `exp(-W*tau)` and removed
mass uses `-expm1(-2*W*tau)`. The factor of two belongs to the density loss.
Symmetric absorption uses `tau=dt/2` twice per full step; post-step uses `tau=dt`
once. Prepare both arrays once and keep the timestep consistent.

## 3. Preserve synchronization and mass accounting

Use `Absorber(rate, factor, loss_weight, scheme, dt)` with `absorbing_step`.
Its potential callback receives the current wave and returns `(rho, phi)`;
this order differs from `Upotential`. Density/potential must reflect every damping
substep. Sum component losses into the existing history rather than interpreting
mass loss as integration error. Keep disabled absorption allocation-free.

In `evolution/evolve.py`, update width-convention metadata: its current non-tanh
branch says “compact layer width”, which fits this cubic profile. A profile with
other semantics needs its own description. The existing extra memory allowance
fits a static rate plus two factors; time-dependent or component-dependent damping
requires another contract and resource review.

## 4. Validate loss separately from reflection

The example checks interior support, symmetry, nonnegativity, zero strength,
exact dissipative amplitude and component mass balance. It then calls the real
advanced full-step function with Fourier kinetics and zero self-gravity, for both
schemes. After the source edits, add end-to-end `evolve` tests for the new name,
metadata, disabled behavior, CSV history and NPZ/HDF5 outputs. Reuse the existing
absorber/absorption-output tests as templates.

Exact loss accounting does not measure reflection. Before recommending profile
parameters, vary resolution, width, timestep, strength and incidence angle in a
separate wave-packet convergence study.

## Complete executable example

Run this entire block in one fresh process from the repository root. Temporary registration and output are restored/removed at the end.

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

See the [API reference contracts](../../reference-api.md#advanced-integrators) for signatures, shapes and limitations of these functions.
