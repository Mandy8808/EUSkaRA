# Profiles

## Radial profiles

The simulations read the following files from `profiles/`. Fetch them with
`python scripts/fetch_data.py profiles` from the repository root or regenerate
them from the indicated notebooks. The four collections
use the original filenames and array layouts, with updated numerical samples.

| Reference file | Notebook | Contents in background units |
| --- | --- | --- |
| `profiles_const_lam_0_n_0_1.npz` | [Linear](../notebooks/backgrounds/profile_linear.ipynb) | $\gamma=0$, $\lambda=0$, $n=0,1$ |
| `profiles_rad_lam_0_n_0_1.npz` | [Radial](../notebooks/backgrounds/profile_radial.ipynb) | $\gamma=1$, $\lambda=0$, $n=0,1$ |
| `profiles_const_lam_1_n_0_1.npz` | [Self-interaction](../notebooks/backgrounds/profile_self_interaction.ipynb) | $\gamma=0$, $\lambda=1$, $n=0,1$ |
| `profiles_multifrequency.npz` | [Multifrequency](../notebooks/backgrounds/profile_multifrequency.ipynb) | Two solutions with node counts $(0,1)$ and an inactive third field |
| `three_frequencies_012.npz` | [Multifrequency](../notebooks/backgrounds/profile_multifrequency.ipynb) | Three occupied fields with node counts $(0,1,2)$ |
| `multifrequency_N43p5_fraction0p6.npz` | [Fixed mass](../notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb) | $N=43.5$, $N_y/N=0.6$, nodes $(0,1)$ and an inactive third field |

The fixed-mass notebook uses entry 1 of `profiles_multifrequency.npz` as a seed.
Regenerate the seed first. The solver enforces both particle numbers and saves
its diagnostics in `multifrequency_N43p5_fraction0p6.json`. This solution keeps
the numerical domain through $R=60$. The other five files use matched tails through
$R=150$. The [three-frequency simulation](../notebooks/simulations/vector/multifrequency.ipynb)
uses the supplied triplet, an independent example with three nonzero fields.

For details on the underlying equations and background configurations, see [Background solutions](../docs/theory/background-solutions.md).

For details on the boundary-fitting procedure used in the multifrequency case, see [Background fitting workflow](../docs/workflows/background-fitting.md).

## Single-frequency Proca spectra

Use `load_profile(path, index=0, trusted=True)` for the trusted historical
collections above. Choose `index=1` for the first excited state. For new
numeric single-profile exports use `load_profile(path)`. Pass the profile and
the polarization to [ProcaBackground](../docs/spectral-stability/index.md#proca-background).
The `profiles_const_*` collections support linear and circular polarization
at the same normalized background coupling. For `profiles_rad_*` choose
`"radial"`. The loaded physical amplitude already includes the factor $r$.
Specify `couplings=(lambda_n, lambda_s)` for spin interactions.

## Using a multifrequency profile for stability

In `profiles_multifrequency.npz`, both records retain their original
`[energy, radius, sigma, dsigma, u, du]` layout. The empty row has
$E_z=0$, $\sigma_z=\sigma_z'=0$, $u_z=-\Phi$ and $u_z'=-\Phi'$.
The numeric fixed-mass archive already stores the common potential separately.
[MultifrequencyBackground](../docs/spectral-stability/index.md#multifrequency-background)
reconstructs every effective potential from that common field. For a trusted
older collection, `load_profile` recovers it from the first occupied row.
No new shooting run is needed. The 3D amplitudes and frequencies are unchanged.

## Using a profile in a simulation

The [worked example](../notebooks/backgrounds/05_asymptotic_matching.ipynb) explains how
to choose the matching radius, check particle drift and prepare uniform radial tables.
For a converged result, `result.export_profile("profiles/custom.npz", outer_radius=150.)`
creates a single numeric configuration. Choose an exterior radius larger than the solver
domain. Omit it to preserve the numerical domain. Existing paths are protected by default.

From the project root, read the supplied single-field archives with

```python
from euskara.backgrounds import load_profile

radial = load_profile("profiles/profiles_rad_lam_0_n_0_1.npz", index=1, trusted=True)
table = radial.sample(dr=.002, cutoff=20.)[0]
```

Use `trusted=True` only for known object archives. The four collections have
indices 0 and 1. Both single-configuration files use numeric arrays and index 0,
so they can be opened without pickle.

## Regenerating references

The export flags default to `False`. Review the node counts, profile and changes
in particle number before replacing any input. Back up files used for past runs.

- For the four collections set `EXPORT=True` and, to replace a file, `OVERWRITE_PROFILE=True`.
- For the triplet set `EXPORT_TRIPLET=True` and, to replace it, `OVERWRITE_TRIPLET=True`.
- For the fixed-mass NPZ and JSON set `SAVE_PROFILE=True` and, to replace them, `OVERWRITE_PROFILE=True`.

After changing a background, recompute its spectral modes before seeding new evolutions.
