"""Shared I/O for the didactic notebooks; all evolution is done by EUSkaRA."""
from contextlib import redirect_stdout
from pathlib import Path
from uuid import uuid4

import numpy as np

import euskara as eu
from euskara.io import OutputConfig, SaveRule, estimate_resources, read_output


def radial_packet(profile, dr, position, velocity, phase=0.0, alpha=1.0):
    return dict(profiles=profile, dr=[dr], positions=[float(x) for x in position],
                velocities=[float(v) for v in velocity], phases=[phase], alphas=[alpha],
                betas=[0.0] * len(profile))


def gaussian_profile(sigma, amplitude=1e-3):
    """sigma is the standard deviation of the initial density in each axis."""
    dr = sigma / 1000
    radius = np.arange(0, 10*sigma + dr, dr)
    return amplitude * np.exp(-radius**2/(4*sigma**2)), dr


def simulate(output, label, model, *, length, resolution, duration, samples=48,
             central_mass=0.0, cutoff=12.0, components=1, step_factor=0.5):
    """Save real 3D densities, then read one volume at a time to measure moments.

    A fresh directory protects earlier runs. Full densities remain on disk for
    reanalysis; only moments and projected densities are kept in memory.
    """
    
    run = Path(output) / f"{label}-{uuid4().hex[:8]}"
    
    evolution = eu.EvolutionConfig(gridlength=length, resol=resolution,
                                   tmax=float(duration), cmass=float(central_mass), Plim=float(cutoff),
                                   Boverlap=False, step_factor=step_factor, num_threads=1)
    diagnostics = dict(Numb_Part=True, Energ=True, Pi=False, Ji=False, Frequency=False)
    saving = OutputConfig(address=str(run), format="hdf5", save_number=samples,
                          rules=[SaveRule("volume", ["rho"]), SaveRule("diagnostics", ["Numb_Part", "Energ"])])
    print(label, estimate_resources(evolution, saving, diagnostics, field_components=components))
    
    run.parent.mkdir(parents=True, exist_ok=True)
    with (run.parent / f"{run.name}.log").open("w") as log, redirect_stdout(log):
        eu.evolve(model, field_components=components, evolution_config=evolution,
                  output_config=saving, diagnostics_config=diagnostics)
    
    mass_output = read_output(run, "save_energies_Numb_Part")
    energy_output = read_output(run, "save_energies_Energ")
    times = mass_output["time"]
    centers, widths, edges, planes, masses = [], [], [], [], []
    for index in range(len(times)):
        frame = read_output(run, "volume_rho", samples=slice(index, index+1))
        np.testing.assert_allclose(frame["time"], times[index:index+1])
        density = frame["data"][0]
        assert density.shape == (resolution,)*3
        assert np.isfinite(density).all()
        
        axes = [frame["coordinates"][a] for a in "xyz"]
        total = density.sum()
        marginals = [density.sum(axis=tuple(j for j in range(3) if j != i)) for i in range(3)]
        center = np.array([np.sum(m*x)/total for m, x in zip(marginals, axes)])
        width = np.sqrt([np.sum(m*(x-c)**2)/total for m, x, c in zip(marginals, axes, center)])
        
        # Mass in the outer 10% on any face; unwrapped COM is invalid after wraparound.
        inner = np.ix_(*[np.abs(x) < 0.4*length for x in axes])
        edges.append(max(0.0, 1-density[inner].sum()/total))
        centers.append(center)
        widths.append(width)
        planes.append(density.sum(axis=2)*(length/resolution))
        masses.append(total*(length/resolution)**3)
    masses = np.asarray(masses)
    
    np.testing.assert_allclose(masses, mass_output["data"]["mass_total"], rtol=1e-10)
    np.testing.assert_allclose(masses, masses[0], rtol=1e-9)
    result = dict(run=run, t=times, center=np.array(centers), width=np.array(widths),
                  edge=np.array(edges), planes=np.array(planes), mass=masses,
                  energy=energy_output["data"]["energy"], axes=axes)
    print(f"{label}: {len(times)} snapshots; max edge mass {max(edges):.2e}; {run}")
    return result


def first_period(result, edge_limit=1e-3):
    """Measure a full turn of the density COM; never insert a predicted period."""
    xy = result["center"][:, :2]
    angle = np.unwrap(np.arctan2(xy[:, 1], xy[:, 0]))
    progress = angle-angle[0]
    hit = np.flatnonzero(progress >= 2*np.pi)
    if not len(hit):
        return np.nan
    i = hit[0]
    if i == 0 or np.max(result["edge"][:i+1]) > edge_limit:
        return np.nan
    return np.interp(2*np.pi, progress[i-1:i+1], result["t"][i-1:i+1])
