# Angular and temporal density averages

**English** · [Español](es/radial-averages.md)

Use `angular_average` and `temporal_average` from `euskara.observables`
(or the package root) to turn full Cartesian density snapshots into radial
profiles and a time-averaged profile. See the
[visualization guide](visualization.md), [API guide](api.md),
[analysis notebook](../notebooks/analysis/02_radial_profiles.ipynb), and
[self-contained visualization workflow](../notebooks/workflows/visualize_generated_data.ipynb).

## Definition and discretization

For a fixed center **c**, the angular mean is

$$\bar n(t,r)=\frac{1}{4\pi}\int n(t,\mathbf c+r\hat{\mathbf u})\,d\Omega.$$

The implementation approximates this by averaging cell-center density values
in spherical shells. For shell k, the result is the sum of its values divided
by its cell count. Uniform Cartesian cells have equal volumes, so no additional
radius-squared or sine-of-angle weights should be applied. Finite shells give a
volume-weighted radial average, not an exact surface integral at the midpoint.
Reduce shell thickness and refine the spatial grid to assess convergence;
very thin shells can be empty or poorly sampled, especially near the origin.

`angular_average(density, coordinates, radial_edges, center=(0, 0, 0))`
returns `(radii, profiles, counts)`:

- `density`: a real, finite array of shape `(nx, ny, nz)` or `(nt, nx, ny, nz)`.
- `coordinates`: three increasing uniformly spaced vectors, a dictionary with
  `x`, `y`, `z`, or the sparse grids returned by `RealGrid`. Axis spacings may
  differ; nonuniform axes and dense coordinate meshes are rejected.
- `radial_edges`: explicit, strictly increasing nonnegative shell boundaries.
- `radii`: shell midpoints, not mean cell radii.
- `profiles`: shape `(nr,)` or `(nt, nr)`; empty shells contain `NaN`.
- `counts`: number of cells in each shell, shared by all snapshots.

Shells include their lower boundary and exclude their upper boundary, except
for the last shell, which includes the final edge. Cells outside the specified
range are ignored. The outer radius must fit within the coordinate-center
bounds on all three axes. This conservative restriction excludes incomplete
spheres near box boundaries; no periodic wrapping or extrapolation is used.
The shell indices and counts are computed once per call and reused across time.
Snapshots are reduced one at a time without constructing a second 4D volume.

For multicomponent fields, first compute `np.sum(np.abs(psi)**2, axis=1)` if
`psi` has shape `(nt, ncomponents, nx, ny, nz)`. Averaging the complex field
before squaring is a different observable. Lines or planes cannot recover a
3D angular average without additional symmetry assumptions.

## Temporal mean and cumulative mean

`temporal_average(profiles, times, *, t_start=None, t_end=None, cumulative=False)`
computes

$$\langle n\rangle_{t,\Omega}(r)=\frac{1}{t_b-t_a}
\int_{t_a}^{t_b}\bar n(t,r)\,dt.$$

The leading profile axis corresponds to strictly increasing physical times.
At least two samples are required. Trapezoidal integration accounts for
irregular output intervals; this is not an arithmetic average of snapshots.
The default interval spans all samples. Optional bounds must lie within that
interval and have positive duration. Boundary profiles are linearly
interpolated when a bound falls between samples. No extrapolation is performed.
Choose `t_start` after the initial transient when measuring a relaxed profile.
Temporal resolution still limits the accuracy of the integral.

With `cumulative=True`, the function returns `(sample_times, means)` for
averages from `t_start` to each returned time. These times include interpolated
endpoints and the original interior samples. The first row is `NaN` because
its interval has zero duration. Empty-shell NaNs propagate rather than being
silently dropped. A moving window can be evaluated by calling the function
with successive `t_start`/`t_end` pairs.

## Reading saved volumes

For [selective output](selective-output.md), save full density volumes using
`SaveRule("volume", ["rho"])` in the output rules, then read their actual times:

```python
import numpy as np
from euskara.io import read_output
from euskara.observables import angular_average, temporal_average

saved = read_output("runs/my_simulation", "volume_rho", last=100)
coordinates = saved["coordinates"]
rmax = min(min(-v[0], v[-1]) for v in coordinates.values())
dr = max(v[1] - v[0] for v in coordinates.values())
edges = np.linspace(0, rmax, max(1, int(rmax / dr)) + 1)
r, profiles, counts = angular_average(saved["data"], coordinates, edges)
mean_profile = temporal_average(profiles, saved["time"])
t, cumulative = temporal_average(profiles, saved["time"], cumulative=True)
```

Use `last=100` to load only the last 100 saved volumes (or all if fewer exist).
Alternatively, `samples=slice(20, 100, 2)` selects saved positions before loading
any volume. The returned time array follows the same selection.

For legacy `end_save_rho.npz` output, load `save_rho{index}` arrays in
`snapshot_index` order and use the archive's `time` array. Older archives
without times require reconstructing times from the original saving schedule;
do not assume selective outputs have uniform spacing. The analysis notebook
shows both paths. The center is fixed within a call. For a moving object,
recenter each snapshot explicitly with the same radial edges and ensure those
shells fit inside every snapshot's bounds before averaging the profiles.

## Validation

`tests/test_radial.py` checks constant fields, empty shells, a translated
spherical field, shell boundaries, Gaussian thin-shell accuracy, irregular
times, interpolated windows, cumulative means, and invalid inputs. The
self-contained visualization workflow saves density volumes and plots the
instantaneous and time-averaged profiles using the archive's physical times.
