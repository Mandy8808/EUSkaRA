[Documentation home](index.md) · [Temporal evolution](temporal-evolution/index.md)

# Analysing saved simulations

**English** · [Español](es/analysis.md)

The [analysis notebook suite](../notebooks/analysis/README.md) provides five
independent entry points for existing EUSkaRA results. It supports classic and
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

All five notebooks use `euskara.io.analysis.select_run`. Inspect the inventory,
then set either `RUN_INDEX` (zero-based) or `RUN_PATH` in the selection cell.
The following example selects the fourth displayed row.

```python
RUN_INDEX = 3
RUN_PATH = ""
```

For a repeatable selection, set `RUN_INDEX = None` and use a path such as
`RUN_PATH = "runs/profile_proca_radial_n_1"`. Relative paths start at the
project root. Absolute paths can point outside it, even with an empty inventory.
With both defaults (`None` and `""`), the cell reads `EUSKARA_ANALYSIS_OUTPUT`.
An explicit choice overrides the environment. Conflicting, missing or invalid
selections stop the cell before it writes analysis files.

Check the resolved path, grid resolution, box length, configured times, field
component count and available streams before continuing. Older runs can lack
some metadata. The inventory order can change when refreshed. The analysis
records the selected path and settings in `source.json`.

Each stream retains its own physical time array.
Cross-run comparison never equates snapshot identifiers with physical times.
Comparison videos reject incompatible calendars or plane coordinates; they do
not silently interpolate fields. Invalid times are reported as errors.

`euskara.io.analysis.iter_output` selects saved positions before reading each
field. Radial reductions use bounded memory and save reduced NPZ arrays rather
than a second full field history. Plane videos load only strided selected frames.
Derived files go under `runs/analysis`, separately from source simulation data.

## Interpreting absorption and frequencies

`mass_history` uses the absorbed-mass CSV when present. If absorption is enabled
but the ledger is absent, corrected balance is unavailable. For late-only
outputs, the balance is relative to the first saved remaining-plus-absorbed total.
No corrected energy or momentum conservation is claimed for absorbing runs.

<a id="frequency-probes"></a>

## From saved probes to signed frequencies

New NPZ diagnostics use numeric records. For legacy object arrays see [migration](migration.md#numeric-diagnostics).

Set `diagnostics_config=DiagnosticsConfig(Frequency=True)` in `evolve`.
For selective output include `SaveRule("diagnostics", ["Frequency"])` in the
output rules. Each component is sampled at a fixed position chosen from its
initial density maximum. Set `run` to the output directory. Use at least
eight uniformly spaced physical times from this diagnostic.

In the frequency notebook, set `STREAM = "save_energies_Frequency"` to
choose this probe when a line or volume is also available. The notebook uses
the diagnostic automatically when neither complex field output is present.

```python
import numpy as np
from euskara.io import read_output
from euskara.observables.analysis import signal_spectrum

probe = read_output(run, "save_energies_Frequency")
t = probe["time"]
samples = np.asarray(probe["data"]["frequency_samples"])
if samples.ndim == 1:
    samples = samples[:, None]

for j, psi in enumerate(samples.T):
    if not np.any(psi):
        continue
    result = signal_spectrum(t, psi, complex_phase=True)
    print(j, result["peak_omega"], result["phase_omega"], result["phase_residual"])
    density = signal_spectrum(t, np.abs(psi)**2)
    print(j, density["peak_omega"])
```

For $\psi=A e^{-iEt}$, the signed phase estimate is $E=-d\arg\psi/dt$.
For example, $\exp(+0.4it)$ gives $E=-0.4$. The FFT peak is the strongest
sampled bin. Inspect `phase_residual` before interpreting a fitted slope as a
single mode. A low amplitude can make `phase_omega` unavailable (`None`).
Constant density has no oscillatory peak. For real signals only positive
frequencies are searched. `bin_width` and `nyquist` describe sampling.

A constant shift $U_{\rm sim}=U_{\rm ref}+C$ shifts the stationary energy by
$+C$. Subtract $C$ only if the physical model and scale match and the offset
is justified. The [legacy soliton example](../notebooks/analysis/legacy/soliton_frequency.ipynb)
illustrates this check separately from the spectrum. See the [migration notes](migration.md#frequency-analysis).

### Nyquist and sampling

Use the physical spacing $\Delta t$ **between saved samples**. For $N$ uniform
samples, `nyquist` is the angular limit $\pi/\Delta t$ and `bin_width` is
$2\pi/(N\Delta t)$. A longer observation window helps resolve nearby
frequencies. Saving samples more frequently raises the Nyquist limit.

For real data, `signal_spectrum` subtracts the mean, applies a Hann window
and returns frequency indices 1 through $\lfloor N/2\rfloor$. With an even
sample count the last bin is Nyquist and appears once. With an odd count
the last bin lies half a bin below that limit. The `power` values are
squared FFT magnitudes without doubling interior bins.

A density alternating between 3 and 1 every time unit has period 2 and
angular frequency $\pi$.

```python
import numpy as np
from euskara.observables.analysis import signal_spectrum

k = np.arange(64)
density = 2.0 + (-1.0)**k
result = signal_spectrum(k, density)
np.testing.assert_allclose(result["peak_omega"], np.pi)
assert result["omega"].size == 32
print(result["peak_omega"], result["nyquist"])
```

For a complex field, `complex_phase=True` retains the signed spectrum.
Exactly at Nyquist, $e^{+i\pi k}$ and $e^{-i\pi k}$ have identical samples.
The positive endpoint is a reporting convention. Neither the peak nor the
phase slope determines the sign there. If a peak approaches this limit,
repeat with a shorter interval between saved samples to check for aliasing.

## Postprocessing

The [worked notebook](../notebooks/workflows/postprocessing.ipynb) combines
a short evolution with controlled synthetic tests. After running the
[quickstart](quickstart.md), analyse the saved data directly.

```python
import numpy as np
from euskara.observables.postprocessing import core_history, probe_spectra

run = "runs/example"
signal = probe_spectra(run)
h = core_history(run, np.linspace(0., 5., 11), core_radius=1.5)
print(h["mean_core_mass"], h["core_mass_std"], h["relative_core_drift"])
print(signal["components"][0]["phase"]["bin_width"])
```

`probe_spectra` preserves component indices and returns `None` for an inactive
signal. The example's 0.5 time interval is too short to resolve nearby
frequencies. Select `t_start` and `t_end` on long runs and inspect the phase
residual, bin width and Nyquist frequency.

`core_history` requires full density or complex-field volumes. It adds
$\rho\,\Delta V$ for cell centres inside $r<R_c$ and in the surrounding
halo $R_c\le r\le R_{\rm out}$. Choose an interior shell edge as $R_c$.
This halo may include unbound matter. Material beyond the aperture is excluded.
`mean_density` and `density_std` are the trapezoid-weighted temporal mean
and dispersion of each shell. `relative_core_drift` compares the endpoints
with the first mass in the selected window. Vary radii, windows, centres
and resolution before drawing conclusions about stability.

In an explicit linear interval, `fit_growth(t, y, t_start=a, t_end=b)` fits
$\log y$ for a positive envelope. Use `squared=True` for a quadratic norm
$N_J \propto e^{2\Gamma t}$. The results include $\Gamma$ and the log RMS
residual. `mode_sidebands(E, eigenvalues)` returns possible field frequencies
$E\pm|\operatorname{Im}\lambda|$ in a common potential gauge and units.
The density spectrum can contain beat frequencies.

`match_profiles` ranks supplied `RadialProfile` backgrounds by total density
in evolution units up to `r_max`. The relative $L^2$ error uses weights
$r^2\Delta r$. The default keeps the supplied scale. At zero self-interaction
`scale_bounds` enables an approximate common scale fit with
$\psi_s(r)=s^2\psi(sr)$ and $E_s=s^2E$. The match depends on the candidate
library. Particle fractions describe the template. Check individual components
and independently measured frequencies before claiming a multifrequency remnant.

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

See the [legacy archive](../notebooks/analysis/legacy/README.md) for the migrated soliton notebook.
New helpers are checked with analytic phase/density signals and synthetic real
NPZ/HDF5 outputs in `tests/test_analysis_workflow.py`. Research simulations are
not part of these checks.
