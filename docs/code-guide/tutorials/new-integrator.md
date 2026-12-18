# Add a reference time integrator

**English** · [Español](../../es/code-guide/tutorials/new-integrator.md)

[Extension guide](../extensions.md) · [Code guide](../index.md)

Implement a readable, complete Strang P–K–P loop and run it through the current
pipeline. It is a reference implementation of the same second-order splitting as
PKP, without combining neighboring kicks; it is not a new higher-order method.
The example uses NumPy FFTs and supports conservative evolution only.

## 1. Locate stepping and dispatch

Place a permanent implementation in `euskara/evolution/integrators/reference.py`.
[Implementation](../../../euskara/evolution/integrators/dispatcher.py) currently selects PKP or the absorbing route using `absorber_enabled`;
there is no `integrator=` configuration option or general integrator registry.
The example substitutes the conservative callable inside a scoped test patch.
This demonstrates the connection without adding a public selector or changing
other processes. Do not use this patch as a production plugin mechanism.

## 2. Keep a synchronized state

Use `EvolutionState`, `EvolutionGrids`, `IntegratorParameters` and the supplied
`TimePlan`. Its `dt`, `num_steps` and `save_every` are authoritative; saving must
not change the timestep. Potential kicks use `phi + lambda_value*rho/2` and the
kinetic multiplier is `exp(-i*dt*k²/2)`. Recompute total density and potential after
the kinetic step. Complete the second half-kick before any diagnostic or output.
The function returns `(rho, phi)`; it does not turn `EvolutionState` into a
synchronized result container. `evolve` still returns `None`.

## 3. Reuse diagnostics and writer lifecycle

Select samples through the existing calendar and optional `OutputSchedule`.
Call `compute_sample_diagnostics` with synchronized local arrays, then
`save_sample`. The coordinator already saves the initial state: do not duplicate
it. Finalize only after successful completion, so failures retain recoverable
snapshots. A method with absorption must also preserve component losses and
`AbsorptionHistory`; rejecting absorption is appropriate for this limited example.

## 4. Verify before exposing selection

Checks below include exact plane-wave/constant-potential phase, second-order
convergence against an independently diagonalized finite-grid Hamiltonian, mass
conservation and all saved fields/times against PKP. The pipeline comparison uses
selective volume output with diagnostics disabled; extend coverage to enabled
diagnostics, legacy output, interruption/recovery and supported backends before
production use. The NumPy reference allocates more work arrays and is not a performance replacement.

For permanent user selection, add a validated field to `EvolutionConfig`, preserve
PKP as the default, route it in the dispatcher and reject incompatible absorption
before output creation. Record the method in run metadata and review memory
estimates. Do not overload `potential_solver`: that selects gravity, not time integration.

## Complete executable example

Run this entire block in one fresh process from the repository root. Temporary registration and output are restored/removed at the end.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import euskara as eu
from euskara.evolution.integrators import dispatcher
from euskara.evolution.potential import Upotential
from euskara.evolution.diagnostics import compute_sample_diagnostics
from euskara.evolution.output import save_sample, finalize_output


def reference_step(psi, phi, rho, dt, k_squared, coupling, potential):
    # Complete P(dt/2) K(dt) P(dt/2); no pending kick at sampling time.
    psi = psi * np.exp(-.5j * dt * (phi + .5 * coupling * rho))
    psi = np.fft.ifftn(np.fft.fftn(psi, axes=(-3, -2, -1))
                      * np.exp(-.5j * dt * k_squared), axes=(-3, -2, -1))
    phi, rho = potential(np.abs(psi)**2)
    psi *= np.exp(-.5j * dt * (phi + .5 * coupling * rho))
    return psi, phi, rho


def reference_strang(field_components, state, params, grids, obj, kvec,
                     simulation_parameters, comp_conserv, data_save_obj,
                     info=False, output_schedule=None, *, time_plan):
    if simulation_parameters.get("absorber_enabled", False):
        raise ValueError("This reference integrator does not implement absorption")
    if not params.opening_half_kick:
        raise ValueError("The reference integrator requires a synchronized initial state")
    psi, phi, rho = state.psi.copy(), state.phi.copy(), state.rho.copy()
    def potential(component_density):
        return Upotential(field_components, component_density, grids.radius,
                          grids.real_fft_k_squared, params.num_threads,
                          cmass=params.cmass, resol=params.resol, obj=obj)
    def forward(wave):
        return np.fft.fftn(wave, axes=(-3, -2, -1))
    def inverse(wave):
        return np.fft.ifftn(wave, axes=(-3, -2, -1))
    for step in range(1, time_plan.num_steps + 1):
        psi, phi, rho = reference_step(psi, phi, rho, time_plan.dt,
                                      grids.k_squared, params.lambda_value, potential)
        if step % time_plan.save_every:
            continue
        index, time = step // time_plan.save_every, step * time_plan.dt
        selected = (None if output_schedule is None else output_schedule.outputs_at(index, time))
        if output_schedule is not None and not selected:
            continue
        diagnostics = compute_sample_diagnostics(
            psi=psi, rho=rho, phi=phi, grids=grids, kvec=kvec,
            simulation_parameters=simulation_parameters, comp_conserv=comp_conserv,
            fft=forward, ifft=inverse, sample_positions=params.sample_positions,
            output_schedule=output_schedule, selected=selected)
        save_sample(sample_index=index, physical_time=time, psi=psi, rho=rho,
                    phi=phi, diagnostics=diagnostics, data_save_obj=data_save_obj,
                    resol=params.resol, output_schedule=output_schedule, selected=selected)
    # Finalize only on success; an exception must leave recoverable snapshots.
    finalize_output(data_save_obj=data_save_obj, output_schedule=output_schedule)
    return rho, phi


# Independent exact phase: one periodic Fourier mode with a constant potential.
n, length, dt, constant = 8, 4., .03, .7
axis = (np.arange(n) + .5) * length / n - length / 2
k = 2 * np.pi * np.fft.fftfreq(n, d=length/n)
k_squared = k[:, None, None]**2 + k[None, :, None]**2 + k[None, None, :]**2
wave = np.broadcast_to(np.exp(2j*np.pi*axis[:, None, None]/length), (1, n, n, n)).copy()
phi = np.full((n, n, n), constant)
rho = np.ones_like(phi)
actual, _, _ = reference_step(wave, phi, rho, dt, k_squared, 0.,
                              lambda density: (phi.copy(), density.sum(axis=0)))
expected = wave * np.exp(-1j * dt * ((2*np.pi/length)**2/2 + constant))
np.testing.assert_allclose(actual, expected, atol=1e-12)

# Independent finite-grid reference for a noncommuting, fixed V(x).
# Diagonalizing the 1D Hamiltonian avoids comparing two split-step algorithms.
potential_x = .4*np.cos(2*np.pi*axis/length)
kinetic = np.fft.ifft((k**2/2)[:, None]*np.fft.fft(np.eye(n), axis=0), axis=0)
eigenvalues, vectors = np.linalg.eigh(kinetic + np.diag(potential_x))
initial_x = 1 + .2*np.cos(2*np.pi*axis/length)
duration = .4
exact_x = vectors @ (np.exp(-1j*duration*eigenvalues)*(vectors.conj().T @ initial_x))
fixed_phi = np.broadcast_to(potential_x[:, None, None], (n, n, n)).copy()
errors = []
for count in (4, 8, 16):
    current = np.broadcast_to(initial_x[None, :, None, None], (1, n, n, n)).astype(complex).copy()
    density = np.sum(np.abs(current)**2, axis=0)
    for _ in range(count):
        current, _, density = reference_step(current, fixed_phi, density, duration/count,
            k_squared, 0., lambda values: (fixed_phi.copy(), values.sum(axis=0)))
    errors.append(np.linalg.norm(current[0, :, 0, 0]-exact_x))
assert errors[0]/errors[1] > 3.5 and errors[1]/errors[2] > 3.5

# Exercise the real preparation, dispatch, sampling, writers and readers.
models = {"gaussian_function": [dict(positions_gaussiana=[0., 0., 0.],
                                    sigma=[.5, .5, .5], amplitude=1.)]}
settings = eu.EvolutionConfig(resol=8, gridlength=4., tmax=.02, lambda_value=.2)
with TemporaryDirectory() as directory:
    def run(name):
        address = str(Path(directory) / name)
        eu.evolve(models, evolution_config=settings,
                  output_config=eu.OutputConfig(address=address, save_number=2,
                      rules=[eu.SaveRule("volume", ["psi", "rho", "phi"], selection=eu.All())]),
                  diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False))
        return {key: eu.read_output(address, "volume_"+key) for key in ("psi", "rho", "phi")}
    baseline = run("pkp")
    # Demonstration routing only: no public integrator= setting exists today.
    with patch.object(dispatcher.pkp, "PKP", reference_strang):
        reference = run("reference")
    for key in baseline:
        np.testing.assert_allclose(reference[key]["data"], baseline[key]["data"], atol=1e-11)
        np.testing.assert_allclose(reference[key]["time"], baseline[key]["time"])
    masses = np.sum(np.abs(reference["psi"]["data"])**2, axis=(-4, -3, -2, -1))
    np.testing.assert_allclose(masses, masses[0], rtol=1e-12)
print("Integrator: exact phase and synchronized pipeline outputs passed.")
```

See the [API reference contracts](../../reference-api.md#advanced-integrators) for signatures, shapes and limitations of these functions.
