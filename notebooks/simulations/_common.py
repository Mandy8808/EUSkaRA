"""Small I/O and plotting helpers; physical models remain in the notebooks."""

import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from euskara import massVal
from euskara.backgrounds import load_profile
from euskara.io import available_outputs, read_output, read_run_parameters


def campaign_output(root, experiment, case, *, nodes=None, variant=None):
    """Build the template destination and the labels saved with this run."""
    campaign = dict(experiment=experiment, case=case, nodes=nodes, variant=variant)
    directory = Path(root) / experiment / case
    if variant is not None:
        directory = directory / variant
    return directory, campaign


def find_j0_mode(profile_path, spectral_root):
    """Match the most recent validated J=0 mode to the exact input profile."""
    digest = hashlib.sha256(Path(profile_path).read_bytes()).hexdigest()
    for path in sorted(Path(spectral_root).glob("*/summary.json"), reverse=True):
        info = json.loads(path.read_text())
        if (info.get("profile_sha256") == digest and info.get("passed_checks") is True
                and info.get("J") == 0 and (path.parent/"growing_mode_J0.npz").is_file()):
            return path.parent
    raise FileNotFoundError(
        "Run the J=0 spectral notebook for this profile first. No matching verified mode found."
    )


def prepare_field(path, reference, index, dr, cutoff):
    """Load one scalar radial table with the density normalization of the simulation."""
    profile = load_profile(path, index=index, trusted=(path == reference))
    if len(profile.betas) != 1:
        raise ValueError('Select a single-field profile')
    mass = massVal(profile.r, np.abs(profile.profiles[0])**2, gamma=0,
                   fac=4*np.pi, kind='quadratic', fill_value='extrapolate')
    return profile.sample(dr, cutoff)[0], profile.betas[0], mass, profile.coupling


def load_reference(path, *, trusted=False):
    """Open numeric profiles by default and opt in only for verified legacy objects."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing reference profile: {path}. Fetch it with Git LFS or generate "
            "a compatible profile with notebooks/backgrounds; no substitute is selected."
        )
    with path.open("rb") as source:
        if source.read(43).startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError(f"{path} is a Git LFS pointer; fetch its content first")
    # Historical reference archives contain Python objects. Use trusted files only.
    result = np.load(path, allow_pickle=trusted is True)
    if isinstance(result, np.lib.npyio.NpzFile):
        with result:
            return {name: result[name] for name in result.files}
    return result


def load_diagnostics(address, *, trusted=False):
    """Read small diagnostic streams, each with its own saved physical times."""
    address = Path(address)
    parameters = read_run_parameters(address)
    if not parameters:
        raise FileNotFoundError(f"No run metadata in {address}; select a completed run")
    available = available_outputs(address)
    result = dict(address=address, parameters=parameters, available=available)
    for name in ("Numb_Part", "Energ", "Pi", "Frequency"):
        stream = f"save_energies_{name}"
        if stream not in available:
            continue
        saved = read_output(address, stream, trusted=trusted)
        if not len(saved["snapshot_index"]):
            continue
        times = np.asarray(saved["time"])
        if len(times) != len(saved["snapshot_index"]) or not np.isfinite(times).all():
            raise ValueError(f"Missing or invalid physical times in {stream}")
        if np.any(np.diff(times) <= 0):
            raise ValueError(f"Non-increasing physical times in {stream}")
        for values in saved["data"].values():
            if not np.isfinite(values).all():
                raise ValueError(f"Nonfinite diagnostic values in {stream}")
        result[name] = saved
    ledger = address / "absorption_history.csv"
    if parameters.get("absorber_enabled", False) and ledger.exists():
        history = pd.read_csv(ledger)
        required = history[["time", "mass_absorbed_total"]].to_numpy()
        if not np.isfinite(required).all() or np.any(np.diff(history.time) <= 0):
            raise ValueError("Invalid absorption ledger")
        result["absorption"] = history
    return result


def plot_diagnostics(analysis):
    """Plot arbitrary component counts and guard near-zero energy normalization."""
    figure, axes = plt.subplots(2, 2, figsize=(11, 7))
    mass_axis, balance_axis, energy_axis, momentum_axis = axes.flat
    if "Numb_Part" in analysis:
        saved = analysis["Numb_Part"]
        times = saved["time"]
        total = np.asarray(saved["data"]["mass_total"])
        components = np.asarray(saved["data"]["mass_components"])
        mass_axis.plot(times, total, label="Total")
        for component in range(components.shape[1]):
            mass_axis.plot(
                times, components[:, component], label=f"Component {component}"
            )
        mass_axis.legend()
        absorbed = analysis.get("absorption")
        enabled = analysis["parameters"].get("absorber_enabled", False)
        if enabled and absorbed is None:
            balance_axis.text(
                0.05,
                0.5,
                "Absorption ledger unavailable",
                transform=balance_axis.transAxes,
            )
        else:
            accounted = total.copy()
            if absorbed is not None:
                if (
                    absorbed.time.iloc[0] > times[0]
                    or absorbed.time.iloc[-1] < times[-1] - 1e-9
                ):
                    raise ValueError(
                        "Absorption ledger does not cover diagnostic times"
                    )
                accounted += np.interp(
                    times, absorbed.time, absorbed.mass_absorbed_total
                )
            residual = accounted - total[0]
            if total[0] != 0:
                residual = residual / abs(total[0])
            balance_axis.plot(times, residual)
            balance_axis.set_ylabel(
                "Accounted mass change / |M(0)|"
                if total[0] != 0
                else "Accounted mass change"
            )
    else:
        mass_axis.text(
            0.05, 0.5, "Mass diagnostics not saved", transform=mass_axis.transAxes
        )
    mass_axis.set_ylabel("Mass")
    if "Energ" in analysis:
        saved = analysis["Energ"]
        values = np.asarray(saved["data"]["energy"])
        delta = values - values[0]
        scale = max(float(np.max(abs(values))), np.finfo(float).tiny)
        if abs(values[0]) > 1e-12 * scale:
            energy_axis.plot(saved["time"], abs(delta) / abs(values[0]))
            energy_axis.set_ylabel("|E(t)-E(0)| / |E(0)|")
        else:
            energy_axis.plot(saved["time"], delta)
            energy_axis.set_ylabel("E(t)-E(0): initial energy near zero")
    else:
        energy_axis.text(
            0.05, 0.5, "Energy diagnostics not saved", transform=energy_axis.transAxes
        )
    if "Pi" in analysis:
        saved = analysis["Pi"]
        values = np.asarray(saved["data"]["momentum"])
        for component, name in enumerate("xyz"):
            momentum_axis.plot(
                saved["time"], values[:, component] - values[0, component], label=name
            )
        momentum_axis.legend()
        momentum_axis.set_ylabel("P(t)-P(0)")
    else:
        momentum_axis.text(
            0.05,
            0.5,
            "Momentum diagnostics not saved",
            transform=momentum_axis.transAxes,
        )
    if analysis["parameters"].get("absorber_enabled", False):
        figure.suptitle("Absorbing run: energy/momentum changes include removal")
    for axis in axes.flat:
        axis.set_xlabel("Saved physical time")
    figure.tight_layout()
    plt.show()
    return figure


def plot_final_density(address):
    """Read only the last xy density plane, without loading full field histories."""
    if "plane_xy_rho" not in available_outputs(address):
        print("No xy density plane was saved")
        return None
    saved = read_output(address, "plane_xy_rho", last=1)
    if not len(saved["snapshot_index"]):
        print("The xy density stream is empty")
        return None
    x, y = (saved["coordinates"][a] for a in "xy")
    figure, axis = plt.subplots(figsize=(6, 5))
    artist = axis.pcolormesh(x, y, saved["data"][0].T, shading="auto")
    axis.set(
        xlabel="x",
        ylabel="y",
        aspect="equal",
        title=f"Density at t={saved['time'][0]:g}",
    )
    figure.colorbar(artist, ax=axis, label="Density")
    figure.tight_layout()
    plt.show()
    return figure
