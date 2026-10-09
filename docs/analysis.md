[Documentation home](index.md) · [Temporal evolution](temporal-evolution/index.md)

# Analysing saved simulations

**English** · [Español](es/analysis.md)

The [analysis notebook suite](../notebooks/analysis/README.md) provides five
independent entry points for existing Euskera results. It supports classic and
selective NPZ/HDF5 through common readers. It does not launch evolution.

1. [Inspect a run](../notebooks/analysis/01_inspect_run.ipynb): discover metadata,
   select a path, inspect available streams and view mass, energy and momentum.
2. [Radial profiles](../notebooks/analysis/02_radial_profiles.ipynb): reduce one
   volume at a time, record centres and shell counts, and compare late time windows.
3. [Frequency](../notebooks/analysis/03_frequency_analysis.ipynb): inspect a fixed
   complex-field probe, select a time interval and distinguish phase rotation
   from density oscillations.
4. [Compare runs](../notebooks/analysis/04_compare_runs.ipynb): compare native
   time curves over shared physical coverage and optionally matched radial means.
5. [Spatial views and videos](../notebooks/analysis/05_visualization_and_videos.ipynb):
   view slices and true projections, and explicitly enable video exports.

## Selection, time and memory

The metadata inventory is lightweight; selection is explicit. Relative paths
resolve from the repository root. Each stream retains its own physical time array.
Cross-run comparison never equates snapshot identifiers with physical times.
Comparison videos reject incompatible calendars or plane coordinates; they do
not silently interpolate fields. Invalid times are reported as errors.

`euskera.io.analysis.iter_output` selects saved positions before reading each
field. Radial reductions use bounded memory and save reduced NPZ arrays rather
than a second full field history. Plane videos load only strided selected frames.
Derived files go under `runs/analysis`, separately from source simulation data.

## Interpreting absorption and frequencies

`mass_history` uses the absorbed-mass CSV when present. If absorption is enabled
but the ledger is absent, corrected balance is unavailable. For late-only
outputs, the balance is relative to the first saved remaining-plus-absorbed total.
No corrected energy or momentum conservation is claimed for absorbing runs.

`signal_spectrum` uses a Hann window and the explicit phase convention
`psi = A exp(-i omega t)`. It rejects irregular FFT sampling, does not infer a
frequency from constant density, and withholds phase slopes near field zeros.
Its bin spacing and Nyquist limit describe sampling, not statistical error bars.
A spatially constant potential shift affects phase frequency; automatic fitting
of offsets from potential minima is intentionally not part of the new workflow.
Comparison with a stationary background requires a separately justified model,
scaling and potential convention.

## Centres and averaging

See [radial averaging](radial-averages.md) for equations and discretization.
Fixed-centre and density-peak-following modes are explicit; peak following can
jump between merging objects. Centres and counts are exported with profiles.
Complete shells are required; there is no implicit periodic recentering.
Time means use physical-time trapezoidal integration and user-selected windows.

## Related workflows and validation

The [six-soliton absorber study](../notebooks/absorbing_boundary_study/README.md)
adds experiment-specific inward/outward currents, local continuity and synchronized
three-run views. The [absorbing guide](temporal-evolution/absorbing-boundaries.md)
defines the exact mass ledger; [output planning](output-planning.md) describes
which fields to save before running a simulation.

The old notebooks are preserved in [legacy](../notebooks/analysis/legacy/README.md).
New helpers are checked with analytic phase/density signals and synthetic real
NPZ/HDF5 outputs in `tests/test_analysis_workflow.py`. Research simulations are
not part of these checks.
