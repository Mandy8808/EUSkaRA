"""Small controlled angular-momentum study, using the existing soliton builder."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import euskara as eu

from notebooks.momentum_study import _momentum as base


def collision(root, output, *, n=64, length=48., dt=.0625, radial_interpolation="linear"):
    """Evolve two offset solitons, or reopen a matching completed run."""
    output = Path(output)
    path = output / f"L{length:g}_N{n}_dt{dt:g}"
    settings = dict(base.DEFAULTS, length=length, resolution=n, dt=dt,
                    duration=20., samples=40, separation=18., speed=.6,
                    radial_interpolation=radial_interpolation)
    model, digest = base.initial_model(root, settings, "collision")
    for item, y in zip(model["soliton"], (1.5, -1.5)):
        item["positions"][1] = y
    evo, _, _, plan = base.configurations(settings, path)
    if plan.dt != dt:
        raise ValueError("This comparison requires the exact requested time step")
    saving = eu.OutputConfig(
        address=str(path), format="hdf5", save_number=settings["samples"],
        rules=[eu.SaveRule("diagnostics", ["Numb_Part", "Pi", "Ji"], save_initial=True),
               eu.SaveRule("plane", ["rho"], ["xy"], save_initial=True)],
    )
    diag = eu.DiagnosticsConfig(Energ=False, Pi=True, Ji=True)
    spec = dict(settings=settings, offset_y=[1.5, -1.5], profile_sha256=digest,
                version=eu.__version__, dt=plan.dt, steps=plan.num_steps)
    marker = path / "angular_complete.json"
    if path.exists() and any(path.iterdir()):
        if not marker.is_file() or json.loads(marker.read_text()) != spec:
            raise FileExistsError(f"Different or incomplete run at {path}. Select a fresh output directory.")
    else:
        eu.evolve(model, field_components=1, evolution_config=evo,
                  diagnostics_config=diag, output_config=saving)
    j, p, mass = [eu.read_output(path, "save_energies_" + name)
                  for name in ("Ji", "Pi", "Numb_Part")]
    for data in (j, p, mass):
        np.testing.assert_allclose(data["time"], np.linspace(0, 20, 41), rtol=0, atol=1e-12)
    total = j["data"]["angular_momentum"]
    np.testing.assert_array_equal(j["data"]["spin"], np.zeros_like(total))
    np.testing.assert_array_equal(j["data"]["orbital_momentum"], total)
    n0 = mass["data"]["mass_total"][0]
    if not n0 > 0 or not np.isfinite(total).all() or total[0, 2] >= 0:
        raise ValueError("Invalid initial norm, sign or angular-momentum history")
    drift = np.linalg.norm(total-total[0], axis=1)/n0
    history = pd.DataFrame(dict(time=j["time"], Jz_over_N0=total[:, 2]/n0,
                                drift_over_N0=drift, norm=mass["data"]["mass_total"],
                                P_norm=np.linalg.norm(p["data"]["momentum"], axis=1)))
    summary = dict(length=length, resolution=n, dx=length/n, dt=plan.dt,
                   initial_Jz_over_N0=total[0, 2]/n0, max_drift_over_N0=drift.max(),
                   final_drift_over_N0=drift[-1])
    if not marker.exists():
        history.to_csv(path/"angular_history.csv", index=False)
        marker.write_text(json.dumps(spec, indent=2) + "\n")
    return path, history, summary


def sweep(root, output, *, radial_interpolation="linear"):
    """Vary one numerical parameter at a time around the 64³ reference."""
    cases = [(48, 48., .0625), (64, 48., .0625), (96, 48., .0625),
             (64, 48., .125), (64, 48., .03125), (80, 60., .0625)]
    rows = []
    for n, length, dt in cases:
        _, _, row = collision(root, output, n=n, length=length, dt=dt, radial_interpolation=radial_interpolation)
        rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(Path(output)/"angular_comparison.csv", index=False)
    return result
