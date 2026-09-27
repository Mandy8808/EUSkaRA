# Visualisation

Saved simulation data can be inspected with the plotting and saving helpers
in `euskera.visualization` and with the notebook
[`visualize_simulation_data.ipynb`](../notebooks/analysis/visualize_simulation_data.ipynb).
The visualisation workflow can plot slices, profiles, densities, potentials
and diagnostic histories; FFmpeg is only required for video export.

Simulation-specific figures are implemented in
`euskera.visualization.simulation_plots`. Reusable helpers such as
`colorBar_and_normaliz` and `colored_line` live in
`euskera.visualization.plot_tools`.

Background profile plots are part of the same canonical namespace:
`plotUsingPerf`, `plotUsingDiscSol`, `plotUsingSol` and `plotPerf` are
available from `euskera.visualization` (and from the package root). Shared
Matplotlib defaults and the `get_colors` palette live in
`euskera.visualization.configuration`.

Run simulations into a dedicated directory, then pass that directory to the
existing notebook or plotting helper. Representative figures and videos are
available under [`galleries/`](../galleries/), while sample outputs are in
[`runs/`](../runs/).

For frequency and oscillation analysis, see
[`soliton_frequency.ipynb`](../notebooks/analysis/soliton_frequency.ipynb).
The [API guide](api.md) lists diagnostic and frequency helpers.

## Output by variable, geometry, and time

See [selective output](selective-output.md) for `SaveRule`, `All`, `Last`, `TimeRange`, `Final`, independent diagnostics, all three planes and axes, and reading actual coordinates.

## Angular and temporal averages

See [angular and temporal density averages](radial-averages.md) for
`angular_average`, `temporal_average`, their numerical implementation, and
examples using full density volumes and physical output times.

## Reference and local runs

See the [dataset inventory](../runs/README.md) for preserved reference data.
The frequency notebook defaults to `runs/local/profile_soliton_n_0_selective/`;
generate it first, or set `EUSKERA_ANALYSIS_OUTPUT` to a compatible classic or
selective run. The general visualization notebook starts with the preserved n=1
reference. Full-volume radial averages are skipped when the requested run lacks
volumes. The [small visualization workflow](../notebooks/workflows/visualize_generated_data.ipynb)
generates its own volumes and is the shortest complete example.

See [common reading and resource planning](output-planning.md) for automatic format
detection, sample selection, physical-time handling and the updated video reader.
