"""Scientific and input-contract checks for radial/time averages."""
import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from euskara.observables import angular_average, temporal_average
from euskara.core.grids import RealGrid


def test_constant_stacked_sparse_grid_and_empty_shells():
    grid, radius = RealGrid(8, 16)
    r, profiles, counts = angular_average(
        np.stack([np.ones_like(radius), 3 * np.ones_like(radius)]), grid, [0, .01, 1, 2, 3])
    assert_array_equal(r, [.005, .505, 1.5, 2.5])
    assert counts[0] == 0
    assert np.isnan(profiles[:, 0]).all()
    assert_allclose(profiles[:, 1:], [[1, 1, 1], [3, 3, 3]])


def test_shell_membership_center_and_last_edge():
    axes = [np.arange(-3., 4.) + c for c in (1, 2, 3)]
    x, y, z = np.meshgrid(*axes, indexing='ij')
    radius = np.sqrt((x-1)**2 + (y-2)**2 + (z-3)**2)
    field = 2 + radius**2
    edges = [0, 1, 2]
    _, profiles, counts = angular_average(field, dict(zip('xyz', axes)), edges, center=(1, 2, 3))
    masks = [radius < 1, (radius >= 1) & (radius <= 2)]
    assert_allclose(profiles, [field[m].mean() for m in masks])
    assert_array_equal(counts, [m.sum() for m in masks])


def test_spherical_gaussian_thin_shell_accuracy():
    grid, radius = RealGrid(8, 80)
    r, profiles, counts = angular_average(np.exp(-radius**2), grid, np.linspace(.5, 2, 16))
    assert (counts > 0).all()
    assert_allclose(profiles, np.exp(-r**2), rtol=.04)


def test_irregular_time_linear_profile_and_interpolated_window():
    times = np.array([0., .1, 1., 4.])
    profiles = 2 * times[:, None] + np.array([1., 5.])
    assert_allclose(temporal_average(profiles, times), [5, 9])
    assert_allclose(temporal_average(profiles, times, t_start=.5, t_end=3), [4.5, 8.5])
    t, means = temporal_average(profiles, times, t_start=.5, t_end=3, cumulative=True)
    assert_array_equal(t, [.5, 1, 3])
    assert np.isnan(means[0]).all()
    assert_allclose(means[1:], [[2.5, 6.5], [4.5, 8.5]])


def test_empty_shell_nan_propagates_and_scalar_series():
    assert_allclose(temporal_average([0, 2, 8], [0, 1, 4]), 4)
    result = temporal_average([[1, np.nan], [3, np.nan]], [0, 2])
    assert result[0] == 2 and np.isnan(result[1])


@pytest.mark.parametrize('times', [[0], [0, 0], [1, 0], [0, np.nan]])
def test_bad_times(times):
    with pytest.raises(ValueError):
        temporal_average(np.ones(len(times)), times)


@pytest.mark.parametrize('kwargs', [dict(t_start=-1), dict(t_end=5), dict(t_start=1,t_end=1), dict(t_end=np.nan)])
def test_bad_window(kwargs):
    with pytest.raises(ValueError):
        temporal_average([1, 2, 3], [0, 1, 4], **kwargs)


def test_invalid_spatial_inputs():
    axis = np.arange(-2., 3.)
    field = np.ones((5, 5, 5))
    for data, axes, edges in [
        (field, [axis]*3, [0, 3]),
        (field, [axis]*3, [0, 1, 1]),
        (field, [axis]*3, [-1, 1]),
        (field, [axis**3]*3, [0, 1]),
        (field[0], [axis]*3, [0, 1]),
        (field.astype(complex), [axis]*3, [0, 1]),
        (field*np.nan, [axis]*3, [0, 1]),
    ]:
        with pytest.raises(ValueError):
            angular_average(data, axes, edges)
