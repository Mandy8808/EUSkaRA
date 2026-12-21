"""Numerical regression tests for the standalone spectral package."""

import numpy as np
import pandas as pd
import pytest

from euskara.spectral import (
    Organize, Organize_row, Reference_row, backgroundOper, cheb, chevQuant,
    match_eigenvalues,
)
from euskara.spectral.blocks import linBlock
from euskara.spectral.eigensolver import _eigenvalue_residuals, spectrum, LamJval


def test_cheb_differentiates_a_quadratic():
    derivative, points = cheb(8)

    np.testing.assert_allclose(derivative @ (points**2), 2 * points, atol=1e-12)


def test_chev_quant_maps_and_scales_the_radial_grid():
    radii, derivative, points = chevQuant([0, 6, 3.0])

    np.testing.assert_allclose(radii[[0, -1]], [0.0, 3.0])
    np.testing.assert_allclose(radii, (1.0 - points) * 1.5)
    np.testing.assert_allclose(
        derivative @ radii, -1.5 * np.ones_like(radii), atol=1e-10
    )


def test_background_operators_have_consistent_dimensions():
    sigma = [lambda radius: np.ones_like(radius)]
    potential = [lambda radius: np.zeros_like(radius)]

    sigma_matrices, potential_matrices, inverse, radial, second, radii, lam_star = (
        backgroundOper((sigma, potential), [1, 6, 4.0], (2.0, -1.0), 0.5)
    )

    assert sigma_matrices[0].shape == (5, 5)
    assert potential_matrices[0].shape == (5, 5)
    assert inverse.shape == (5, 5)
    assert radial.shape == (5, 5)
    assert second.shape == (5, 5)
    assert radii.shape == (5,)
    assert lam_star == 1.75

    np.testing.assert_allclose(
        (second - 2 * radial) @ inverse, np.eye(5), atol=1e-10
    )


def test_linear_block_places_the_expected_operator_terms():
    size = 3
    sigma = np.diag([1.0, 2.0, 3.0])
    potential = np.diag([4.0, 5.0, 6.0])
    inverse = np.eye(size)
    second = 2.0 * np.eye(size)

    blocks = linBlock(
        size + 1,
        [sigma],
        [potential],
        inverse,
        second,
        (2.0, 3.0),
        2.0,
    )
    m11, m12, m21, m22, m33 = blocks

    np.testing.assert_allclose(m12, 0.0)
    np.testing.assert_allclose(m21, 0.0)
    np.testing.assert_allclose(m33, m22)
    np.testing.assert_allclose(
        m11[:size, size:],
        second + potential - sigma @ sigma,
    )
    np.testing.assert_allclose(
        m11[size:, :size],
        second + potential - 3 * sigma @ sigma - 2 * sigma @ inverse @ sigma,
    )


def test_eigenvalue_residuals_are_near_zero_for_exact_eigenpairs():
    operator = np.diag([1.0, 2.0, 3.0]).astype(complex)
    eigenvalues = np.array([1.0, 2.0, 3.0], dtype=complex)
    eigenvectors = np.eye(3, dtype=complex)

    diagnostics = _eigenvalue_residuals(operator, eigenvalues, eigenvectors)

    assert np.all(diagnostics["allclose"])
    np.testing.assert_allclose(diagnostics["absolute_residuals"], 0.0, atol=1e-12)
    np.testing.assert_allclose(diagnostics["relative_residuals"], 0.0, atol=1e-12)
    np.testing.assert_allclose(diagnostics["scaled_residuals"], 0.0, atol=1e-12)


def test_eigenvalue_residuals_flag_an_incorrect_eigenpair():
    operator = np.diag([1.0, 2.0, 3.0]).astype(complex)
    eigenvalues = np.array([1.0, 2.0, 3.0], dtype=complex)
    eigenvectors = np.eye(3, dtype=complex)
    eigenvectors[:, 1] = [0.0, 1.0, 1.0]  # not an eigenvector of the operator

    diagnostics = _eigenvalue_residuals(operator, eigenvalues, eigenvectors)

    assert diagnostics["allclose"][0]
    assert not diagnostics["allclose"][1]
    assert diagnostics["allclose"][2]
    assert diagnostics["absolute_residuals"][1] > 1e-3


def test_eigenvalue_residuals_track_the_size_of_the_perturbation():
    operator = np.diag([1.0, 2.0, 3.0]).astype(complex)
    eigenvalues = np.array([1.0, 2.0, 3.0], dtype=complex)

    tiny_perturbation = np.eye(3, dtype=complex)
    tiny_perturbation[0, 1] = 1e-10

    large_perturbation = np.eye(3, dtype=complex)
    large_perturbation[0, 1] = 1e-2

    tiny_diagnostics = _eigenvalue_residuals(operator, eigenvalues, tiny_perturbation)
    large_diagnostics = _eigenvalue_residuals(operator, eigenvalues, large_perturbation)

    # A perturbation below the default tolerance still passes the boolean check...
    assert tiny_diagnostics["allclose"][1]
    # ...while a much larger one is correctly flagged as inconsistent.
    assert not large_diagnostics["allclose"][1]
    # The quantitative residual grows with the size of the perturbation.
    assert (
        tiny_diagnostics["absolute_residuals"][1]
        < large_diagnostics["absolute_residuals"][1]
    )


def test_lamjval_diagnostics_match_the_reported_spectrum():
    functions = ([lambda r: np.exp(-r * r)], [lambda r: -0.3 * np.ones_like(r)])

    for real_only in (False, True):
        spectrum, extra, diagnostics = LamJval(
            functions, 4.0, (1.0, 0.2), 0, "linear",
            Nptos=6, Jval=[0, 1], real=real_only, diagnostics=True,
        )

        assert len(diagnostics) == len(spectrum) == len(extra)
        for (j_spectrum, values), (j_diag, residuals) in zip(spectrum, diagnostics):
            assert j_spectrum == j_diag
            assert residuals["allclose"].shape == values.shape
            assert residuals["absolute_residuals"].shape == values.shape
            # The reported eigenpairs should satisfy the eigenproblem well.
            assert np.all(residuals["absolute_residuals"] < 1e-8)


def test_spectrum_without_diagnostics_keeps_the_four_element_return():
    functions = ([lambda r: np.exp(-r * r)], [lambda r: -0.3 * np.ones_like(r)])

    result = spectrum(functions, [0, 6, 4.0], (1.0, 0.2), 0, "linear")

    assert len(result) == 4


def test_joint_match_avoids_greedy_reuse_and_preserves_input_order():
    previous = np.array([1.1j, 1j, -1j])
    current = np.array([1.01j, 1.2j])
    # Both positive modes are individually closest to 1.01j.
    left, right = match_eigenvalues(previous, current)
    np.testing.assert_array_equal(left, [1.1j, 1j])
    np.testing.assert_array_equal(right, [1.2j, 1.01j])
    np.testing.assert_array_equal(previous, [1.1j, 1j, -1j])
    np.testing.assert_array_equal(current, [1.01j, 1.2j])


def test_repeated_eigenvalues_use_distinct_original_indices():
    rows, cols = match_eigenvalues([1j, 1j, 2j], [2j, 1j, 3j, 1j],
                                   atol=0, return_indices=True)
    np.testing.assert_array_equal(rows, [0, 1, 2])
    assert set(cols[:2]) == {1, 3}
    assert cols[2] == 0


def test_tolerance_is_part_of_the_assignment():
    # The cheapest unconstrained assignment uses the exact match, leaving
    # 0 -> 2+1j outside tolerance. A different permutation admits both pairs.
    rows, cols = match_eigenvalues([0, 1+1j], [1+1j, 2+1j], atol=1, return_indices=True)
    np.testing.assert_array_equal(rows, [0, 1])
    np.testing.assert_array_equal(cols, [0, 1])


def test_tolerance_is_relative_to_each_reference_component():
    left, right = match_eigenvalues([10+1j, 1+10j, 1j], [11+1j, 1.2+10j, .0001+1j],
                                    rtol=.1)
    np.testing.assert_array_equal(left, [10+1j])
    np.testing.assert_array_equal(right, [11+1j])


@pytest.mark.parametrize("a,b", [([], []), ([1], []), ([], [1]), ([1j], [-1j])])
def test_no_admissible_matches(a, b):
    rows, cols = match_eigenvalues(a, b, atol=0, return_indices=True)
    assert rows.shape == cols.shape == (0,)
    assert rows.dtype.kind == cols.dtype.kind == "i"


@pytest.mark.parametrize("values", [1j, [[1j]], [np.nan], [complex(1, np.inf)]])
def test_matching_requires_finite_vectors(values):
    with pytest.raises(ValueError, match="previous"):
        match_eigenvalues(values, [])
    with pytest.raises(ValueError, match="current"):
        match_eigenvalues([], values)


@pytest.mark.parametrize("tol", [-1, True, np.inf, np.nan, 1j, [0.1]])
def test_invalid_matching_tolerances(tol):
    with pytest.raises(ValueError, match="rtol"):
        match_eigenvalues([1], [1], rtol=tol)
    with pytest.raises(ValueError, match="atol"):
        match_eigenvalues([1], [1], atol=tol)


@pytest.mark.parametrize("second", [1j, 1.008j])
def test_organize_keeps_every_mode_and_preserves_metadata_and_labels(second):
    data = pd.DataFrame([[40, 1j, second, 2j], [50, 2j, 1.001j, 1.007j]],
                        index=["coarse", "fine"], columns=["N", "a", "b", "c"])
    original = data.copy()
    result = Organize(data)
    pd.testing.assert_frame_equal(data, original)
    assert result.index.equals(data.index) and result.columns.equals(data.columns)
    pd.testing.assert_series_equal(result["N"], data["N"])
    fine = result.iloc[1, 1:].to_numpy()
    np.testing.assert_array_equal(np.sort(fine), [1.001j, 1.007j, 2j])
    assert fine[2] == 2j
    if second != 1j:
        np.testing.assert_array_equal(fine, [1.001j, 1.007j, 2j])


def test_organize_ignores_numeric_metadata_and_promotes_mixed_columns():
    data = pd.DataFrame([[0, 1, 2.0], [1, 2, 1.005]], index=[5, 6])
    reference, pivot = Reference_row(data)
    assert pivot == 0
    result = Organize_row(1, reference, data, 1e-2, 1e-3)
    assert result is data
    np.testing.assert_array_equal(result.iloc[1], [1, 1.005, 2])


def test_organize_preserves_unmatched_modes_and_missing_entries():
    data = pd.DataFrame([["a", np.nan, 8j, 1j], ["b", 1j, 2j, 3j],
                         ["c", 2j, np.inf, 9j]])
    assert Reference_row(data)[1] == 1
    result = Organize(data)
    np.testing.assert_array_equal(result.iloc[0, 1:].to_numpy(complex), [1j, np.nan, 8j])
    np.testing.assert_array_equal(result.iloc[2, 1:].to_numpy(complex), [np.inf, 2j, 9j])
    incomplete = data.iloc[[0, 2]]
    assert Reference_row(incomplete) == (None, None)
    copy = Organize(incomplete)
    assert copy is not incomplete
    pd.testing.assert_frame_equal(copy, incomplete)
