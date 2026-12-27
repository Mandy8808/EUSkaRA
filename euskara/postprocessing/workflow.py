"""Orchestration and optional report files for saved evolutions."""
import csv
from pathlib import Path

import numpy as np

from ..io import available_outputs, read_grid, read_run_parameters
from ..observables.radial import temporal_average
from .core import core_history
from .frequencies import probe_spectra, signal_spectrum
from .potential import _mean_potential
from .profiles import radial_profiles
from .remnants import _models, identify_remnant
from .stability import stability_report


def _edges(run, center):
    grid = read_grid(run)
    axes = [grid[a] for a in "xyz"]
    dx = max((a[-1]-a[0])/(len(a)-1) for a in axes)
    if isinstance(center, str):
        limit = min(a[-1]-a[0] for a in axes)/4
    else:
        limit = min(min(c-a[0], a[-1]-c) for c, a in zip(center, axes))
    # Do not lose the last full shell to roundoff on decimal grid spacings.
    n = int(np.floor(limit/dx+1e-12))
    edges = np.arange(n+1)*dx
    if n > 0 and np.isclose(edges[-1], limit, rtol=1e-12, atol=0):
        edges[-1] = limit
    return edges


def _spectra(run, streams, p, trusted, notes):
    t = p["time"]
    if "save_energies_Frequency" in streams:
        try:
            f = probe_spectra(run, t_start=t[0], t_end=t[-1], trusted=trusted)
            if np.allclose(f["time"][[0, -1]], t[[0, -1]], rtol=1e-10, atol=1e-12):
                return dict(**f, source="Frequency")
            notes.append("Frequency does not span the same endpoints as the volumes.")
        except ValueError as exc:
            notes.append(f"Frequency unavailable. {exc}")
    if "field_probes" in p:
        rows = []
        for y in p["field_probes"].T:
            if not np.any(y):
                rows.append(None)
                continue
            try:
                rows.append(dict(phase=signal_spectrum(t, y, complex_phase=True),
                                 density=signal_spectrum(t, abs(y)**2)))
            except ValueError as exc:
                notes.append(f"Field probes unavailable. {exc}")
                return None
        return dict(time=t, components=rows, source="volume_psi",
                    coordinates=p["probe_coordinates"])
    notes.append("No signed field spectra available in this reduction.")
    return None


def _energy_rows(comparison):
    for row in comparison:
        measured = row["measured_frequencies"]
        if measured is None:
            continue
        indices = row["component_indices"]
        if indices is not None:
            pairs = enumerate(indices)
        elif len(row["energies"]) == 1:
            pairs = ((0, i) for i in range(len(measured)))
        else:
            continue
        for model, channel in pairs:
            if channel < 0 or channel >= len(measured) or not np.isfinite(measured[channel]):
                continue
            shifted = row["shifted_energies"]
            energy = None if shifted is None else shifted[model]
            error = None if energy is None else measured[channel]-energy
            relative = None if energy is None or energy == 0 else abs(error/energy)
            yield (row["name"], model, channel, measured[channel], energy, error, relative)


def _component_rows(comparison):
    for row in comparison:
        for j, nodes in enumerate(row["nodes"]):
            indices, errors = row["component_indices"], row["component_errors"]
            channel = None if indices is None or indices[j] < 0 else indices[j]
            error = None if errors is None or not np.isfinite(errors[j]) else errors[j]
            values = [None if row[key] is None else row[key][j] for key in (
                "central_amplitudes", "central_derivatives", "particle_numbers",
                "component_fractions", "equilibrium_energies", "shifted_energies")]
            yield (row["name"], j, nodes, *values, channel, error)


def _export(result, directory):
    from ..visualization.postprocessing import plot_remnant
    from matplotlib import pyplot as plt
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    tables = {}
    p = result["profiles"]
    tables["profiles"] = (["shell_midpoint", "mean_cell_radius", "mean_density", "density_std"],
                          zip(p["radius"], temporal_average(p["shell_radius"], p["time"]),
                              p["mean_density"], p["density_std"]))
    summary = dict(start=p["time"][0], end=p["time"][-1], outer_radius=p["edges"][-1],
                   core_method=result["core_method"], field_representation=result["field_representation"],
                   notes=" ".join(result["notes"]))
    tables["summary"] = (["quantity", "value"], summary.items())
    if result["equilibrium"] is not None:
        eq = result["equilibrium"]
        summary.update(configuration=eq["configuration"], polarization=eq["polarization"],
                       tolerance=eq["tolerance"], density_winner=eq["name"],
                       identification=eq["identification"], **eq["polarization_metrics"])
        summary.update({key+"_check": value for key, value in eq["checks"].items()})
        search = eq["fraction_search"]
        if search is not None:
            summary.update(multifrequency_trial_fraction=search["fraction"],
                           fraction_tol=search["fraction_tol"], at_boundary=search["at_boundary"])
            keys = ["fraction", "scale", "density_error", "coarse"]
            tables["fraction_scan"] = (keys, ([r[k] for k in keys] for r in search["trials"]))
        columns = ["name", "scale", "density_error", "component_error", "agreement_radius",
                   "radius_censored", "potential_offset", "potential_truncated", "identification"]
        tables["ranking"] = (columns, ([r[k] for k in columns] for r in result["comparison"]))
        tables["equilibrium"] = (
            ["candidate", "component", "nodes", "central_amplitude", "central_derivative",
             "particle_number", "fraction", "energy", "shifted_energy", "saved_channel",
             "component_relative_l2"], _component_rows(result["comparison"]))
        errors = list(_energy_rows(result["comparison"]))
        if errors:
            tables["energy_comparison"] = (
                ["candidate", "model_component", "saved_channel", "measured_omega",
                 "shifted_energy", "frequency_error", "relative_frequency_error"], errors)
    f = result["frequencies"]
    if f is not None:
        tables["frequencies"] = (
            ["channel", "source", "peak_omega", "phase_omega", "phase_residual", "bin_width", "nyquist"],
            ([j, f["source"], *[None if r is None else r["phase"][k] for k in (
                "peak_omega", "phase_omega", "phase_residual", "bin_width", "nyquist")]]
             for j, r in enumerate(f["components"])))
    core = result["core"]
    if core is not None:
        summary.update(core_radius=core["core_radius"], radius_censored=core["radius_censored"])
        series = {key: value for key, value in core.items()
                  if key not in ("radius", "edges", "mean_density", "density_std")
                  and np.ndim(value) == 1}
        series["core_radius"] = np.full_like(core["time"], core["core_radius"])
        series["delta_core"] = result["stability"]["delta_core"]
        for key in ("core_position", "core_component_mass", "core_component_fraction",
                    "halo_component_mass", "halo_component_fraction"):
            if key in core:
                series.update({f"{key}_{i}": y for i, y in enumerate(core[key].T)})
        tables["history"] = (list(series), zip(*series.values()))
        rows = []
        labels = []
        for window in result["stability"]["windows"]:
            for key, item in window["statistics"].items():
                channels = enumerate(item) if isinstance(item, list) else [(None, item)]
                for channel, metrics in channels:
                    if metrics is not None:
                        rows.append([*window["interval"], key, channel, *metrics.values()])
                        labels = list(metrics)
        if rows:
            tables["stability"] = (["start", "end", "quantity", "component", *labels], rows)
    files = [path/(name+".csv") for name in tables] + [path/"remnant.png"]
    for file in files:
        if file.exists():
            raise FileExistsError(f"Choose a fresh output directory to preserve {file}")
    for file, (header, data) in zip(files, tables.values()):
        with file.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(data)
    fig = plot_remnant(result)
    try:
        fig.savefig(files[-1], dpi=160)
    finally:
        plt.close(fig)
    return files


def characterize_remnant(run, edges=None, *, t_start=None, t_end=None, center=(0., 0., 0.),
                          components=True, stride=1, core_method="profile_fit", core_radius=None,
                          mass_fraction=.5, windows=None, candidates=None, r_max=None,
                          tolerance=.1, scale_bounds=None, use_potential=True, trusted=False,
                          output_dir=None, refine_fractions=None, fraction_tol=.001,
                          field_representation="auto"):
    """Combine measured profiles, core/halo histories, spectra and equilibrium tests.

    Supply edges for complete spheres or use one grid spacing per shell. The
    default moving-centre aperture is one quarter of the shortest grid span.
    Missing field and potential streams are reported in notes. With no resolved
    profile agreement, profile_fit returns no core, halo or stability report.
    Use a fixed aperture or a different core_method for an independent test.
    candidates=False skips fitting for geometry-only measurements. Optional
    output_dir writes new CSV tables and a figure without overwriting files.
    Pass an increasing grid in refine_fractions to optimize the multifrequency
    template among the default equilibria. The search uses the same radial
    reduction for all trials. fraction_tol sets its absolute numerical tolerance.
    With component data, auto reads the saved field representation or model.
    Specify 'scalar' or 'vector' for undeclared triplets. Only confirmed
    Cartesian vectors are tested for polarization.
    """
    if refine_fractions is not None and candidates is not None:
        raise ValueError("Choose either refine_fractions or explicit candidates")
    notes = []
    streams = available_outputs(run)
    if components and "volume_psi" not in streams:
        components = False
        notes.append("No volume_psi. Only total density profiles are available.")
    if edges is None:
        edges = _edges(run, center)
    p = radial_profiles(run, edges, center=center, components=components, stride=stride,
                        t_start=t_start, t_end=t_end, field_representation=field_representation)
    representation = p.get("field_representation")
    if representation == "unknown":
        notes.append("Undeclared triplet. Polarization skipped. Set field_representation "
                     "to 'scalar' or 'vector' if the rotation law is known.")
    if len(p["time"]) < 2:
        raise ValueError("A remnant history needs at least two saved volumes")
    f = _spectra(run, streams, p, trusted, notes)
    eq = None
    if candidates is not False:
        settings = read_run_parameters(run)
        coupling = settings.get("lambda_value", settings.get("lambda", 0.))
        if settings.get("cmass", 0.) or (coupling and candidates is None):
            notes.append("Default equilibria require zero central mass and self-interaction.")
        elif np.isfinite(p["mean_density"]).sum() < 3 or not np.any(p["mean_density"][1:] > 0):
            notes.append("Insufficient populated shells or nonzero density for an equilibrium fit.")
        else:
            models = None if candidates is None else _models(candidates)
            if models is not None and any(model.coupling != coupling for model in models.values()) and (
                    "lambda_value" in settings or "lambda" in settings):
                raise ValueError("Equilibrium coupling differs from the saved simulation")
            potential = None
            if use_potential and "volume_phi" in streams:
                potential = _mean_potential(run, p["time"], p["centers"])
            if potential is None:
                notes.append("No common potential average. Energies remain unshifted.")
            eq = identify_remnant(p, candidates=models, frequencies=f, mean_potential=potential,
                                   r_max=r_max, scale_bounds=scale_bounds, tolerance=tolerance,
                                   refine_fractions=refine_fractions, fraction_tol=fraction_tol)
            if eq["fraction_search"] is not None and eq["fraction_search"]["at_boundary"]:
                notes.append("Best multifrequency trial is at a search boundary. Check a wider range.")
            if potential is not None and eq["potential_offset"] is None:
                notes.append("Best model lacks a usable potential on the common grid.")
            if eq["potential_truncated"]:
                notes.append("Potential comparison is limited by the equilibrium support.")
            if eq["checks"]["components"] == "partial":
                for j, channel in enumerate(eq["component_indices"]):
                    if channel < 0:
                        continue
                    error = eq["component_errors"][j]
                    if not np.isfinite(error):
                        notes.append(f"Channel {channel} has no resolved component norm.")
                    elif error > tolerance:
                        notes.append(f"Channel {channel} has relative profile error {error:.2%}, "
                                     f"above the tolerance of {tolerance:.2%}.")
            if eq["checks"]["frequencies"] == "partial":
                notes.append("Check missing or overlapping carriers and the common potential coverage.")
            notes.extend(eq["conflicts"])
            if not eq["density_compatible"]:
                notes.append("The best density fit did not pass the full compatibility test.")
    core = halo = stability = None
    if core_method == "profile_fit" and (eq is None or eq["agreement_radius"] is None):
        notes.append("No resolved agreement radius. Select a geometric core method.")
    else:
        core = core_history(p, method=core_method, core_radius=core_radius,
                            mass_fraction=mass_fraction, equilibrium=eq)
        if core["radius_censored"]:
            notes.append("Agreement reaches the last tested shell. The radius is a lower bound.")
        halo = {k: v for k, v in core.items() if k.startswith(("halo_", "exterior_"))
                or k in ("time", "core_radius", "boundary_mass_fraction", "box_mass")}
        halo["outer_radius"] = float(p["edges"][-1])
        stability = stability_report(core, windows)
    result = dict(profiles=p, field_representation=representation, core=core, halo=halo, stability=stability,
                  frequencies=f, equilibrium=eq, comparison=[] if eq is None else eq["ranking"],
                  notes=notes, core_method=core_method)
    if output_dir is not None:
        result["files"] = _export(result, output_dir)
    return result
