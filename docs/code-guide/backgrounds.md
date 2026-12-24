# Background pipeline: central values to radial profiles

**English** · [Español](../es/code-guide/backgrounds.md)

[Code guide](index.md) · [Stationary solutions](../stationary-solutions/index.md)

A background calculation solves a radial boundary problem. Integrating an
arbitrary central value produces a profile, but does not establish that it is
the desired stationary solution. Shooting and optional boundary fitting select
the central values before profile sampling and asymptotic extension.

```mermaid
flowchart TD
    P[Central amplitudes and potential brackets] --> S[MultFreq_solveG2]
    S --> R[solve_ivp with systemMultifrequency]
    R --> E[Zeros of amplitudes and derivatives]
    E --> U[Update active field bracket]
    U --> R
    E --> C[Selected central potentials and outer radius]
    C --> F[Optional sensitivity-based fitting]
    F --> D[profilesFromSolut]
    C --> D
    D --> Q[Mass and energy diagnostics]
    D --> X[Optional asymptotic extension and interpolation]
```

## Responsibilities and contracts

| Stage | Source and function | Data contract |
| --- | --- | --- |
| Radial equations | [systems.py](../../euskara/backgrounds/systems.py), `systemMultifrequency` | `y` has length `4*C`: alternating `f_i, df_i` for all fields, then alternating `u_i, du_i`. `arg=(C, LambT, gamma)`; returns derivatives in the same order. For multiple fields `gamma=0`. |
| Single-field RHS | [systems.py](../../euskara/backgrounds/systems.py), `system` | State `[f, df, u, du]`; `arg=(sumpComp, LambT, gamma)`, where `sumpComp` is supplied density, not a field count. Uses a regular-origin branch at `r=0`. |
| Shooting orchestration | [solvers](../../euskara/backgrounds/solvers/__init__.py), `MultFreq_solveG2` | `Ini0` has `3*C` entries: alternating `f_i, df_i`, then `du_i`; `Uintrs` contains `C` two-endpoint brackets for `u_i(0)`. Returns `(u0, radius, amplitude_events)` or `None` on loop exhaustion. Event counts and a narrowed bracket must still be checked. |
| Bracket helpers | [shooting.py](../../euskara/backgrounds/shooting.py), `shoot`, `identify`, `freq_shoot` | `shoot` takes a midpoint. Event arrays alternate amplitude zeros and derivative zeros. `identify` selects a field; `freq_shoot` returns a new interval and event radius. These helpers do not integrate the ODE. |
| Boundary correction | [fitting.py](../../euskara/backgrounds/fitting.py), `fitting` | Corrects unknown entries of an augmented initial vector using sensitivity equations and boundary masks. Returns the corrected vector; see [fitting workflow](../workflows/background-fitting.md) for mask semantics. |
| Dense sampling | [profiles.py](../../euskara/backgrounds/profiles.py), `profilesFromSolut` | Integrates supplied central values and returns a nine-element tuple described below. Does not call shooting. |
| Tail construction | [asymptotics.py](../../euskara/backgrounds/asymptotics.py) | Problem-dependent profile extension; choose the single/multiple-field function and check its normalization and matching radius in the research example. |
| `RadialProfile`, `load_profile` | [initial_data.py](../../euskara/backgrounds/initial_data.py) | Physical profiles, conversion and initial data loading |
| Radial observables | [background_conserv_quant.py](../../euskara/observables/background_conserv_quant.py), `massVal`, `energEng` | Consume radial samples and density, with the selected `gamma` convention. No files are written. |

`profilesFromSolut` has two input layouts:

- `mult=False`: `(f0, rmax, gamma, LambT, nodes, unused, met, Rtol, Atol, u0)`.
  The embedded method and tolerances override the corresponding keyword values.
- `mult=True`: `(*u0, rmax, f0, nodes, LambT)`, with lists of `C` central
  amplitudes and node counts; the method/tolerances come from keywords.

The return is `(energy, mass, r, f, df, u, du, LambT, gamma)`.
The four profile groups are lists of `C` arrays, each aligned with `r`.
On successful integration `r.shape == (Nptos,)`. The integration must reach the requested endpoint with finite values. See [the three methods](../workflows/background-fitting.md).

An important existing behavior: every entry in the returned `mass` list is
computed from the **same total density**, `sum(f_i**2)`. It is not a list of
component masses. To obtain component masses, call `massVal` on each `f_i**2`
with the same radial weight. `energy` uses the total density and the respective
central `u_i`; it is not a generic sum of dynamical component energies.

For `gamma=1`, the stored `f` is a reduced amplitude: the physical radial
amplitude includes `r**gamma`. `massVal(r, sum(f_i**2), gamma=gamma)` includes
that factor through `r**(2*(gamma+1))`; do not apply it twice. A model taking
physical profile amplitudes requires the appropriate reconstruction first.

## Minimal executable example

This integrates a short initial-value problem with arbitrary central values.
It verifies sampling and mass accounting; it deliberately makes no claim of
having found a decaying stationary solution. For the full shooting/fitting
sequence use the [background notebooks](../../notebooks/backgrounds/).

```python
import numpy as np
from euskara.backgrounds import profilesFromSolut
from euskara.observables import massVal

# One field: select central amplitude/potential and a short radial interval.
seed = (0.5, 1.0, 0, 0.0, [], None, "RK45", 1e-8, 1e-10, 0.0)
energy, mass, r, f, df, u, du, coupling, gamma = profilesFromSolut(
    seed, Nptos=32,
)
assert r.shape == (32,) and np.isclose(r[-1], seed[1])
assert all(np.isfinite(values).all() for values in (r, f, df, u, du))

# The returned f is amplitude. Form density once, before mass integration.
density = np.sum(np.abs(np.asarray(f))**2, axis=0)
independent_mass = massVal(r, density, gamma=gamma)
np.testing.assert_allclose(mass, [independent_mass], rtol=1e-10)

# An independent analytic density checks the radial weight and normalization.
unit_density_mass = massVal(r, np.ones_like(r), integrationMetho="simpson")
np.testing.assert_allclose(unit_density_mass, 4*np.pi/3, rtol=1e-12)
assert np.isfinite(energy).all()
print("Background sampling and radial mass: OK")
```

## Hand-off to another pipeline

Spectral operators accept **callables**, not the nine-element tuple. Interpolate
each `f_i` and `u_i` on a domain that contains every collocation radius and
verify tail matching before allowing extrapolation. Spectral `u` represents the
effective background variable of its equations; see [spectral contracts](spectral.md).

Evolution models accept profile arrays with their sampling spacing `dr` and
model-specific scaling/polarization parameters. They do not consume the
shooting return automatically. Check the amplitude reconstruction, component
count, tail behavior and resolution before calling the model. Keep plotting
and saved output in the calling notebook/script; radial RHS functions should
remain numerical functions without file effects.

See the [API reference contracts](../reference-api.md#advanced-backgrounds) for signatures, shapes and limitations of these functions.

The [matching example](../../notebooks/backgrounds/05_asymptotic_matching.ipynb) compares numerical and analytic tails, measures particle drift and initializes a 3D field. See the [derivation and checks](../workflows/background-fitting.md).

For a free scalar multiplet, see [ℓ-boson backgrounds and their three normalizations](../workflows/background-fitting.md#ell-boson-backgrounds).
