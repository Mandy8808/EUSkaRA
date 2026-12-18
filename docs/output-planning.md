# Plan output and read the correct run

**English** · [Español](es/output-planning.md)

## Preview resources before starting

```python
from euskara import EvolutionConfig, OutputConfig, SaveRule, Last, estimate_resources

evolution = EvolutionConfig(resol=64, gridlength=16, tmax=1)
output = OutputConfig(
    address="runs/local/my_experiment",
    save_number=100,
    rules=[
        SaveRule("plane", ["rho"], ["xy"]),
        SaveRule("line", ["rho"], ["x"]),
        SaveRule("volume", ["rho"], selection=Last(8)),
        SaveRule("diagnostics", ["Numb_Part", "Energ"]),
    ],
    max_output_bytes=2 * 1024**3,
    max_memory_bytes=None,
)
plan = estimate_resources(evolution, output, field_components=1)
print(plan)
print(plan.streams["volume_rho"])
```

This preview creates no directories and allocates no simulation grids. It accepts
configuration mappings or typed objects. Supply the same diagnostics and component
count as the simulation. Overlapping rules count each stream/sample once.

The estimate assumes float64 density/potential and complex128 fields. Disk counts
include per-snapshot overhead, metadata and a conservative allowance for originals
and consolidated archives to coexist: 2.2 times the estimated output. This also
applies to incremental cleanup, so the check can intentionally overestimate its
peak. Compression and filesystem allocation can change actual storage.

Working-memory estimates include field and FFT work arrays. They **are not a
measurement or a guaranteed upper bound on process RAM**: FFT plans, Python and
model-specific allocations can add more. Pass `profile_bytes` when previewing
input profile arrays; `evolve` counts these automatically. Leave RAM headroom.

For isolated VGF gravity, the estimate includes kernel preparation on a (4N)³
grid as well as reusable (2N)³ convolution arrays. The temporary 4N FFTW plan
and arrays are released after preparation, but their peak allocation still
matters for `max_memory_bytes`. Here N is `resol`, the point count per side.
See the [VGF memory and lifecycle guide](temporal-evolution/gravity-solvers.md#memory-planning).

When absorption is enabled, the planner also includes the rate, damping factor,
loss weights, a real temporary array and component accumulators. The mandatory
CSV is listed under `plan.streams["absorption_history"]`, regardless of field
selection. See the [absorption output contract](temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for)
for its contents and cadence.

## Limits and existing results

Before building the model's 3D arrays, `evolve` prints the estimate and checks:

- `max_output_bytes`: defaults to **2 GiB**. Reduce saved variables/samples or
  explicitly increase this positive byte budget. `None` disables this limit.
- `max_memory_bytes`: optional positive limit on estimated working arrays.
- Free space on the destination filesystem, including consolidation scratch space.
- The output path: it must be absent or an empty directory, not a symlink.

A failed preflight does not create the run directory or change existing files.
After initial-field validation, the writer reserves the destination with an
exclusive `.euskara-running` marker. A second simulation cannot use it concurrently.
Normal completion or a Python exception removes the marker; partial results from
a failed run remain for inspection. An abrupt process termination can leave the
marker behind. Always choose a new directory for another simulation.

There is no overwrite switch or simulation-resume mode. Low-level `StoreSolution`
consolidation recovery remains available as described in [simulations](simulations.md).
The new protections apply to `evolve`; low-level writers remain explicit APIs.

## Research notebook defaults

The research notebooks preview the effective configuration before evolving. When
selective output is enabled, they keep plane/line rules but default to only the
last **eight density volumes**. Set `VOLUME_SAMPLES=0` to omit volumes;
`VOLUME_VARIABLES` explicitly opts into full psi/phi fields. `MAX_OUTPUT_GIB` and
`MAX_MEMORY_GIB` control the budgets. Classical mode still honors `data_save`.

They analyze `effective_output.address`, including `_selective` when used. Changing
the experiment name or profile index no longer leaves a second hard-coded analysis
path behind. A rerun into the same directory is rejected; change `name_save` first.
Missing optional fields cause the relevant plots/videos to be skipped. Radial
averages require at least two density volumes with physical times.

## One reader for both output styles and formats

```python
from euskara.io import available_outputs, read_output, read_run_parameters, align_outputs

address = "runs/local/my_experiment"
print(read_run_parameters(address))
print(available_outputs(address))  # Metadata only; no field payloads loaded.

rho = read_output(address, "plane_xy_rho", last=2)
print(rho["coordinates"], rho["snapshot_index"], rho["time"], rho["time_source"])
energy = read_output(address, "save_energies_Energ")
print(energy["data"]["energy"])
```

`read_output` detects classic or selective NPZ/HDF5 output. Canonical names such
as `volume_rho`, `plane_xy_psi` and `line_x_phi` work in both styles. Old field names
such as `save_line_rho` remain aliases for x lines (and `save_plane_rho` for xy
planes). Classic output has no other orientations. A selective manifest is
authoritative: a missing selective stream never silently falls back to stale
classic files. Ambiguous classic NPZ/HDF5 duplicates are rejected.

`last=N` or `samples=slice(...)` selects samples before loading their payloads.
Discovery and reading a plane do not load saved full volumes. Diagnostics return
named numeric arrays (`mass_total`, `mass_components`, `energy`, `momentum`,
`frequency_samples`). Classic NPZ diagnostics need the enabled diagnostic names
from the original metadata and retain their historical pickle encoding; read
only trusted files. Field arrays do not enable pickle.

Stored physical times take precedence. For old classic files only, times can be
reconstructed from snapshot indices and the original `tmax/save_number` calendar;
`time_source` is then `reconstructed_legacy`. Without sufficient information,
`time` stays empty instead of inventing a cadence. Selective times are never
reconstructed from that uniform rule. `align_outputs` intersects saved indices
and rejects inconsistent known times; it does not interpolate.

`Visualization.video` uses this same reader for classic/selective NPZ and HDF5.
Use stream names matching the requested `coord` axes. Streams are aligned by their
saved indices before animation; FFmpeg is still only needed for video export.
