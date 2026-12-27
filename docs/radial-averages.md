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
do not assume selective outputs have uniform spacing. The center is fixed within a call. For a moving object,
recenter each snapshot explicitly with the same radial edges and ensure those
shells fit inside every snapshot's bounds before averaging the profiles.

## Saved-run profiles

[Run the quickstart](quickstart.md) to create the small Gaussian example.
Read its volumes once, then vary the aperture using the reduced data.

```python
import numpy as np
from euskara.postprocessing import radial_profiles, core_history

p = radial_profiles("runs/example", np.linspace(0, 5, 11))
print(p["time"][-1], p["fraction_radii"][-1])
print(p["enclosed_mass"][-1, -1] / p["box_mass"][-1])
for radius in (1.5, 2.0):
    h = core_history(p, core_radius=radius)
    print(radius, h["mean_core_mass"], h["core_mass_std"])
```

`radial_profiles` prefers `volume_rho` for total density. If only `volume_psi`
is available, it sums the component densities. With `components=True` it
uses **only** `volume_psi` for both totals and channels, even when the two
streams have different output times. Save it with `SaveRule("volume", ["psi"])`.
See the [two-field example](../notebooks/workflows/postprocessing.ipynb).
The reduction keeps one snapshot and its working arrays in memory. It sorts
cell distances once per unchanged grid and centre for the fraction radii.

With `components=True`, the result includes `field_representation`. Only
`"vector"` adds `direction_tensor`, `radial_mass` and `off_center_mass`.
An undeclared triplet retains its profiles and probes. For guidance on
`"unknown"` see the [remnant analysis](analysis.md).

Choose a Cartesian point, `center="com"` for the whole-box centre of mass or
`center="peak"` for the first maximum of total density in array order. All
components use this same centre. There is no periodic unwrapping. Check
`centers` for jumps between objects. A density maximum can lie on a shell
away from the symmetry centre of a radially polarized configuration. Prefer
a known centre or a well-localized centre of mass in that case.

Start `edges` at zero and end at a complete sphere. `stride` selects saved
positions before loading. `t_start` and `t_end` retain actual saved samples
in the closed interval. Inspect `time` for the resulting limits. To integrate
a subwindow with interpolated endpoints, pass the full profiles and times
to `temporal_average`.

| Output | Meaning |
| --- | --- |
| `profiles`, `angular_std` | Mean and population standard deviation of cell densities within each shell at each time. Finite shell width and radial gradients contribute to the scatter. |
| `mean_density`, `density_std` | Trapezoidal mean and root mean squared deviation of shell means over the selected times. Both are undefined for a single snapshot. |
| `shell_mass`, `enclosed_mass` | Sum of $n_i\Delta V$ in each shell and its cumulative sum through the shell's outer edge. The final edge is inclusive. Empty shells contribute zero. |
| `central_density`, `peak_density` | Mean over equally close cells nearest the centre inside the aperture, and maximum anywhere in the box. |
| `rms_radius` | $\sqrt{\sum_i n_i r_i^2 / \sum_i n_i}$ inside the outer sphere. |
| `fraction_radii`, `fractions` | Smallest cell distances enclosing the specified fractions (default 0.50, 0.90 and 0.99) of the particles inside the outer sphere. |
| `box_mass` | Particle number over the entire box, useful for checking the coverage of the outer sphere. |

Size measurements use actual cell distances. Changing the intermediate edges
leaves them unchanged. An empty aperture or inactive channel gives `NaN`
radii. Check several outer radii before interpreting $R_{90}$ as a size.
The aperture alone says nothing about gravitational binding.

The profile shape is `(time, shell)`. Fields with the `component_` prefix insert
a channel axis immediately after time, for example `component_profiles` has
shape `(time, component, shell)` and `component_mean_density` has shape
`(component, shell)`. Each channel's fraction radii refer to its own enclosed
particle number. Component densities add, but their standard deviations
generally do not. The [analysis notebook](../notebooks/analysis/02_radial_profiles.ipynb)
saves numeric arrays in `radial_history.npz` and size histories in `radial_sizes.csv`.

## Validation

`tests/test_radial.py` checks constant fields, empty shells, a translated
spherical field, shell boundaries, Gaussian thin-shell accuracy, irregular
times, interpolated windows, cumulative means, and invalid inputs. The
self-contained visualization workflow saves density volumes and plots the
instantaneous and time-averaged profiles using the archive's physical times.
