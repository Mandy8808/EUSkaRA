# Simulation notebooks

The ten current notebooks use `EvolutionConfig`, `OutputConfig` and
`DiagnosticsConfig`, explicit output rules, saved physical times and a common
analysis helper. Their evolution calls have been tested through the configured final times on reduced grids. See [validation status](#validation-status).

## Campaign names

The default path is `runs/simulations/<family>/<experiment>/<case>/`.
Use `VARIANT = f"L{evolution.gridlength:g}_R{evolution.resol}"` to add a grid
directory for convergence studies. For instance, `vector/proca_radial/n1/L80_R180/`
describes the first radial excitation on a box of length 80 with 180 points per
axis. Choose another variant when changing the boundary conditions at fixed grid.

| Family | Experiment | Case with the supplied inputs |
| --- | --- | --- |
| `scalar` | `gaussian` | `central_mass` |
| `scalar` | `soliton_lambda_0` | `n0` and `n1` |
| `scalar` | `soliton_gaussian`, `soliton_halo` | `n0` |
| `vector` | `proca_linear`, `proca_circular` | `n0` |
| `vector` | `proca_radial` | `n1` |
| `vector` | `collision_proca_radial_linear` | `n0_n0` in radial, linear order |
| `vector` | `multifrequency` | `nx0_ny1_nz2` |
| `multicomponent` | `ell_boson` | `ell1_n1` |

The shipped single-field collections use index 0 for the ground state and
index 1 for the first excitation. A separate export can contain any branch
at index 0. For a custom file, review `CASE` and `NODES` before evolving.
Use `None` for unknown counts. The labels go into `output.campaign` in
`run_metadata.json`. They do not change the equations or the chosen address.
The [historical catalogue](../../runs/README.md) remains available in place.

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
| Three distinct frequencies | [Multifrequency](vector/multifrequency.ipynb) | `profiles/three_frequencies_012.npz` |
| ℓ-boson | [ℓ-boson](multicomponent/ell_boson.ipynb) | Radial archive for the selected ℓ; supplied setup uses ℓ=1 |

Reference archives are `profiles/profiles_const_lam_0_n_0_1.npz` and
`profiles/profiles_rad_lam_0_n_0_1.npz`. Use the trusted files bundled with this revision.
See [installation](../../docs/installation.md). These object archives require
pickle support and must not be replaced with untrusted downloads.

A single numeric export uses `PROFILE_FILE` and `index = 0`. Keep `REFERENCE` set to
the trusted historical archive. For a locally generated historical collection,
point `REFERENCE` explicitly to that trusted file. The collision template exposes
two pairs of paths. The selected profiles must cover the physical cutoff in evolution units.
The reader converts units exactly once. See the [matching notebook](../backgrounds/05_asymptotic_matching.ipynb).

The three-frequency template loads `profiles/three_frequencies_012.npz` directly.
Both the current and migrated notebooks use the generic `soliton` initializer
with `field_representation="vector"` for the Cartesian amplitudes. This records
the basis for remnant analysis even with `Ji=False`. Keep the third channel
when its amplitude vanishes. For independent scalar fields, set
`field_representation="scalar"`.

This equilibrium has nodes (0, 1, 2). The two-frequency collection has an empty
third slot and cannot provide three distinct occupied modes. See the
[reference table and regeneration instructions](../../profiles/README.md).
Reproducing the archived experiment would require its original external
`sigma_0_Mult_19.npy` file.

## Radial sampling

The nine tabulated templates expose `RADIAL_INTERPOLATION` and `RADIAL_EXTRAPOLATION`.
Keep `linear` and `error` for new experiments. Select `left` and use the same
input table to reproduce historical sampling. Use `zero` only to truncate
a component beyond its last sample. For a physical continuation, match the
tail before sampling. Compare the methods in the [radial initialization example](../backgrounds/08_radial_initialization.ipynb).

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
the original `np.random.seed(12335)` sequence. Radial tables retain the original spacing and now stop at the model cutoff. The radial spacing is independent of the 3D grid.

The Gaussian model's unused zero `Plim`/`rmax` placeholders are replaced by valid
typed defaults. Mass, energy and momentum diagnostics are enabled in the new
examples. Output uses `SaveRule` rather than legacy saving dictionaries; planes,
lines and volume selections are explicit and editable. Frequency sampling choices
are retained where previously enabled. Figures use independent diagnostic times.

`_common.py` uses the package reader to prepare a scalar table and its radial mass. Physical model choices remain visible in each notebook. The
[archive notes](legacy/README.md) describe the frequency migration in the legacy
multifrequency example. The manifest records current hashes and the original
revision for the migrated notebook.

## Validation status

All ten templates reached their configured final times in reduced-grid tests,
including both scalar states (eleven evolutions). The three-frequency example
reached $t=1000$. The checks ran the initialization and evolution cells on
$48^3$, $49^3$ or $60^3$ grids, with fewer saved outputs and adjusted time steps.
They checked saved times, particle number and energy. The mixed scalar and halo
examples needed shorter steps to control energy drift. The notebooks keep
their original production grids and are distributed without execution outputs.
Check convergence in space and time before interpreting the physics.
CI runs the small [matching example](../backgrounds/05_asymptotic_matching.ipynb).

The reader reconstructs physical amplitudes. The mass calculation uses
`np.abs(profile.profiles[0])**2` with `gamma=0` to avoid applying the radial
factor twice. See the [density convention](../../docs/migration.md#radial-mass-one-density-contract).
