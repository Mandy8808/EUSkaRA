"""Replot verified legacy XY slices and X profiles for the bilingual gallery.

Run from the checkout with python -m docs.site.render_gallery. Sphinx only
copies the resulting files and never needs the archived arrays or FFmpeg.
"""

import argparse
import hashlib
import json
import subprocess
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LogNorm
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, LogFormatterMathtext, NullLocator

from euskara.io import available_outputs, read_grid
from euskara.visualization.videos.planes import _polarization
from euskara.visualization.videos.timeline import _Stream

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 1280, 720
LEFT, TOP, SIDE = 83, 106, 508
NIGHT, INK, ICE = "#060b1b", "#f0f3ff", "#81daff"
LEVELS = np.logspace(-6, 0, 7)


def verified_streams(run, vector):
    """Check all the actual inputs without loading any pickled objects."""
    names = ["plane_xy_rho", "line_x_rho"]
    if vector:
        names.append("plane_xy_psi")
    files = {"parameters.txt", "end_grid.npz", "end_save_plane_rho.npz", "end_save_line_rho.npz"}
    if vector:
        files.add("end_save_plane_psi.npz")
    hashes = {
        path: sha for sha, path in (
            row.split("  ", 1) for row in (ROOT / "runs/SHA256SUMS").read_text().splitlines()
        )
    }
    for name in sorted(files):
        path = run / name
        sha = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(block)
        if sha.hexdigest() != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError(f"Unverified historical input: {path}")
    grid = read_grid(run)
    meta = available_outputs(run)
    streams = [_Stream(run, name, meta[name], grid) for name in names]
    ref = streams[0]
    for stream in streams[1:]:
        if not np.array_equal(stream.ids, ref.ids) or not np.array_equal(stream.t, ref.t):
            raise ValueError(f"Unmatched calendars in {run.name}")
    if not np.allclose(np.diff(ref.t), 0.5):
        raise ValueError("This renderer expects the uniform historical sampling interval")
    return grid["x"], grid["y"], streams


def rectangle(x, y, w, h):
    return [x / WIDTH, 1 - (y + h) / HEIGHT, w / WIDTH, h / HEIGHT]


def layout(x, y, peak, end, vector, radius=None):
    """Draw static axes once. Each movie keeps one reference density throughout."""
    fig = Figure(figsize=(12.8, 7.2), dpi=100, facecolor=NIGHT)
    canvas = FigureCanvasAgg(fig)
    image = fig.add_axes(rectangle(LEFT, TOP, SIDE, SIDE), facecolor=NIGHT)
    bar = fig.add_axes(rectangle(615, TOP, 13, SIDE))
    profile = fig.add_axes(rectangle(805, TOP, 421, SIDE), facecolor="#0b1329")
    for ax in (image, profile, bar):
        ax.tick_params(colors="#bccce7", labelsize=12, length=4, pad=6)
        for spine in ax.spines.values():
            spine.set_color("#51607e")
    dx, dy = np.diff(x)[0], np.diff(y)[0]
    bounds = (x[0] - dx / 2, x[-1] + dx / 2, y[0] - dy / 2, y[-1] + dy / 2)
    window = (-radius, radius) if radius is not None else bounds[:2]
    image.set(xlim=window, ylim=window)
    profile.set(xlim=window, ylim=(1e-6, 1.25), yscale="log")
    for ax in (image, profile):
        ax.set_xlabel("x", fontsize=14, color=INK)
        ax.set_xticks(np.linspace(*window, 5))
    image.set_yticks(np.linspace(*window, 5))
    image.set_ylabel("y", fontsize=14, color=INK)
    profile.yaxis.set_major_locator(FixedLocator(LEVELS))
    profile.yaxis.set_major_formatter(LogFormatterMathtext())
    profile.yaxis.set_minor_locator(NullLocator())
    profile.grid(color="#283753", linewidth=.7)
    field = image.imshow(np.ones((len(y), len(x))), origin="lower", extent=bounds,
                         cmap="magma", norm=LogNorm(1e-6, 1, clip=True), interpolation="bilinear",
                         interpolation_stage="data", animated=True)
    legend = fig.colorbar(field, cax=bar, ticks=LEVELS)
    legend.ax.yaxis.set_minor_locator(NullLocator())
    legend.outline.set_edgecolor("#51607e")
    centre = len(y) // 2
    trace = image.axhline(y[centre], ls=(0, (5, 5)), lw=1.1, color=ICE, animated=True)
    line, = profile.plot(x, np.ones_like(x), lw=2.2, color=ICE, animated=True)
    label = {"fontsize": 16, "color": INK, "va": "center"}
    fig.text(.065, .928, r"$\rho(x,y)/\rho_{\max}$", **label)
    fig.text(.629, .928, rf"$\rho(x,y_*)/\rho_{{\max}}$   ·   $y_*={y[centre]:.4g}$", **label)
    fig.text(.065, .033, "EUSkaRA", color=INK, fontsize=15, family="serif", weight="bold")
    fig.text(.215, .033, rf"$\rho_{{\max}}={peak:.5g}$", fontsize=13, color="#bccce7")
    if vector:
        fig.text(.48, .033, r"$\mathrm{Re}(\psi_x,\psi_y)/\sqrt{\rho}$", color="#6cfde1", fontsize=13)
    time = fig.text(.957, .033, "", ha="right", fontsize=14, color=ICE, animated=True)
    canvas.draw()
    base = canvas.copy_from_bbox(fig.bbox)
    if vector:
        step = max(1, int(np.ceil((window[1] - window[0]) / dx / 35)))
        samples = np.s_[::step, ::step]
        initial = np.zeros((len(y[::step]), len(x[::step])))
        arrows = image.quiver(x[::step], y[::step], initial, initial, angles="xy", pivot="mid",
                              color="#6cfde1", scale=27, width=.004, minlength=0, animated=True)

    def draw(t, rho, cut, psi):
        if not np.array_equal(rho[:, centre], cut):
            raise ValueError(f"Archived X line does not agree with the plane at t={t}")
        canvas.restore_region(base)
        field.set_data(rho.T / peak)
        image.draw_artist(field)
        image.draw_artist(trace)
        if vector:
            density, u, v = _polarization(psi, (0, 1))
            if not np.allclose(density, rho, rtol=1e-10, atol=1e-13):
                raise ValueError(f"Complex field does not match stored density at t={t}")
            arrows.set_UVC(u[samples].T, v[samples].T)
            image.draw_artist(arrows)
        line.set_ydata(np.maximum(cut / peak, 1e-6))
        profile.draw_artist(line)
        time.set_text(f"t = {t:.1f}  /  {end:g}")
        fig.draw_artist(time)
        return canvas.buffer_rgba()

    return draw


def render(entry, output):
    key, run = entry["id"], ROOT / "runs" / entry["campaign"]
    vector = entry["render"]["arrows"]
    x, y, streams = verified_streams(run, vector)
    times = streams[0].t
    with streams[0].open() as read:
        peak = max(read(i).max() for i in range(len(times)))
    if not peak > 0:
        raise ValueError("The reference density must be positive")
    draw = layout(x, y, peak, times[-1], vector, entry["render"].get("radius"))
    fps = entry["render"]["fps"]
    print(key, len(times), "frames, peak", peak, flush=True)
    with TemporaryDirectory(dir=output) as temp, ExitStack() as stack:
        folder = Path(temp)
        movie = folder / (key + ".mp4")
        read = [stack.enter_context(s.open()) for s in streams]
        command = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgba",
                   "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(fps), "-i", "-",
                   "-an", "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "19",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for i, t in enumerate(times):
                encoder.stdin.write(draw(t, read[0](i), read[1](i), read[2](i) if vector else None))
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError(f"FFmpeg failed to encode {key}")
        for suffix, filters in [("", "null"), ("-card", f"crop={SIDE}:304:{LEFT}:{TOP + 102}:exact=1")]:
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(movie),
                            "-vf", f"select=eq(n\\,{entry['frame']}),{filters}", "-frames:v", "1",
                            "-quality", "93", str(folder / f"{key}{suffix}.webp")], check=True)
        for path in folder.iterdir():
            path.replace(output / path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="Only render these catalogue IDs")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "replots")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    data = json.loads((Path(__file__).parent / "gallery.json").read_text())
    films = {v["id"]: v for v in data["videos"] if v.get("render")}
    for key in args.ids or films:
        render(films[key], args.output)


if __name__ == "__main__":
    main()
