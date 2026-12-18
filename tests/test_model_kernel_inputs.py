"""Analytic fields and sequence compatibility at the Python/Numba boundary."""

import warnings

import numpy as np
import pytest
from numba import get_num_threads, set_num_threads
from numba.core.errors import NumbaPendingDeprecationWarning

from euskara.models.soliton_model import build_soliton
from euskara.models.ell_model import build_ell
from euskara.models.proca_model import build_proca


@pytest.mark.parametrize('builder', ['soliton', 'ell', 'proca'])
@pytest.mark.parametrize('container', [list, np.asarray], ids=['lists', 'arrays'])
def test_sampled_model_inputs_preserve_analytic_field_without_reflection(builder, container):
    position = container([.12, -.13, .21])
    profile = container([.8, .8, .8])
    position_before = np.array(position, copy=True)
    profile_before = np.array(profile, copy=True)
    axis = np.linspace(-1.5, 1.5, 4)
    grid = (axis[:, None, None], axis[None, :, None], axis[None, None, :])
    velocity = np.array([.4, -.1, .2])
    beta, phase, alpha, t0, cutoff = .3, .6, 1.4, .2, 1.1
    param = (beta, phase, position, alpha)
    initial = np.full((4, 4, 4), .1 + .2j)
    scratch = np.zeros_like(initial)
    kwargs = dict(Plim=cutoff, delta_x=.1, t0=t0)
    angular_factor = 1 / np.sqrt(2) if builder == 'proca' else 1.

    old_threads = get_num_threads()
    try:
        set_num_threads(1)
        with warnings.catch_warnings():
            warnings.simplefilter('error', NumbaPendingDeprecationWarning)
            if builder == 'soliton':
                result = build_soliton(scratch, initial, profile, grid, velocity, param, **kwargs)
            elif builder == 'ell':
                # The normalized l=m=0 harmonic is exactly one.
                result = build_ell(scratch, initial, profile, grid, velocity, param, 0, 0, **kwargs)
            else:
                polarization = np.full_like(initial, angular_factor)
                result = build_proca(scratch, initial, profile, grid, velocity,
                                     (*param, 0), polarization, **kwargs)
    finally:
        set_num_threads(old_threads)

    radius_squared = sum((coordinate - center)**2 for coordinate, center in zip(grid, position_before))
    radial = np.where(alpha * radius_squared <= cutoff**2, alpha * .8, 0.)
    argument = ((alpha * beta - np.dot(velocity, velocity) / 2) * t0 + phase
                + sum(v * coordinate for v, coordinate in zip(velocity, grid)))
    expected = initial + radial * angular_factor * np.exp(1j * argument)
    np.testing.assert_allclose(result, expected, rtol=1e-12, atol=1e-12)
    np.testing.assert_array_equal(position, position_before)
    np.testing.assert_array_equal(profile, profile_before)
    np.testing.assert_array_equal(initial, np.full_like(initial, .1 + .2j))
