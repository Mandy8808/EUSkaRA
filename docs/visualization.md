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
