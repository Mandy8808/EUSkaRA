# Visualisation

**English** · [Español](es/visualization.md)

Saved simulation data can be inspected with the plotting and saving helpers
in `euskara.visualization` and with the notebook
[`05_visualization_and_videos.ipynb`](../notebooks/analysis/05_visualization_and_videos.ipynb).
The visualisation workflow can plot slices, profiles, densities, potentials
and diagnostic histories; HTML video export requires no encoder; FFmpeg is needed only for optional MP4 export.

Simulation-specific figures are implemented in
`euskara.visualization.simulation_plots`. Reusable helpers such as
`colorBar_and_normaliz` and `colored_line` live in
`euskara.visualization.plot_tools`.

Background profile plots are part of the same canonical namespace:
`plotUsingPerf`, `plotUsingDiscSol`, `plotUsingSol` and `plotPerf` are
available from `euskara.visualization` (and from the package root). Shared
Matplotlib defaults and the `get_colors` palette live in
`euskara.visualization.configuration`.

Run simulations into a dedicated directory, then pass that directory to the
existing notebook or plotting helper. Representative figures and videos are
available under [`galleries/`](../galleries/), while sample outputs are in
[`runs/`](../runs/).

For frequency and oscillation analysis, see
[`03_frequency_analysis.ipynb`](../notebooks/analysis/03_frequency_analysis.ipynb).
The [API guide](api.md) lists diagnostic and frequency helpers.

## Scientific videos

Open a saved NPZ or HDF5 run with `Visualization(run)`. The three
examples generate small simulations without external profiles.

| Mode | What the viewer shows | Required output |
| --- | --- | --- |
| [`plane`](../notebooks/workflows/01_video_planes_and_profiles.ipynb) | Density on XY, XZ or YZ | Density or field on the plane or a full volume |
| [`profiles`](../notebooks/workflows/01_video_planes_and_profiles.ipynb) | Slice, linear and log component densities, real parts | Complex field on the plane or in a volume |
| [`volume`](../notebooks/workflows/02_video_volume_3d.ipynb) | Rotating 3D density | `volume_rho` or `volume_psi` |
| [`split`](../notebooks/workflows/02_video_volume_3d.ipynb) | Simultaneous slice and volume from one snapshot | Same as `volume` |
| [`transition`](../notebooks/workflows/03_video_cinematic_transition.ipynb) | Evolving slice, zoom, tilt and orbit | Plane history plus a matching final volume, or a volume history |

### From a slice to a rotating volume

To keep disk use low, save density planes throughout the evolution and a
single final volume. Pass this configuration to `evolve` as `output_config`.
An explicit list replaces the default output rules. Include any diagnostics
you also need. See [selective output](selective-output.md).

```python
from euskara import OutputConfig, SaveRule, Final

output = OutputConfig(
    address="runs/my_simulation", format="hdf5", save_number=100,
    rules=[SaveRule("plane", ["rho"], ["xy"]),
           SaveRule("volume", ["rho"], selection=Final())],
)
```

Once the run is complete, inspect the camera change and the last frame before exporting.

```python
from euskara import Visualization

viewer = Visualization("runs/my_simulation")
movie = viewer.movie("transition", center="com", fps=24, height=720,
                     transition_seconds=3, orbit_seconds=8)
movie.preview(movie.cut).savefig("start_of_zoom.png")
movie.preview(-1).savefig("last_frame.png")
movie.save("remnant.mp4")
```

The orange bar tracks movie progress. The time label reports simulation time.
With `freeze=True` (default) the orbit holds the last state. With
`freeze=False` save several volumes, for example with `Last(20)`. The
camera starts at the first common snapshot and interpolates the volumes
in physical time through the last selected plane. Both streams must agree
on snapshot IDs and physical times at the join. A plane by itself contains
no depth information. Selecting a single volume in `volume` or `split`
produces one orbit at constant time.

### Optional polarization

Arrows are **off by default**, including for multicomponent fields. Scalar
and density-only simulations need no polarization. For the next example
use a **different output rule**, `SaveRule("plane", ["psi"], ["xy"])`,
and a field whose first two components are Cartesian vector components.

```python
profiles = viewer.movie("profiles", plane="xy", polarization=False)
vector = viewer.movie("profiles", plane="xy", polarization=(0, 1))
vector.preview(0)
```

The arrows show the real parts of the chosen field components divided by
the square root of the total density. They depend on the field phase.
The display masks densities at or below 0.1% of the slice maximum.
`polarization=True` chooses the Cartesian pair for the selected plane
(XZ uses 0 and 2). An explicit pair sets the order. The viewer rejects
missing components. In `split`, arrows require `volume_psi`. In
`transition`, arrows appear during the initial plane history. In `volume`
the display is density only. For a scalar profile, call only the first line
of the example. Component cuts use the grid point nearest zero on the
second axis. The caption reports the actual fixed coordinate.

The original `Visualization(run, (fig, axes)).video(...)` still accepts
custom layouts, line streams and HTML playback. It now defaults to density
for a complex plane. Pass `plot2D="polarization"` explicitly to recover
the previous arrow overlay.

### Sampling, camera and export

- `samples=slice(0, None, 2)` selects alternate saved positions. Include
  the final matching volume for a transition. `movie.time` gives the
  physical time at every frame. A constant number of frames per interval
  can give a variable playback speed for nonuniform output times.
- `frames_per_sample=2` inserts one intermediate frame per saved interval
  before the camera sequence. Density interpolation is linear. For complex
  fields the renderer aligns each component by the phase of its overlap,
  interpolates the amplitudes and restores the phase. Supply `omegas` in
  angular units to multiply each displayed component by exp(+i ω t).
  Use the original snapshots for spectral measurements.
- `center="box"`, `"peak"`, `"com"` or a fixed XYZ position sets the 3D
  crop centre. `span` is its side length in simulation units. The crop
  stays inside the grid. A peak can switch between objects during a
  collision and the Cartesian centre of mass can jump across periodic edges.
  Use a fixed centre when object identity matters.
- `azimuth` and `elevation` are degrees. `transition_seconds` divides
  equally between zoom and tilt. `orbit_seconds` sets the rotation period.
  `opacity` adjusts attenuation. The renderer integrates emission and
  absorption along rays through the density. A pixel combines several
  depths. Use the slice for quantitative local values.
- `scale="log"` uses a fixed six-decade range by default. Choose `"linear"`
  or pass `limits=(1e-6, 1.)` to compare runs on the same scale and skip
  the automatic peak scan. `cmap`, `title` and `background` control style.
  Backgrounds can be `"black"` or `"white"`.
- `height` is an even pixel count for a 16:9 frame. `fps` is the playback
  rate. `movie.preview(i)` returns a Matplotlib figure. `movie.html()`
  and `movie.save("clip.html")` suit short previews within Matplotlib's
  embedding limit. For long videos use MP4 with FFmpeg and libx264.
  Exports require `overwrite=True` to replace a file.

## Output by variable, geometry, and time

See [selective output](selective-output.md) for `SaveRule`, `All`, `Last`, `TimeRange`, `Final`, independent diagnostics, all three planes and axes, and reading actual coordinates.

## Angular and temporal averages

See [angular and temporal density averages](radial-averages.md) for
`angular_average`, `temporal_average`, their numerical implementation, and
examples using full density volumes and physical output times.

## Reference and local runs

See the [dataset inventory](../runs/README.md) for preserved reference data.
Select a run with `RUN_INDEX` or `RUN_PATH` after inspecting the inventory.
Leave both at their defaults to use `EUSKARA_ANALYSIS_OUTPUT`. Full-volume
radial averages are skipped when neither density nor complex volumes exist.
See the [analysis guide](analysis.md) for the five-notebook workflow.
The [small visualization workflow](../notebooks/workflows/visualize_generated_data.ipynb)
generates its own volumes and is the shortest complete example.

See [common reading and resource planning](output-planning.md) for automatic format
detection, sample selection, physical-time handling and the updated video reader.

`Visualization.loadData` disables pickle by default. New NPZ diagnostics use numeric records. For legacy object arrays see [migration](migration.md#numeric-diagnostics).
