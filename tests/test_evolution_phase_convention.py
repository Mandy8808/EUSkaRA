"""Analytic phase evolution for i*dpsi/dt = (-laplacian/2 + V)*psi."""
import numpy as np
import pytest

from euskara.core.grids import KGrid, RealGrid
from euskara.evolution.absorber import Absorber
from euskara.evolution.integrators import pkp, absorbing, EvolutionState, EvolutionGrids, IntegratorParameters
from euskara.evolution.preparation import TimePlan
from euskara.io.absorption import AbsorptionHistory


@pytest.mark.parametrize("backend", ["numpy", "pyfftw"])
@pytest.mark.parametrize("route", ["pkp", "symmetric", "post_step"])
@pytest.mark.parametrize("save_every", [1, 3])
@pytest.mark.parametrize("mode,offset,coupling", [(1, 0., 0.), (0, -.7, 0.), (2, -.7, .3)])
def test_plane_wave_phase_in_actual_integrators(tmp_path, monkeypatch, backend, route,
                                              save_every, mode, offset, coupling):
    if backend == "pyfftw":
        fftw = pytest.importorskip("pyfftw")
        monkeypatch.setattr(absorbing, "pyfftw", fftw)
    else:
        monkeypatch.setattr(absorbing, "pyfftw", None)
    monkeypatch.setattr(pkp, "pyfftwOpt", backend == "pyfftw")
    n, length = 8, 2*np.pi
    (x, _, _), radius = RealGrid(length, n)
    kvec, k2 = KGrid(length, n)
    _, rk2 = KGrid(length, n, realspace=True)
    psi0 = np.broadcast_to(np.sqrt(2)*np.exp(1j*mode*x), (1, n, n, n)).copy()
    rho0 = np.full((n, n, n), 2.)
    phi0 = np.full_like(rho0, offset)

    class ConstantPotential:
        # Uniform density has zero periodic self-gravity; offset fixes its gauge.
        def solve(self, rho):
            return np.full_like(rho, offset)

    module = pkp if route == "pkp" else absorbing
    samples = []
    monkeypatch.setattr(module, "save_sample", lambda **sample: samples.append(
        (sample["physical_time"], sample["psi"].copy())))
    monkeypatch.setattr(module, "finalize_output", lambda **kwargs: None)
    plan = TimePlan(dt=.07, num_steps=6, save_every=save_every)
    params = IntegratorParameters(True, 1, 0., n, coupling, None)
    args = (1, EvolutionState(psi0.copy(), rho0, phi0), params,
            EvolutionGrids(radius, k2, rk2), ConstantPotential(), kvec,
            {"gridlength": length, "methodEnerg": 1}, {}, {})
    if route == "pkp":
        pkp.PKP(*args, time_plan=plan)
    else:
        zero = np.zeros_like(rho0)
        absorber = Absorber(zero, np.ones_like(zero), zero, route, plan.dt)
        with AbsorptionHistory(tmp_path, [2*length**3]) as history:
            absorbing.evolve(*args, time_plan=plan, absorber=absorber, absorption_balance=history)
    assert len(samples) == plan.num_steps // save_every
    # rho=2, hence nonlinear potential lambda*rho/2 = lambda.
    omega = mode**2/2 + offset + coupling
    for time, evolved in samples:
        np.testing.assert_allclose(evolved, psi0*np.exp(-1j*omega*time), rtol=2e-12, atol=2e-12)
