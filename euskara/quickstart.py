"""Run a small self-gravitating Gaussian and plot its central density line."""
import argparse
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure

from .evolution import EvolutionConfig, evolve
from .io import OutputConfig, SaveRule, read_output
from .observables import DiagnosticsConfig


def _run(directory):
    model = {"gaussian_function": [{
        "positions_gaussiana": [0., 0., 0.],
        "amplitude": 1., "sigma": [1., 1., 1.],
    }]}
    evolution = EvolutionConfig(resol=25, gridlength=12., tmax=0.5, step_factor=0.4, num_threads=1)
    output = OutputConfig(address=str(directory), save_number=16, rules=[
        SaveRule("line", ["rho"], ["x"]),
        SaveRule("volume", ["rho"]),
        SaveRule("diagnostics", ["Numb_Part", "Energ", "Pi", "Frequency"]),
    ])
    evolve(model, evolution_config=evolution, output_config=output,
           diagnostics_config=DiagnosticsConfig(Pi=True, Frequency=True))

    line = read_output(directory, "line_x_rho")
    x = line["coordinates"]["x"]
    rho = line["data"]
    np.testing.assert_allclose(rho[0], np.exp(-x**2), rtol=1e-10, atol=1e-14)
    mass = read_output(directory, "save_energies_Numb_Part")["data"]["mass_total"]
    drift = np.max(np.abs(mass / mass[0] - 1))
    if not np.isfinite(rho).all() or not drift < 1e-10:
        raise RuntimeError(f"Invalid density or excessive relative norm drift ({drift})")

    fig = Figure(figsize=(6, 3.6), layout="constrained")
    ax = fig.subplots()
    for i, style in ((0, "--"), (-1, "-")):
        ax.plot(x, rho[i], style, label=f"t = {line['time'][i]:g}")
    ax.set(xlabel="x", ylabel="Density on the central x line", ylim=(0, None))
    ax.legend()
    target = directory / "density.png"
    fig.savefig(target, dpi=150)
    print(f"N(0) = {mass[0]:.10g}, maximum relative norm drift = {drift:.3g}")
    print(f"Saved {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New simulation output directory")
    _run(parser.parse_args().directory)
