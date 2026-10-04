"""Diagnostic selection must reuse current arrays and existing FFT plans."""
from types import SimpleNamespace

import numpy as np
import pytest

from euskera.evolution import diagnostics
from euskera.io import OutputConfig, SaveRule
from euskera.io.selected_output import OutputSchedule


@pytest.mark.parametrize('scheduled', [False, True])
def test_diagnostics_use_requested_flags_and_existing_plans(monkeypatch, scheduled):
    psi = np.zeros((1, 2, 2, 2), dtype=complex)
    rho = np.zeros((2, 2, 2))
    phi = np.ones_like(rho)
    grids = SimpleNamespace(radius=rho, k_squared=phi)
    fft, ifft = object(), object()
    positions = [(0, 0, 0)]
    flags = {'Numb_Part': True, 'Energ': True, 'Pi': False, 'Ji': False, 'Frequency': False}
    schedule = (OutputSchedule(OutputConfig(rules=[SaveRule('diagnostics', ['Energ'])]), 1., flags)
                if scheduled else None)
    result = np.empty(1 if scheduled else 2, dtype=object)
    result[:] = [7.] if scheduled else [3., 7.]
    def compute(data, requested, config, *, obj2, methodEnerg, max_pos):
        assert data[0] is psi and data[1] is rho and data[2] is phi
        assert obj2[0] is fft and obj2[1] is ifft
        assert max_pos is positions and methodEnerg == 2
        assert [key for key, value in requested.items() if value] == (['Energ'] if scheduled else ['Numb_Part', 'Energ'])
        return result
    monkeypatch.setattr(diagnostics.cq, 'Conserv', compute)
    sample = diagnostics.compute_sample_diagnostics(
        psi=psi, rho=rho, phi=phi, grids=grids, kvec=[],
        simulation_parameters={'methodEnerg': 2}, comp_conserv=flags,
        fft=fft, ifft=ifft, sample_positions=positions, output_schedule=schedule,
        selected=schedule.outputs_at(0, 0.) if schedule else None,
    )
    assert sample.values is result
    assert sample.by_name == ({'Energ': 7.} if scheduled else {'Numb_Part': 3., 'Energ': 7.})


def test_no_requested_diagnostics_skips_calculation(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Conserv must not run without requested diagnostics')
    monkeypatch.setattr(diagnostics.cq, 'Conserv', unexpected)
    sample = diagnostics.compute_sample_diagnostics(
        psi=None, rho=None, phi=None, grids=None, kvec=None,
        simulation_parameters={}, comp_conserv={'Energ': False},
        fft=None, ifft=None, sample_positions=None,
    )
    assert sample.values is None and sample.by_name == {}
