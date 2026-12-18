# Simulation notebooks

The ten current notebooks use `EvolutionConfig`, `OutputConfig` and
`DiagnosticsConfig`, explicit output rules, saved physical times and a common
analysis helper. **They have not been executed after migration.** Syntax and
structure checks do not establish successful execution or scientific convergence.

## Catalogue

| Model | Notebook | Required reference |
| --- | --- | --- |
| Two Gaussians and a central mass | [Gaussian](scalar/gaussian.ipynb) | None |
| Scalar n=0 and n=1 | [Solitons](scalar/soliton_lambda_0.ipynb) | Constant-polarization radial archive |
| Eight solitons plus a Gaussian | [Mixed scalar](scalar/soliton_gaussian.ipynb) | Constant-polarization radial archive |
| Ten solitons | [Halo](scalar/soliton_halo.ipynb) | Constant-polarization radial archive |
| Linear Proca | [Linear](vector/proca_linear.ipynb) | Constant-polarization radial archive |
| Circular Proca | [Circular](vector/proca_circular.ipynb) | Constant-polarization radial archive |
| Radial Proca | [Radial](vector/proca_radial.ipynb) | Radial-polarization archive |
| Radial/linear collision | [Collision](vector/collision_proca_radial_linear.ipynb) | Both radial archives |
| Three distinct frequencies | [Multifrequency](vector/multifrequency.ipynb) | `profiles/sigma_0_Mult_19.npy`, not supplied in this checkout |
| ℓ-boson | [ℓ-boson](multicomponent/ell_boson.ipynb) | Radial archive for the selected ℓ; supplied setup uses ℓ=1 |

Reference archives are `profiles/profiles_const_lam_0_n_0_1.npz` and
`profiles/profiles_crad_lam_0_n_0_1.npz`. Fetch trusted archives using Git LFS;
see [installation](../../docs/installation.md). These object archives require
pickle support and must not be replaced with untrusted downloads.

## Workflow

1. Load the environment and choose boundary/backend options.
2. Prepare the profiles and physical model, keeping conversions visible.
3. Inspect the named configurations, explicit saved streams and resource estimate.
4. Run evolution only when ready for the full experiment.
5. Read actual saved times and plot diagnostics and the last density plane.
6. Optionally enable density animation; MP4 export is off by default.

All current notebooks use periodic gravity without absorption initially. Changing
to isolated VGF changes gravity, while the kinetic FFTs remain periodic. Enabling
absorption requires a valid width and a positive chosen strength. Those changes
create a different experiment and require a fresh output directory.

Default directories are `runs/simulations/<family>/<experiment>/<case>`.
`EUSKARA_SIMULATION_OUTPUT` overrides the family-level parent; experiment and case
subdirectories remain distinct. `EUSKARA_NUM_THREADS` overrides the thread count;
its default retains the original CPU count. `EUSKARA_PROJECT_ROOT` locates the
checkout when starting elsewhere. Nonempty run directories remain protected.
The two scalar soliton cases retain their independent n=0 and n=1 parameter sets.

For analysis only, run the environment cell, replace `ANALYSIS_DIR` with an
existing directory, and run the analysis section. The helper discovers saved
streams and handles any number of mass components. Missing diagnostics are
reported rather than fabricated. Energy normalization uses `abs(E(0))`; a near-zero
initial energy switches to absolute change. Absorbing runs use their mass ledger
and do not label energy/momentum removal as conservative drift.

## What changed and what was retained

The physical model definitions, radial conversions, radial table spacing, grid
sizes, durations, couplings, phases and velocities are retained. The halo retains
the original `np.random.seed(12335)` sequence. The original fine radial spacing
can use substantial memory even before the 3D resource estimate; it is not the
3D grid spacing and has not been optimized as part of this migration.

The Gaussian model's unused zero `Plim`/`rmax` placeholders are replaced by valid
typed defaults. Mass, energy and momentum diagnostics are enabled in the new
examples. Output uses `SaveRule` rather than legacy saving dictionaries; planes,
lines and volume selections are explicit and editable. Frequency sampling choices
are retained where previously enabled. Figures use independent diagnostic times.

`_common.py` contains only reference loading and saved-data analysis/plotting;
physical preparation remains visible in each notebook. The original notebooks,
including outputs, are preserved byte for byte under [legacy](legacy/README.md).
Their hashes and original relative paths are recorded in `legacy/manifest.json`.

## Validation status

No notebook cells or simulations were run during this migration. Before scientific
use, execute reduced cases in fresh kernels with NumPy and pyFFTW, then perform
resolution and time-step checks for the intended full runs. Multifrequency also
needs its missing compatible input profile and a check of radial support before
interpolation. CI's ordinary workflow runner does not execute these manual studies.

Radial mass calls now form density explicitly as `np.abs(sd)**2` before calling
`massVal`. All import paths use the same density integral; see the
[migration note](../../docs/migration.md#radial-mass-one-density-contract).
The archived notebooks retain the old amplitude calls and must be adapted in a
working copy before execution. The new density interpolation can slightly change
reported radial masses on a finite grid; the evolution's initial fields are unchanged.
