# EUSkaRA notebooks

Notebooks are organized by workflow stage and model. Start with the small
[workflows](workflows/README.md) for package usage or the
[didactic experiments](didactics/README.md) for physical concepts.

| Folder | Contents |
| --- | --- |
| [didactics](didactics/README.md) | Kepler motion, interference and Gaussian dispersion. |
| [workflows](workflows/README.md) | Short examples that generate and analyse their own data. |
| [backgrounds](backgrounds/) | Radial profiles, [ℓ-boson normalizations](backgrounds/06_ell_boson_backgrounds.ipynb) and [3D multiplet evolution](backgrounds/07_ell_boson_3d.ipynb). |
| [simulations/scalar](simulations/scalar/) | Gaussians, solitons, halos and combinations. |
| [simulations/vector](simulations/vector/) | Proca, multifrequency and vector-field collisions. |
| [simulations/multicomponent](simulations/multicomponent/) | ℓ-boson examples. |
| [angular_momentum_study](angular_momentum_study/README.md) | Orbital angular momentum, Proca spin, off-axis collision and numerical controls. |
| [momentum_study](momentum_study/README.md) | Production EUSkaRA momentum diagnostics, periodic conservative evolution, spatial/temporal convergence. |
| [gravity_boundary_study](gravity_boundary_study/README.md) | Periodic/isolated gravity with/without absorption, comparison and numerical validation. |
| [absorbing_boundary_study](absorbing_boundary_study/README.md) | Six-soliton periodic, tanh and polynomial absorber comparison. |
| [analysis](analysis/README.md) | Saved-data inspection, profiles, frequencies and visualization. |
| [spectral](spectral/) | Spectral stability of background profiles. |

See the [simulation migration guide](simulations/README.md) for the new typed
notebooks and their preserved legacy versions. Reduced-grid runs reached the final times of all ten templates. Production runs remain manual.

The tabulated studies use `radial_interpolation="linear"` and
`radial_extrapolation="error"`. To repeat an older study, set
`radial_interpolation="left"` in its settings and use the original radial
spacing. Choose a separate output directory for each method. The study
helpers sample the profile through the first node at or beyond the cutoff.

## Suggested starting sequence

1. Run [Gaussian simulation](workflows/gaussian_simulation.ipynb).
2. Read [background profile](workflows/background_profile.ipynb) and the
   [profile index](backgrounds/profile.ipynb) before constructing your own profile.
3. Choose a simulation and inspect which files it loads from `profiles/`.
4. Analyse simulation data with `analysis/`, or background stability with `spectral/`.

## Catalogue

### Complete workflows

Start with [one Proca star from equilibrium to its density spectrum](workflows/00_complete_scientific_workflow.ipynb).
Run `python scripts/fetch_data.py workflow` to fetch only this notebook.
It constructs its own profiles, evolves the field and analyses the saved run.

- [Background profile](workflows/background_profile.ipynb).
- [Gaussian simulation](workflows/gaussian_simulation.ipynb).
- [Generated-data visualization](workflows/visualize_generated_data.ipynb).
- [Selective output](workflows/selective_output.ipynb).

- [Density and optional polarization](workflows/01_video_planes_and_profiles.ipynb).
- [3D volumes and synchronized slices](workflows/02_video_volume_3d.ipynb).
- [Transition from a plane to a volume](workflows/03_video_cinematic_transition.ipynb).

### Initial profiles

- [Index](backgrounds/profile.ipynb).
- [Shooting](backgrounds/01_shooting_method.ipynb), [Newton fitting](backgrounds/02_fitting_method.ipynb) and [collocation](backgrounds/03_collocation_method.ipynb).
- [Method comparison and radius sensitivity](backgrounds/04_solver_comparison.ipynb).
- [Radial interpolation, cutoff checks and signed amplitudes](backgrounds/08_radial_initialization.ipynb).
- [Asymptotic matching, numeric profile export and 3D initialization](backgrounds/05_asymptotic_matching.ipynb).
- [Linear polarization](backgrounds/profile_linear.ipynb).
- [Radial polarization](backgrounds/profile_radial.ipynb).
- [Multifrequency](backgrounds/profile_multifrequency.ipynb).
- [Multifrequency with prescribed masses](backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb) — step-by-step constrained boundary-value guide with node checks.
- [Self-interaction](backgrounds/profile_self_interaction.ipynb).

### Simulations

- [Gaussian](simulations/scalar/gaussian.ipynb).
- [Soliton without self-interaction](simulations/scalar/soliton_lambda_0.ipynb).
- [Soliton and Gaussian](simulations/scalar/soliton_gaussian.ipynb).
- [Soliton halo](simulations/scalar/soliton_halo.ipynb).
- [Linear Proca](simulations/vector/proca_linear.ipynb).
- [Circular Proca](simulations/vector/proca_circular.ipynb).
- [Radial Proca](simulations/vector/proca_radial.ipynb).
- [Multifrequency](simulations/vector/multifrequency.ipynb).
- [Radial/linear Proca collision](simulations/vector/collision_proca_radial_linear.ipynb).
- [ℓ-boson](simulations/multicomponent/ell_boson.ipynb).

### Analysis and stability

- [Radial and component profiles, probe spectra and controlled mode checks](workflows/postprocessing.ipynb).
- [Core and halo validation](workflows/core_stability.ipynb) checks aperture dependence and damping rates.
- [Controlled remnant example](workflows/remnant_characterization.ipynb) and
  [characterization of a saved run](analysis/06_remnant_characterization.ipynb).
- [Soliton frequency](analysis/03_frequency_analysis.ipynb).
- [Simulation visualization](analysis/05_visualization_and_videos.ipynb).
- [Free ℓ-boson parity and eigenvectors](spectral/01_ell_boson_parity.ipynb) — select `J` and extract `A_L` and `B_L` from each channel.
- [Spectral validation](spectral/02_ell_boson_validation.ipynb) — compare the [published even modes](spectral/ell_boson_reference.csv) with Chebyshev results and check odd modes independently. Run all six spectral examples with `python scripts/run_notebook_smoke.py --collection spectral`.
- [Linear Proca stability](spectral/proca.ipynb).
- [Circular Proca stability](spectral/proca_circular.ipynb) compares density and spin interactions for the same equilibrium.
- [Radial Proca stability](spectral/proca_radial.ipynb).
- [Multifrequency stability](spectral/proca_multifrequency.ipynb).

The four Proca examples compare the direct calculation with an explicit call to
`LamJval`. The [single-frequency guide](../docs/spectral-stability/index.md#proca-background)
explains how to reuse a solver result and inspect each block. The circular example
selects a positive in-plane frequency and plots both Cartesian coefficients.
In the linear, radial and multifrequency examples, select `J_MODE`, `COMPONENT` and optionally
`MODE_ID` in the [eigenvector example](../docs/spectral-stability/index.md#mode-components-and-eigenvectors).
The plots show a longitudinal mode, a radial and poloidal mixture, and a
two-field mode. The full complex column and each radial pair remain available.

Earlier analysis notebooks remain in [legacy](analysis/legacy/README.md) as
historical examples. Use the current analysis sequence for new work.

## Paths and outputs

Install from the repository root with `python -m pip install -e ".[notebooks]"`.
Fetch notebook/profile contents with Git LFS as described in
[installation](../docs/installation.md). Choose `python scripts/fetch_data.py soliton`
for the first soliton example, `python scripts/fetch_data.py analysis` for the
six analysis notebooks or `python scripts/fetch_data.py notebooks` for the automated
collections. Bootstrap cells search parent folders
for the repository; set `EUSKARA_PROJECT_ROOT` when running elsewhere.

Reference profiles remain in [profiles](../profiles/README.md). Profile-building
notebooks retain that output location to remain compatible with consumers.
Reference simulations are listed in [runs](../runs/README.md).

[Simulation templates](simulations/README.md) use `runs/simulations/<family>/<experiment>/<case>/`
with an optional variant. Workflows use `runs/workflows/<notebook>/`
or `EUSKARA_EXAMPLE_OUTPUT`. Didactic runs use separate directories under
`runs/didactics/<notebook>/` and also accept `EUSKARA_EXAMPLE_OUTPUT`.
Study-specific paths and overrides are documented in each study's README.
Generated data are ignored by Git; curated reference data have explicit exceptions.

For the scalar ground state, select `runs/simulations/scalar/soliton_lambda_0/n0`
after running the soliton notebook. The [analysis inventory](analysis/README.md)
also lists the historical references. Volumetric averages require 3D data.

Review disk and memory estimates before running. The default output budget is
2 GiB and nonempty simulation directories are rejected. In selective examples,
`VOLUME_SAMPLES=8` retains eight density volumes; zero disables them. See
[output planning](../docs/output-planning.md).

Check the automatic workflows and didactic notebooks in fresh kernels with:

```bash
python scripts/fetch_data.py notebooks
python scripts/run_notebook_smoke.py --collection all
```

Full research studies remain manual. Saved notebook outputs document a run;
they do not establish physical convergence.

- [Colisiones frontales](frontal_collisions/README.md): dos solitones con fase relativa configurable; cuatro combinaciones de potencial periódico/aislado y pared tanh desactivada/activada, más comparación y vídeos 2D.
