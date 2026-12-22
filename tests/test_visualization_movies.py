"""Physics, output selection and rendering checks for Visualization."""
import shutil

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.quiver import Quiver
import numpy as np
import pytest

from euskara import Final, Last, OutputConfig, SaveRule, Visualization
from euskara.io.selected_output import OutputSchedule


def _run(path, fmt="npz", *, components=1, variable="rho", volume=True, final=False):
    rules = [SaveRule("plane", [variable], ["xy", "xz", "yz"])]
    if volume:
        rules.append(SaveRule("volume", [variable], selection=Final() if final else Last(3)))
    schedule = OutputSchedule(OutputConfig(address=str(path), format=fmt, save_number=4,
                                           rules=rules), 1., {})
    grid = np.arange(6.) - 2.5
    x, y, z = np.meshgrid(grid, grid, grid, indexing="ij")
    schedule.prepare([grid]*3)
    for i, t in enumerate([0., .1, .2, .5, 1.]):
        psi = np.stack([(k + 1) * (20 + x + 2*y + 3*z) * np.exp(.5j*i)
                        for k in range(components)])
        rho = np.sum(abs(psi)**2, axis=0)
        schedule.save(schedule.outputs_at(i, t), i, t, rho, psi, None, {})
    schedule.close()
    return Visualization(path)


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_sparse_frozen_transition_from_real_plane_and_one_density_volume(tmp_path, fmt):
    view = _run(tmp_path, fmt, final=True)
    movie = view.movie("transition", fps=4, height=180, transition_seconds=1, orbit_seconds=1)
    assert movie.cut == 4
    np.testing.assert_allclose(movie.time[:5], [0., .1, .2, .5, 1.])
    np.testing.assert_allclose(movie.time[4:], 1.)
    first = movie.preview(0).axes[0]
    assert not first.collections
    np.testing.assert_allclose(first.images[0].get_array(),
                               movie.preview(movie.cut).axes[0].images[0].get_array())
    scene = movie.preview(-1)
    scene.canvas.draw()
    assert scene.canvas.get_width_height() == (320, 180)
    pixels = scene.axes[0].images[0].get_array()
    assert pixels.shape[2] == 3 and np.isfinite(pixels).all() and pixels.max() > .1
    assert len(scene.axes[0].lines) == 12
    with pytest.raises(ValueError, match="multiple volumes"):
        view.movie("transition", freeze=False)
    with pytest.raises(ValueError, match="common saved"):
        view.movie("transition", samples=slice(0, 3))


def test_evolving_transition_and_split_use_the_volume_clock(tmp_path):
    view = _run(tmp_path)
    movie = view.movie("transition", freeze=False, fps=4, transition_seconds=1, orbit_seconds=1)
    assert movie.cut == 2
    np.testing.assert_allclose(movie.time[2:], np.linspace(.2, 1., 9))
    fig = movie.preview(5)
    assert fig.axes[0].images[0].get_array().ndim == 3
    split = view.movie("split", height=180, plane="yz", center="com")
    np.testing.assert_allclose(split.time, [.2, .5, 1.])
    first, volume, bar = split.preview().axes
    assert (first.get_xlabel(), first.get_ylabel()) == ("y", "z")
    assert len(volume.lines) == 12


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_scalar_and_vector_polarization_are_opt_in(tmp_path, fmt):
    view = _run(tmp_path/"scalar", fmt, variable="psi")
    movie = view.movie("profiles", frames_per_sample=2)
    assert len(movie) == 9
    np.testing.assert_allclose(movie.time[::2], [0., .1, .2, .5, 1.])
    fig = movie.preview(1)
    assert not fig.axes[0].collections
    base = movie.preview(0).axes[0].images[0].get_array()
    np.testing.assert_allclose(fig.axes[0].images[0].get_array(), base)
    # Check that the real part was rotated by half the phase advance.
    np.testing.assert_allclose(fig.axes[3].lines[0].get_ydata(), np.sqrt(base[2])*np.cos(.25))
    with pytest.raises(ValueError, match="distinct valid"):
        view.movie(polarization=True)
    v = _run(tmp_path/"vector", fmt, components=3, variable="psi")
    assert not v.movie().preview().axes[0].collections
    for option in (True, (2, 0)):
        fig = v.movie("profiles", plane="xz", polarization=option).preview()
        arrows = next(a for a in fig.axes[0].collections if isinstance(a, Quiver))
        np.testing.assert_allclose(arrows.U, (1 if option is True else 3)/np.sqrt(14.))
        np.testing.assert_allclose(arrows.V, (3 if option is True else 1)/np.sqrt(14.))
    with pytest.raises(ValueError, match="angular frequency"):
        v.movie("profiles", omegas=[1.])


def test_legacy_viewer_no_longer_assumes_two_components(tmp_path):
    view = _run(tmp_path, variable="psi", volume=False)
    fig, ax = plt.subplots()
    try:
        viewer = Visualization(tmp_path, (fig, ax))
        html = viewer.video(None, "plane_xy_psi", None, save=False)
        assert "<script" in html.data
        assert viewer._frame_quiver is None
        assert ax.images[0].get_array().shape == (6, 6)
    finally:
        plt.close(fig)
    with pytest.raises(ValueError, match="volume_rho"):
        view.movie("volume")


def test_orientation_and_limits(tmp_path):
    view = _run(tmp_path, volume=False)
    movie = view.movie("plane", plane="yz", scale="linear", limits=(0., 1600.))
    u, v = np.meshgrid(np.arange(6.) - 2.5, np.arange(6.) - 2.5)
    np.testing.assert_allclose(movie.preview().axes[0].images[0].get_array(),
                               (20 - .5 + 2*u + 3*v)**2)
    for kwargs in ({"fps": 0}, {"samples": slice(None, None, -1)}, {"height": 101},
                   {"limits": (0., 10.)}, {"samples": slice(10, None)}, {"span": 7.}):
        with pytest.raises(ValueError):
            view.movie(**kwargs)


def test_frame_time_consistency_and_plane_only_errors(tmp_path):
    view = _run(tmp_path)
    with pytest.raises(ValueError, match="matching volume"):
        # A reduced volume calendar must end at the selected last plane.
        filename = tmp_path/"end_volume_rho.npz"
        with np.load(filename) as data:
            fields = dict(data)
        fields["time"] = fields["time"][:-1]
        fields["snapshot_index"] = fields["snapshot_index"][:-1]
        np.savez(filename, **fields)
        view.movie("transition")
    fields["time"] = fields["time"] + .01
    np.savez(filename, **fields)
    with pytest.raises(ValueError, match="inconsistent physical times"):
        view.movie("transition")


def test_export_html_and_optional_mp4(tmp_path, monkeypatch):
    movie = _run(tmp_path).movie(height=180, samples=slice(0, 2))
    dest = movie.save(tmp_path/"example.html")
    assert "<script" in dest.read_text()
    with pytest.raises(FileExistsError):
        movie.save(dest)
    if shutil.which("ffmpeg"):
        assert movie.save(tmp_path/"test.mp4").stat().st_size > 0
    monkeypatch.setitem(mpl.rcParams, "animation.ffmpeg_path", "absent-ffmpeg")
    with pytest.raises(RuntimeError, match="FFmpeg"):
        movie.save(tmp_path/"missing.mp4")
    assert not (tmp_path/"missing.mp4").exists()
