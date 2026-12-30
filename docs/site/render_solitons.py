"""Render a continuous view of the central density of the six-soliton experiment."""

import argparse
import subprocess
from itertools import product
from pathlib import Path

import cv2
import h5py
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from euskara.visualization.videos.camera import _basis, _smooth
from euskara.visualization.videos.volume import _rays

resolution = 960
cv2.setNumThreads(1)
colors = LinearSegmentedColormap.from_list(
    "field",
    [
        (0, "#000416"),
        (0.20, "#082561"),
        (0.36, "#1458f5"),
        (0.5, "#342fd6"),
        (0.61, "#7620db"),
        (0.72, "#dd2f76"),
        (0.8, "#ff7530"),
        (0.885, "#ffe383"),
        (1, "#fffeeb"),
    ],
)(np.linspace(0, 1, 1024))[:, :3].copy()


def field(f, t):
    psi = f[f"volume_psi_{int(f['snapshot_index'][t])}"][0, 40:120, 40:120, 40:120]
    return np.square(np.abs(psi), dtype=np.float32)


def box(basis, scale):
    side = resolution
    edges = np.zeros((side, side, 3), np.uint8)

    def line(p, q, brightness, width=1):
        a, b = (
            ((np.stack((p, q)) @ basis[:2].T * [1, -1] * scale + 0.5) * side * 256)
            .round()
            .astype(int)
        )
        cv2.line(
            edges,
            a,
            b,
            tuple(brightness * v for v in (0.58, 0.76, 1.0)),
            width,
            cv2.LINE_AA,
            8,
        )

    for k in range(3):
        vec = np.eye(3)[k]
        a, b = np.eye(3)[[k - 2, k - 1]]
        origin = -np.sign(basis[2]) * 0.5
        for frac in np.arange(1, 8) / 8:
            p = origin + frac * vec * np.sign(basis[2, k])
            for d in (a, b):
                line(p, p + d * np.sign(basis[2]), 56 if k != 2 else 43)
    lattice = edges
    edges = np.zeros_like(lattice)
    for corner in product([-0.5, 0.5], repeat=3):
        for k in range(3):
            if corner[k] < 0:
                u = np.array(corner)
                v = u + np.eye(3)[k]
                w = basis[2] @ (v + u)
                line(u, v, 190 if w > 0 else 115)
                line(u, 0.967 * u + 0.033 * v, 245, 2)
                line(v, 0.967 * v + 0.033 * u, 245, 2)
    return lattice, edges


def render(rho, t):
    span = 32 - 9 * _smooth(t / 44)
    scale = 1 / 1.55
    basis = _basis(313 + 0.40 * t, 18 + 3 * np.sin(t * 0.082), "xy")
    # Fixed, logarithmic density transfer function throughout the movie.
    q = (np.log10(np.clip(rho, 1e-6, 0.5)) + 6) / 5.44
    rgb = _rays(
        q,
        np.full(3, -19.75),
        np.full(3, 0.5),
        np.zeros(3),
        basis,
        span,
        span / scale,
        resolution,
        colors,
        0.0,
        31.0,
        0.0,
        1.0,
    )
    rgb = np.ascontiguousarray(rgb[::-1])
    # Wide and narrow scattering kernels, computed on the radiance field.
    small = cv2.resize(rgb, (120, 120), interpolation=cv2.INTER_AREA)
    glow = (
        cv2.GaussianBlur(small, (0, 0), 2) * 0.38
        + cv2.GaussianBlur(small, (0, 0), 8) * 0.62
    )
    radiance = rgb * 1.14 + 0.61 * cv2.resize(
        glow, (resolution, resolution), interpolation=cv2.INTER_LINEAR
    )
    grid, edges = box(basis, scale)
    light = np.power(radiance, 0.86) * 255
    return np.minimum(
        light
        + edges * (1.0 - 0.85 * np.clip(rgb.max(axis=-1, keepdims=True) * 2, 0, 1))
        + grid * np.clip(1.0 - 8 * rgb.max(axis=-1, keepdims=True), 0.0, 1),
        255,
    ).astype("uint8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        type=Path,
        help="Periodic end_volume_psi.hdf5 from the six-soliton study",
    )
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).parent / "landing"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with h5py.File(args.source, "r") as f:
        if f["volume_psi_0"].shape != (1, 160, 160, 160) or not np.allclose(
            f["time"][:61], np.arange(61)
        ):
            raise ValueError(
                "Expected the 160^3 scalar run with one volume per time unit."
            )
        command = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{resolution}x{resolution}",
            "-r",
            "24",
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(args.output / "six-solitons.mp4"),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            a = field(f, 0)
            for i in range(60):
                b = field(f, i + 1)
                # Interpolate density before ray integration, never the complex phase.
                for j in range(6):
                    weight = j / 6
                    frame = render(a * (1 - weight) + b * weight, i + weight)
                    if i == 0 and j == 0:
                        if not cv2.imwrite(
                            str(args.output / "six-solitons.webp"),
                            frame[:, :, ::-1],
                            [cv2.IMWRITE_WEBP_QUALITY, 95],
                        ):
                            raise OSError("Unable to write the poster")
                    encoder.stdin.write(frame.tobytes())
                a = b
                if i % 10 == 9:
                    print(f"Rendered through t = {i + 1}", flush=True)
            encoder.stdin.write(render(a, 60).tobytes())
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)


if __name__ == "__main__":
    main()
