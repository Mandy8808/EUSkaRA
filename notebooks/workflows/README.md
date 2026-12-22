# Executable workflow notebooks

Install EUSkaRA with its notebook dependencies:

```bash
python -m pip install -e ".[notebooks]"
```

Open a notebook using that environment and run every cell:

1. [Background profile](background_profile.ipynb): short radial integration,
   observables, saving and plotting. This is an initial-value demonstration,
   not a converged bound-state profile.
2. [Gaussian simulation](gaussian_simulation.ipynb): simulation, physical times,
   named HDF5 diagnostics, metadata and mass-conservation check.
3. [Generated-data visualization](visualize_generated_data.ipynb): generate
   NPZ density planes, read the last snapshot and save a plot.

4. [Selective output](selective_output.ipynb): save selected planes, lines, volumes and diagnostics.

5. [Absorbing boundaries](absorbing_boundaries.ipynb): optional profiles and schemes,
   saved mass balance and a free outgoing packet compared with its analytical solution.

6. [Reflection calibration](absorber_reflection_calibration.ipynb): width/strength/velocity
   sweeps, analytical free-wave reference, backscatter indicators and numerical refinements.
7. [Self-gravity calibration](absorber_self_gravity_calibration.ipynb): a scalar soliton,
   core observables, absorption sweeps and undamped/larger-box/timestep controls.
   This example requires the trusted radial profile shipped via Git LFS.

8. [Postprocessing](postprocessing.ipynb) measures core mass and probe spectra
   on a short run. It checks the Nyquist endpoint and recovers a known growth rate and a scaled multifrequency
   template in separate controlled checks. Fetch `profiles/three_frequencies_012.npz`
   and `profiles/multifrequency_N43p5_fraction0p6.npz` with Git LFS.

9. [Remnant characterization](remnant_characterization.ipynb) checks the particle
   budget and time windows on a small evolution. A controlled example
   inspired by Fig. 6 recovers an equilibrium with interchanged channels
   and a common potential shift. It refines the excited fraction between
   grid samples and compares two radial bin widths. All reference solutions
   are generated locally.

10. [Core and halo stability checks](core_stability.ipynb) evolves a perturbed
    ground state, compares four fixed apertures against Cartesian sums and
    tests the relaxation estimator on 288 controlled signals. It needs no
    external files.

11. [Planes and profiles](01_video_planes_and_profiles.ipynb) compares an
    unadorned density slice with the optional real-component arrows.
12. [Volume rendering](02_video_volume_3d.ipynb) displays a scalar run as a
    rotating volume and a synchronized slice.
13. [Camera transition](03_video_cinematic_transition.ipynb) zooms from a plane
    to a volume and compares frozen and evolving orbits. All three video
    workflows preview frames without FFmpeg. Set `EXPORT = True` for a file.

Each notebook runs independently and writes under `runs/workflows/<notebook>/` at the repository root by default.
Set `EUSKARA_EXAMPLE_OUTPUT` to choose another output directory. The examples
need no checked-in simulation output. The self-gravity calibration uses
`profiles/profiles_const_lam_0_n_0_1.npz` as initial data. Research notebooks remain in the other
example directories.

Three additional notebooks are prepared for manual execution in `ciencia`:

14. [Convergence study](absorber_convergence_study.ipynb): perturbed soliton,
   timestep/grid refinements and longer observation windows; preview resources first.
15. [Warning analysis](absorber_warning_analysis.ipynb): configurable advisory
   thresholds applied to existing calibration and convergence CSVs; no simulations.

16. [3D incidence](absorber_incidence_3d.ipynb): normalized face, edge, corner and
    oblique directions; analytical free-field/current reference, inward-flux
    indicators, both profiles and optional larger-box/grid/timestep checks.

These studies remain manual. The saved-experiment review below records the
user-executed results and plot-only refreshes. The runner skips notebooks marked
`euskara.execution="manual"` unless `--include-manual` is explicitly supplied.
That option can launch the full convergence study; it is not a cheap smoke check.

Run all thirteen automated examples from the repository root.

```bash
python scripts/run_notebook_smoke.py --output-dir notebook-results
```

The runner sets `EUSKARA_SMOKE_TEST=1`, executes all cells in fresh kernels,
and isolates each output directory. Only numerical sizes change in smoke mode.
Omit `--output-dir` to discard generated files after verification. The runner
uses the current Python interpreter and does not install a global Jupyter kernel.

## Reading and displaying results

Each notebook explains the experiment and the meaning of its plots. Figures
are displayed inline and exported to PNG. Plot-only cells can be rerun from
existing data without repeating evolution. An existing nonempty run directory
remains protected from overwrite. See the [review of the saved experiments](../../docs/reports/absorption-workflow-review.md)
for the observed convergence, interior damping and completed initial 3D run. See the [3D report](../../docs/reports/absorber-3d-report.md) for results, simulation recommendations and English/Spanish PDFs.
The next analysis work is outlined in the [analysis roadmap](../analysis/README.md).
