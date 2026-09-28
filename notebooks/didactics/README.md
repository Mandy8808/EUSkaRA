# Physics experiments with Euskera

These three notebooks evolve 3D fields with `euskera.evolve`, read the generated
snapshots with `euskera.io.read_output`, and compare **measured** quantities with
physical predictions. Run each notebook's cells in order.

1. [Kepler's laws](kepler_orbits.ipynb): a self-gravitating soliton in the fixed
   central potential `-M/r`. Change distance, velocity and central mass; compare
   circular, elliptical and escape-reference trajectories, swept areas and
   periods measured from the density center of mass.
2. [Wave interference](wave_interference.ipynb): collide two coherent packets
   at different relative phases and compare with an actual two-component run.
   Check the evolved line densities against the weak-gravity free solution.
3. [Gaussian dispersion](gaussian_dispersion.ipynb): measure the width and drift
   of moving 3D packets, test the weak-gravity limit and compare with a denser
   self-gravitating packet.

The notebooks remain in English, as in the existing collection. Shared
[simulation and reading helpers](_simulation.py) contain no alternative evolution
solver. Kepler loads the trusted ground-state profile already shipped at
`profiles/profiles_const_lam_0_n_0_1.npz`; the other experiments construct their
initial radial Gaussians directly.

## Running and interpreting results

Install from the repository root with `python -m pip install -e ".[notebooks]"`.
Open inside this repository, or set `EUSKERA_PROJECT_ROOT`. Results are saved
under `runs/didactics/<notebook>/`, or `EUSKERA_EXAMPLE_OUTPUT`, in fresh folders
on every run. Logs and full density snapshots are retained for inspection.
Re-running cells creates more output; delete unneeded runs yourself.

Kepler runs seven 3D simulations by default (roughly 1 GiB of saved densities),
so allow several minutes or longer depending on the FFT backend and computer.
Interference and dispersion are shorter. Resource estimates are printed before
each run; the package's 2 GiB per-run output limit remains active. Optional
convergence runs cost additional time and disk space.

The gravitational solver is periodic, while the reference Kepler/free-packet
solutions assume unbounded space. Inspect boundary mass, density size, spatial
resolution and energy error. The Kepler classification is a **point-particle
prediction**; the simulated extended star can deform or disrupt. Only the central
potential's strength is varied: the package does not expose arbitrary external
potential shapes here. Missing or contaminated full turns are reported as
unavailable periods, not silently filled with theory.

For fast execution checks of all didactic notebooks:

```bash
python scripts/run_notebook_smoke.py --collection didactics
```

Smoke mode reduces resolution and duration; it **does not validate Kepler's
laws**, escape, long-time dynamics or convergence. Normal runs perform the actual
comparisons, and precision claims require the convergence experiments described
in the notebooks.

See also [complete workflows](../workflows/README.md) and the
[notebook catalog](../README.md).
