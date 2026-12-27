"""Polarization, radial coefficients, and resolution comparisons."""
import numpy as np
import pytest

from euskara.spectral import LamJval, compare_mode_reports, extract_mode, mode_report


def _records(values, vectors, j=1, residuals=None):
    if residuals is None:
        residuals = np.zeros(len(values))
    r = np.arange(1, len(vectors) // 6 + 1, dtype=float)
    diagnostics = {"absolute_residuals": np.array(residuals), "scaled_residuals": np.array(residuals)}
    return [[j, [r, np.asarray(values), vectors]]], [[j, diagnostics]]


def _table(values, blocks, residuals=None, **options):
    vectors = np.eye(6)[:, 2 * np.asarray(blocks, int)]
    data = _records(values, vectors, residuals=residuals)
    return mode_report(*data, J=1, polarization="linear", **options)


@pytest.mark.parametrize("polarization,sectors,names", [
    ("linear", ["longitudinal", "transverse", "transverse"], ["x", "y", "z"]),
    ("circular", ["in-plane", "in-plane", "normal"], ["x", "y", "z"]),
    ("radial", ["polar", "polar", "toroidal"], ["radial", "poloidal", "toroidal"]),
    ("multifrequency", ["occupied", "occupied", "unoccupied"], ["x", "y", "z"]),
])
def test_three_component_pairs_and_both_halves(polarization, sectors, names):
    # Populate A of the first and third blocks, B of the second.
    data = _records([1j, 1j, 1j], np.eye(6)[:, [0, 3, 4]])
    occupied = ("x", "y") if polarization == "multifrequency" else None
    table = mode_report(*data, J=1, polarization=polarization, occupied=occupied)
    assert table["sector"].tolist() == sectors
    assert table["component"].tolist() == names
    np.testing.assert_array_equal(table[["w_" + c for c in names]], np.eye(3))


def test_radial_monopole_has_no_physical_tangential_harmonic():
    data = _records([1j, 2j, 3j], np.eye(6)[:, ::2], j=0)
    table = mode_report(*data, J=0, polarization="radial")
    assert table["sector"].tolist() == ["radial", "auxiliary", "auxiliary"]


def test_weights_use_radial_quadrature_and_are_phase_and_scale_invariant():
    v = np.zeros(18, complex)
    v[0] = 1  # r*A_x at the first interior point
    v[10] = 1j  # r*B_y at the middle point
    data = _records([.001j, 1j], np.column_stack([v, v * 3j]))
    table = mode_report(*data, J=1, polarization="multifrequency", occupied=["x", "y"])
    assert table["component"].tolist() == ["x+y", "x+y"]
    assert table["near_zero"].tolist() == [True, False]
    np.testing.assert_allclose(table["w_x"], 1 / (1 + np.sqrt(2)))
    np.testing.assert_allclose(table["w_x"] + table["w_y"], 1)
    assert (table["w_z"] == 0).all()


def test_negligible_leakage_does_not_change_sector_or_hide_raw_weights():
    v = np.array([1., 0, 0, 0, .01, 0])[:, None]
    data = _records([1j], v)
    table = mode_report(*data, J=1, polarization="linear")
    assert table.loc[0, "component"] == "x"
    assert table.loc[0, "w_z"] > 0
    strict = mode_report(*data, J=1, polarization="linear", component_tol=1e-6)
    assert strict.loc[0, "sector"] == "mixed"
    assert strict.loc[0, "component"] == "x+z"


def test_invalid_vectors_are_flagged_and_excluded_from_comparison():
    vectors = np.zeros((6, 2))
    vectors[2, 1] = np.nan
    report = mode_report(*_records([.2, 1j], vectors), J=1, polarization="linear")
    assert report["unreliable"].all()
    assert not report[["growing", "near_zero", "oscillatory"]].any().any()
    assert compare_mode_reports(report, report).loc[0, "status"] == "unavailable"


@pytest.mark.parametrize("polarization", ["linear", "circular", "radial", "multifrequency"])
def test_extract_exact_solver_column_and_undo_radial_rescaling(polarization):
    count = 3 if polarization == "multifrequency" else 1
    data = ([lambda r: np.exp(-r*r)] * count, [lambda r: -.3*np.ones_like(r)] * count)
    _, extra, checks = LamJval(data, 4., (0., 0.), float(polarization == "circular"),
                               polarization, Nptos=8, Jval=[2, 0], real=False, diagnostics=True)
    table = mode_report(extra, checks, J=2, polarization=polarization)
    idx = table.sort_values("scaled_residual").index[0]
    result = extract_mode(extra, J=2, mode=idx, polarization=polarization)
    assert result["eigenvalue"] == table.loc[idx, "eigenvalue"]
    assert table.loc[idx, "absolute_residual"] == checks[0][1]["absolute_residuals"][idx]
    assert table.loc[idx, "scaled_residual"] == checks[0][1]["scaled_residuals"][idx]
    original = extra[0][1][2][:, idx]
    np.testing.assert_array_equal(result["vector"], original)
    assert not np.shares_memory(result["vector"], original)
    rebuilt = np.concatenate([result["radii"] * part
                              for pair in result["components"].values() for part in pair])
    np.testing.assert_allclose(rebuilt, original, atol=1e-14)


def test_select_after_filtering_and_compare_each_sector_separately():
    old = _table([.001j, .02j, 1j, -1j, 1.1j, -1.1j], [0, 0, 0, 0, 1, 1],
                 [0, 1e-6, 0, 0, 0, 0])
    new = _table([.002j, 1.01j, -1.01j, 1.1j, -1.1j], [0, 1, 1, 0, 0])
    report = compare_mode_reports(old, new, n_modes=1).set_index(["sector", "near_zero"])
    assert report.loc[("longitudinal", True), "max_absolute"] == pytest.approx(.001)
    assert report.loc[("longitudinal", True), "status"] == "absolute only"
    assert report.loc[("longitudinal", False), "max_relative"] == pytest.approx(.1/1.1)
    assert report.loc[("transverse", False), "max_relative"] == pytest.approx(.09/1.01)


def test_short_and_empty_samples_cannot_pass():
    small = _table([.001j, .002j], [0, 0])
    other = _table([.001j, 1j, -1j], [0, 0, 0])
    assert compare_mode_reports(small, small)["status"].tolist() == ["unavailable", "absolute only"]
    assert compare_mode_reports(other, other)["status"].tolist() == ["incomplete", "absolute only"]
    assert compare_mode_reports(other, other, n_modes=1)["status"][0] == "within tolerance"
    changed = _table([1j, 2j], [0, 0])
    assert compare_mode_reports(other, changed, n_modes=1)["status"][0] == "band changed"
    empty = _table([], [])
    assert compare_mode_reports(empty, empty).empty


def test_incompatible_sectors_and_invalid_selections():
    data = _records([1j], np.eye(6)[:, :1])
    table = mode_report(*data, J=1, polarization="linear")
    for key, value in [("J", 2), ("polarization", "radial")]:
        with pytest.raises(ValueError):
            compare_mode_reports(table, table.assign(**{key: value}))
    with pytest.raises(ValueError, match="selection"):
        compare_mode_reports(table, _table([1j], [0], near_zero_threshold=.03))
    for mode in [-1, 1, 0.5, True]:
        with pytest.raises(ValueError):
            extract_mode(data[0], J=1, mode=mode, polarization="linear")
    for kwargs in (dict(component_tol=.5), dict(occupied=["x"]), dict(component_tol=np.nan)):
        with pytest.raises(ValueError):
            mode_report(*data, J=1, polarization="radial", **kwargs)
    with pytest.raises(ValueError, match="J=3"):
        mode_report(*data, J=3, polarization="linear")
    with pytest.raises(ValueError, match="column"):
        mode_report(*_records([1j], np.eye(6)), J=1, polarization="linear")


def test_zero_potential_unoccupied_block_tracks_the_box_not_the_occupied_spectrum():
    def zero(r):
        return np.zeros_like(r)

    def potential(r):
        return -.3 * np.ones_like(r)

    amplitudes = [lambda r: np.exp(-r*r), lambda r: np.exp(-r*r/3), zero]
    functions = (amplitudes, [potential, potential, zero])
    reports = []
    for radius in (40., 80.):
        _, extra, checks = LamJval(functions, radius, (0., 0.), 0, "multifrequency",
                                   Nptos=24, Jval=[0], real=False, diagnostics=True)
        table = mode_report(extra, checks, J=0, polarization="multifrequency",
                            occupied=("x", "y"))
        z = table.loc[table["sector"] == "unoccupied"]
        assert (z["component"] == "z").all()
        np.testing.assert_allclose(z["w_z"], 1.)
        np.testing.assert_allclose(abs(z["eigenvalue"].iloc[:4]),
                                   (np.pi / radius)**2 * np.array([1, 1, 4, 4]), rtol=1e-8)
        reports.append(table)
    result = compare_mode_reports(*reports)
    band = result.loc[~result["near_zero"]].set_index("sector")
    assert band.loc["unoccupied", "status"] == "band changed"
    assert band.loc["occupied", "pairs"] == 8


def test_report_uses_scaled_error_and_retains_absolute_values():
    data, checks = _records([1j, -1j, 2j, -2j], np.eye(6)[:, :4])
    diag = checks[0][1]
    diag["absolute_residuals"] = [5.e-4, 1.e-15, 1.e-12, 0.]
    diag["scaled_residuals"] = [1.e-15, 1.e-8, np.inf, np.nan]
    tab = mode_report(data, checks, J=1, polarization="linear")
    np.testing.assert_array_equal(tab.absolute_residual, diag["absolute_residuals"])
    np.testing.assert_array_equal(tab.scaled_residual, diag["scaled_residuals"])
    assert "residual" not in tab
    assert tab.unreliable.tolist() == [False, True, True, True]
    assert tab.oscillatory.tolist() == [True, False, False, False]
    del diag["scaled_residuals"]
    with pytest.raises(ValueError, match="scaled_residuals"):
        mode_report(data, checks, J=1, polarization="linear")


def test_complete_families_include_multiplicity_and_preserve_column_indices():
    z = .15 + .7j
    values = np.array([z, -z, z.conjugate(), -z.conjugate()] * 2 + [1j, -1j])
    previous = _table(values, [0]*10)
    current = _table(values[::-1] * (1+1e-6), [0]*10)
    assert previous.family_size.tolist() == [8]*8 + [2]*2
    assert previous.family_complete.all()
    np.testing.assert_array_equal(current.eigenvalue, values[::-1] * (1+1e-6))
    row = compare_mode_reports(previous, current, n_modes=3).iloc[0]
    assert row.pairs == row.previous == row.current == 8
    assert row.max_relative == pytest.approx(1e-6 / (1 + 1e-6))
    assert row.status == "within tolerance"
    assert compare_mode_reports(previous, current, n_modes=9).iloc[0].pairs == 10


def test_equal_magnitudes_do_not_merge_distinct_orbits_or_sectors():
    values = [1, -1, 1j, -1j, .6+.8j, -.6+.8j, .6-.8j, -.6-.8j, 1j, -1j]
    report = _table(values, [0]*8 + [1]*2)
    assert report.family_size.tolist() == [2]*4 + [4]*4 + [2]*2
    assert report.family.nunique() == 4
    flipped = _table(values[7::-1] + values[8:], [0]*8 + [1]*2)
    result = compare_mode_reports(report, flipped, n_modes=1).set_index("sector")
    assert result.loc["longitudinal", "pairs"] == 8
    assert (result.status == "within tolerance").all()


def test_rejected_missing_or_split_partners_cannot_certify_convergence():
    values = [1+1j, 1-1j, -1+1j, -1-1j]
    full = _table(values, [0]*4)
    for partial in (_table(values[:3], [0]*3), full.iloc[:3],
                    _table(values, [0]*4, [0, 0, 0, 2e-8])):
        for left in (full, partial):
            result = compare_mode_reports(left, partial, n_modes=2).iloc[0]
            assert result.status == "incomplete" and result.max_relative is None
    with pytest.raises(ValueError, match="selection"):
        compare_mode_reports(full, _table(values, [0]*4, oscillation_tol=1e-5))
    with pytest.raises(ValueError, match="selection"):
        compare_mode_reports(full, _table(values, [0]*4, family_rtol=1e-5))


@pytest.mark.parametrize("tol", [-1, True, .5, np.nan, np.inf])
def test_bad_family_tolerance(tol):
    with pytest.raises(ValueError, match="family_rtol"):
        _table([1j, -1j], [0, 0], family_rtol=tol)


@pytest.mark.parametrize("values", [[1j], [-.3], [1j, 1j, -1j]])
def test_missing_axis_partner_never_passes(values):
    report = _table(values, [0]*len(values))
    assert not report.family_complete.any()
    assert compare_mode_reports(report, report, n_modes=1).iloc[0].status == "incomplete"
