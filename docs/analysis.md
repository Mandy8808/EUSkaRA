[Documentation home](index.md) · [Temporal evolution](temporal-evolution/index.md)

# Analysing saved simulations

**English** · [Español](es/analysis.md)

The [analysis notebook suite](../notebooks/analysis/README.md) provides six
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
   See [scientific videos](visualization.md#scientific-videos) for rotating
   volumes, optional field arrows and the transition between 2D and 3D.
6. [Remnant characterization](../notebooks/analysis/06_remnant_characterization.ipynb)
   measures the core and halo, compares windows and tests equilibrium candidates.

<a id="campaign-inventory"></a>

## Finding a campaign

From the repository root, this example lists the first radial excitation
at all available resolutions. The original row numbers remain valid for
`select_run` within the same inventory.

```python
from euskara.io.analysis import discover_runs

inventory = discover_runs("runs")
for i, row in enumerate(inventory):
    if row.get("experiment") == "proca_radial" and row.get("nodes") == [1]:
        print(i, row["gridlength"], row["resolution"], row["duration"], row["path"])
```

Each record includes the path, experiment, case, variant, model, polarization,
$\ell$, nodes, box length, grid points per axis and configured duration.
The model is the initializer. The Cartesian multifrequency example uses
`soliton` with a vector rotation law. Its experiment label distinguishes
it from a scalar soliton. A dash in the notebook represents unavailable or
inapplicable information. Read `status` before selecting a row.

[Campaign labels](simulations.md#campaign-labels) come from `run_metadata.json`
or the legacy text fallback. For the [ten historical runs](../runs/README.md),
`historical=True` requires a matching catalogue directory and parameter-file
digest in `runs/SHA256SUMS`. The historical `two_frequencies` case has unknown
node counts. The new `nx0_ny1_nz2` case has three occupied profiles.
Discovery reads metadata without loading field arrays. Use the
[checksum procedure](../runs/README.md#checksums) to verify downloaded data.

For a historical directory with parameters only, `status` shows `Historical data missing` and the command
to fetch the campaign. Refresh the inventory after downloading it. On a
partial download, `available_outputs` keeps usable streams and excludes
those depending on pointers, including the spatial grid. `select_run`
stops if every stream is pending. `trusted=True` cannot fetch a missing file.

## Selection, time and memory

All six notebooks use `euskara.io.analysis.select_run`. Inspect the inventory,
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

Only the displayed inventory replaces missing values with dashes. Use the
original numeric columns of `table` for filtering and keep their row indices.
All six notebooks use `runs/analysis/<run-name>-<digest>/`, where `digest` is
the first eight hexadecimal characters of the SHA-256 hash of the resolved
run path. Notebook 06 creates a fresh `remnant-.../` subdirectory with its own
`source.json` on each execution of the analysis cell. Previous results,
including older ten-character directories, stay in place.

`euskara.io.analysis.iter_output` selects saved positions before reading each
field. Radial reductions process one volume at a time. Plane videos load
only selected frames. Comparison videos require compatible physical times
and plane coordinates.

## Comparing runs at shared times

In [notebook 04](../notebooks/analysis/04_compare_runs.ipynb), add each run to
`RUNS` under a distinct label. The notebook records the paths in
`comparison_inputs.json`. It finds the latest first time and the earliest
last time across the available mass, energy and momentum histories. Both
`run_comparison.png` and `comparison_mass_balance.png` use this closed interval.
Each curve keeps its own saved samples. The notebook reports missing streams
and stops if the intervals do not overlap or a curve has no sample inside.

For example, with histories covering $[0,8]$ and $[1,7]$, both figures show
$[1,7]$. The first run still uses its saved mass and momentum at $t=0$ as
references. A missing absorption ledger for an absorbing run excludes only
its corrected balance. Other runs keep the same time limits.

`COMPUTE_RADIAL = False` skips the volume reads in notebook 04. After checking
file sizes, set it to `True` to compare runs with `volume_rho` or `volume_psi`.
The mean uses the last 40% of the positive overlap of the **volume** histories.
For volumes covering $[6.25,8]$ and $[5.25,7]$, the overlap is $[6.25,7]$
and the average covers $[6.7,7]$. The radial average uses the trapezoidal rule
in physical time. If an endpoint falls between samples, `temporal_average`
interpolates the profile linearly there. The diagnostic curves keep their
native times. Check `start` and `end` in `compared_radial_profiles.csv` and
assess transients before interpreting the mean.

## Interpreting absorption and frequencies

`mass_history` uses the absorbed-mass CSV when present. If absorption is enabled
but the ledger is absent, corrected balance is unavailable. Without absorption
the balance uses the remaining mass alone. Even for late-only outputs, the
balance measures the change in remaining plus absorbed mass since the first
saved sample, divided by the remaining mass at that sample. This correction
does not establish energy or momentum conservation in absorbing runs.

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
from euskara.postprocessing import signal_spectrum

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
is justified. The [legacy soliton example](../notebooks/analysis/legacy/README.md)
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
from euskara.postprocessing import signal_spectrum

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

### Multiple peaks and a density spectrogram

In [03_frequency_analysis.ipynb](../notebooks/analysis/03_frequency_analysis.ipynb)
choose a component, a fixed probe and a uniformly sampled interval. The
notebook ranks up to five interior peaks of each spectrum in
`frequency_peaks.csv`. The initial prominence threshold is $10^{-3}$ of
the maximum power and the minimum separation is two bins. Inspect endpoints
in the full spectrum. Changing either setting or the time window can change
the list. A secondary peak can arise from spectral leakage.

For a varying density and at least 32 samples the notebook also saves
`density_spectrogram.png` and `density_spectrogram.npz` with physical window
centres, angular frequencies and linear power. The STFT uses complete Hann
windows of $L=\min(256,\lfloor N/2\rfloor)$ samples, about 75% overlap
and local mean removal. The spacing is $2\pi/(L\Delta t)$. Shorter windows
improve time localization at the cost of frequency resolution.

For two carriers at $\omega_1$ and $\omega_2$ in one field, look for a
beat at $|\omega_1-\omega_2|$ in that component's density. A saved probe
can sit at a different location for each field. Sum component densities
only at a common position.

## Postprocessing

Use `euskara.postprocessing` to analyse a saved evolution. For older notebooks,
see the [import changes](migration.md#saved-run-imports).

The [worked notebook](../notebooks/workflows/postprocessing.ipynb) combines
a short evolution with controlled synthetic tests. After running the
[quickstart](quickstart.md), analyse the saved data directly.

```python
import numpy as np
from euskara.postprocessing import core_history, probe_spectra, radial_profiles

run = "runs/example"
signal = probe_spectra(run)
profiles = radial_profiles(run, np.linspace(0., 5., 11))
h = core_history(profiles, core_radius=1.5)
print(profiles["fraction_radii"][-1])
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
This halo may include unbound matter. The exterior is reported separately.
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

## Remnant characterization

The [controlled example](../notebooks/workflows/remnant_characterization.ipynb)
generates its own data. The [saved-run notebook](../notebooks/analysis/06_remnant_characterization.ipynb)
reads an existing campaign. The example below assumes `run` covers both endpoints
and has several volumes per window. Choose a new report directory for each run.

```python
from euskara.postprocessing import characterize_remnant, remnant_candidates, stability_report

models = remnant_candidates(multifrequency_fractions=(.2, .4, .6))
result = characterize_remnant(
    run, t_start=3000., t_end=4000., components=True,
    core_method="profile_fit", candidates=models, tolerance=.10,
    output_dir="reports/late_remnant",
)
print(result["notes"])
for row in result["comparison"]:
    print(row["name"], row["density_error"], row["agreement_radius"])
core = result["core"]
if core is not None:
    print(core["core_radius"], core["mean_core_mass"])
    check = stability_report(core, windows=[(3000., 3500.), (3500., 4000.)])
    for w in check["windows"]:
        print(w["interval"], w["statistics"]["core_mass"])
```

`characterize_remnant` returns `profiles`, `core`, `halo`, `stability`, `frequencies`,
`equilibrium`, the ranked `comparison` and explanatory `notes`. With `output_dir`
it writes a summary, available CSV tables and `remnant.png`. Existing report
files are protected. For an in-memory figure call
`euskara.visualization.postprocessing.plot_remnant(result)`. With `components=True`
the code reads full complex volumes when available. Choose `components=False`
for total density and `use_potential=False` to skip potential volumes.
The default outer sphere fits inside the grid at a fixed centre. Tracked
centres start with a quarter of the shortest grid span. Supply smaller
`edges` if the motion would carry the sphere outside the grid.

### The core and the surrounding material

Choose `core_method` in the workflow or `method` in `core_history`. Each
method fixes one radius for the entire interval, keeping changes in the
aperture from masquerading as particle transport.

| Method | Selection |
| --- | --- |
| `fixed` | Set `core_radius` to an interior shell edge. This remains the default in `core_history`. |
| `half_density` | Interpolate the first outward half-maximum crossing beyond the peak of the mean density and choose the nearest interior edge. This also handles a hollow radial core. |
| `mass_fraction` | First interior edge enclosing at least `mass_fraction` (default 0.5) of the mean number inside the outer sphere. |
| `profile_fit` | Use the contiguous agreement radius of the best density fit. This is the workflow default. |

`core_mass`, `halo_mass` and `exterior_mass` are particle numbers. Their sum
is `box_mass`. The halo is geometric and can include escaping particles.
`core_component_fraction` divides each component's core number by the core
total. `core_fraction` and `halo_fraction` use the whole box. The outermost
Cartesian cell layer gives `boundary_mass_fraction`, which overlaps these regions.
`core_position` is the selected centre. `central_density` averages the nearest
cells, while `peak_radius` measures the distance to the box maximum.
`core_rms_radius` uses the actual cell distances inside the aperture.
Undefined fractions are NaN.

### Time windows

`stability_report` uses trapezoidal weights in physical time. For each
window it measures the relative change of the angularly averaged density,

$$
\delta_{\rm core}(t)=
\left[\frac{\sum_{j\in C}c_j(t)[n_j(t)-\langle n_j\rangle_t]^2}
{\sum_{j\in C}c_j(t)\langle n_j\rangle_t^2}\right]^{1/2}.
$$

Here $C$ includes core shells populated throughout the window and $c_j$
counts their cells. The top-level curve uses the full interval. Each window
also returns means, standard deviations, fractional scatter, endpoint drift,
least-squares trends and peak-to-peak amplitudes. The changing size is the RMS
radius. At least eight uniform samples and a detrended peak at or above the
second FFT bin below Nyquist are required for an angular frequency.

The optional `relaxation_rate` measures the envelope of one oscillating
observable. A constant amplitude can produce an apparent decay if a straight
line fitted over a partial cycle changes the heights of the positive peaks.
To remove this bias, interpolate between the two neighbouring minima at each
maximum and between the two neighbouring maxima at each minimum. Half the
absolute difference from this local baseline estimates the amplitude.

The estimator uses these checks.

- Require at least eight samples per estimated period, alternating extrema
  with prominence at least 5% of the detrended range and same-kind spacings
  within 25% of the period. Refine the extrema by quadratic interpolation.
- Discard unbracketed endpoints. Require at least four interior maxima and
  four interior minima. Fit $\log A$ against time separately on each side.
  Each fit must span more than 0.01 in log amplitude and have $R^2\geq0.9$.
- Both slopes must have the same sign and differ by at most 25% of the larger
  absolute slope. The rate is minus their mean in inverse simulation time.
  Positive values indicate decay and negative values indicate growth.

`relaxation_extrema` counts the interior extrema used and `relaxation_r2`
gives the lower of the two coefficients of determination. Both fits use
shared samples. Their agreement is a consistency check. `None` means that the
rate was unresolved. It cannot establish a zero rate or dynamical stability.

### Core validation

The [reproducible check](../notebooks/workflows/core_stability.ipynb)
generates a perturbed ground state and compares four apertures on all
25 saved density volumes of a short $40^3$ evolution. It checks the core,
halo, exterior and RMS size against direct Cartesian sums. The following
values illustrate the dependence on aperture in the interval $0\leq t\leq6$,
with outer radius 8. Scatter is the time-weighted standard deviation divided
by the mean of $N_c$. Drift is $(N_c(t_f)-N_c(t_i))/N_c(t_i)$.

| Method | $R_c$ | $\langle N_c\rangle$ | Scatter | Drift |
| --- | ---: | ---: | ---: | ---: |
| `fixed` | 3.0 | 2.33027 | 0.144 % | +0.469 % |
| `half_density` | 1.0 | 0.47865 | 0.785 % | +1.980 % |
| `mass_fraction` (50 %) | 1.5 | 1.26530 | 0.554 % | +1.498 % |
| `profile_fit` (5 %) | 2.5 | 2.14150 | 0.243 % | +0.777 % |

For the same data a 10% tolerance gives agreement to the outermost edge.
This only bounds the extent of the match from below. Neither radius defines
a gravitational binding criterion. Compare $N_c$, the RMS size, the central
and peak densities and $\delta_{\rm core}$ together. Hold the chosen aperture
fixed as the time window changes.

The notebook also tests 288 synthetic signals with a linear baseline, 16
phases, six sampling cadences and rates $0,\pm0.025$. All 96 constant
amplitudes returned an unresolved rate. The other 192 estimates had the
correct sign and absolute errors below $10^{-4}$. This benchmark covers
isolated oscillations. Beating, multiple objects and an evolving period
can make a single exponential misleading.

The [saved-run notebook](../notebooks/analysis/06_remnant_characterization.ipynb)
records all methods in `aperture_windows.csv`, including unavailable or
censored radii. It reuses the same profiles for the full interval and its
two halves. The halves share the midpoint. A change of sign in endpoint
drift is a reason to inspect the time series before drawing conclusions.

### Identifying the remnant

`identify_remnant(profiles, candidates=models)` compares the mean density
to ground ($n=0$), excited linear ($n=1$), radial ($\gamma=1,n=0$) and
multifrequency ($n_x,n_y=0,1$) backgrounds. The default multifrequency
reference has $N_y/N=0.6$. `remnant_candidates` solves additional fractions
by continuation at $N=43.5$ in background units. A finite scan only ranks
the supplied choices. You can also pass a mapping of names to `RadialProfile`
objects. For nonzero self-interaction supply matched profiles at fixed scale.
Use `candidates=False` with a geometric aperture to skip fitting.

#### Refine the fraction and inspect the evidence

Set `refine_fractions` on `identify_remnant` or `characterize_remnant` with
the default backgrounds. This replaces the fixed 0.6 template. For an
explicit library or a fixed grid use `candidates` alone. Choose at least
two increasing fractions strictly between zero and one.

```python
from euskara.postprocessing import characterize_remnant

report = characterize_remnant(
    run, components=True, use_potential=True,
    refine_fractions=(.2, .3, .4, .5), fraction_tol=.001,
    output_dir="reports/refined_remnant",
)
eq = report["equilibrium"]
if eq is not None:
    print(eq["name"], eq["configuration"], eq["identification"], eq["checks"])
    search = eq["fraction_search"]
    print(search["fraction"], search["at_boundary"])
    print(eq["component_indices"], eq["component_fractions"], eq["component_errors"])
    print(eq["frequency_error"], eq["relative_frequency_error"])
```

Each trial solves the $(0,1)$ equilibrium and refits the radial scale to the
same total density. The search brackets the best coarse sample with its
neighbours and minimizes the error within that interval. Coarse samples,
including the endpoints, remain eligible. Only the best multifrequency
trial competes with the other families. See `fraction_scan.csv` for all
trials. If `at_boundary` is true, check a wider range. Vary the starting
grid to test for other minima. The numerical tolerance `fraction_tol`
does not measure physical uncertainty.

The [controlled Fig. 6 example](../notebooks/workflows/remnant_characterization.ipynb)
uses a sampled equilibrium. In solver order the fraction belongs to the
excited component. With `component_indices=[1,0]`, the saved channels
$(x,y)$ have nodes $(1,0)$ and the fitted $N_y/N$ equals $1-f$.
The input $f=0.35$ is absent from the coarse grid. Using the same Cartesian
data, 14 and 42 shells give approximately 0.658 and 0.651 for the saved
$y$ fraction. This comparison tests radial averaging. It leaves the spatial
resolution of the evolution unchanged.

#### Read the identification report

`name` gives the density winner. `configuration` retains a provisional
candidate when density agrees and no check contradicts it. Inspect
`identification` and the individual `checks` in memory or in `summary.csv`.

| Identification | Interpretation |
| --- | --- |
| `density_only` | Density agrees. Independent component and shifted-energy checks are unavailable. |
| `partial` | Some independent checks are available. At least one remains incomplete. |
| `supported` | Density, assigned component profiles and resolved signed carriers agree with the shifted model. |
| `conflict` | A component or frequency check contradicts the fit. |
| `unresolved` | Density fails the global or contiguous agreement test without a separate conflict. |

These labels summarize diagnostics. They give no probability of a unique
identification. The component check uses the joint relative error for
rejection. Full support also requires each matched component within
`tolerance`, a common potential over the model comparison grid and a
measured carrier for every active amplitude. Distinct carriers must be
separated by more than two FFT bins. A single radial amplitude shared
by several saved fields has no unique channel assignment.

`equilibrium.csv` links model components to saved channels and gives
`component_relative_l2`, normalized by the observed component norm.
`energy_comparison.csv` gives the signed residual and
`relative_frequency_error` $=|\omega-E_{\rm shifted}|/|E_{\rm shifted}|$.
Multiply by 100 for a percentage. A zero denominator leaves the relative
error undefined. Signed frequencies supplied without FFT bin widths allow
residuals but cannot establish spectral agreement.

#### Density and energy matching

At zero coupling the fit uses $f_s(r)=s^2 f(sr)$, $N_s=sN$ and $E_s=s^2E$.
Default bounds span half to twice the fourth root of the peak-density ratio,
limited by model support. Set `scale_bounds=(1., 1.)` to disable rescaling.
The fit samples each model at the mean cell radius per populated shell up to
`r_max`. It ranks the relative $L^2$ error weighted by mean cell counts.
Refine the radial grid to assess the shell approximation.

The agreement interval starts with the innermost resolved shell. It ends
before the first shell where $|n_j-n_j^{\rm eq}|/\max(n_j,0.01n_{\max})$ exceeds
`tolerance`, which defaults to 0.10. At least three shells including the
peak must agree. `radius_censored=True` marks a lower bound at the last
tested shell. If it fills the aperture, the last surface belongs to the core.
Without a resolved radius, the workflow leaves `core`, `halo` and `stability`
as `None`. A local agreement radius may exist even when the global fit fails.

The leading entry always describes the best tested template. Its nodes,
central amplitudes, derivatives, numbers and energies are model quantities.
`configuration` is a provisional candidate. It requires global and local
density agreement. The code checks component profiles by a minimum-error
permutation in the saved basis. It flags excessive component error and
conflicts exceeding two FFT bins with a single carrier or shifted energies.
A basis rotation can mix the components.

**What do three channels represent?** With `components=True`, `radial_profiles`
and `characterize_remnant` read the saved `field_representation` and check
the model declaration. A fit named `"radial"` describes a density template.
The polarization test uses the complex vector field independently.

| Field in `volume_psi` | `field_representation` in the report | Polarization test |
| --- | --- | --- |
| Proca or a declared Cartesian vector | `"vector"` | Linear and radial projections |
| Scalar fields, including `ell_boson` with $\ell=1$ | `"scalar"` | Skipped |
| Triplet without a known rotation law | `"unknown"` | Skipped with a note |
| Total density only or `components=False` | `None` | Unavailable |

In the [worked example](../notebooks/workflows/remnant_characterization.ipynb),
a radial Proca field and an $\ell=1$ multiplet have the same initial density.
Both retain component profiles and probes. The scalar result has
`polarization=None` and `polarization_metrics={}`. For a Cartesian vector,
`polarization_metrics` measures the radial projection share away from the
origin and the largest eigenvalue of the normalized real field correlation
matrix. A unique share of at least 0.95 gives the corresponding radial or
linear label. The density alone leaves `polarization` undetermined.

For an older archive with an undeclared triplet, specify the basis only if
known. Use `field_representation="scalar"` for independent scalar fields or
`field_representation="vector"` for Cartesian amplitudes. Conflicts with the
saved model or rotation law raise an error. Recompute reductions that lack
the representation from `volume_psi` to measure polarization. The exported
`summary.csv` records the representation.

The signed convention is $\psi_a\propto e^{-iE_at}$. The workflow tries the
saved `Frequency` probes first, then fixed initial peak positions from
`volume_psi`. It excludes DC and Nyquist from signed comparisons. A missing
channel or irregular sampling can preclude a measurement. Inspect
`phase_omega`, `phase_residual` and `bin_width`. Legacy object archives
require explicit `trusted=True` after verification.

For the same time interval, `potential_offset` evaluates the common shift

$$
\Delta U=\frac{\sum_{\mathbf{x}} n_{\rm eq}(\mathbf{x})
[\langle U_{\rm num}(\mathbf{x})\rangle_t-U_{\rm eq}(\mathbf{x})]}
{\sum_{\mathbf{x}} n_{\rm eq}(\mathbf{x})},
\qquad E_a^{\rm shifted}=E_a^{\rm eq}+\Delta U.
$$

The mean uses trapezoids and the shared Cartesian cells in the remnant
frame, with linear translations and no periodic wrapping. `potential_truncated`
flags finite template support. A final snapshot alone cannot give this mean.
Without coverage the shifted energies and frequency errors are `None`.
`frequency_error` is measured minus shifted in matched order. Apply this
constant once to the carrier energies. The perturbation eigenvalues are
unchanged. When available, `energy_comparison.csv` links model components
to saved channel indices and keeps missing shifts and differences blank.

## Centres and averaging

The [profile guide](radial-averages.md#saved-run-profiles) covers
`center="com"` and `components=True`. Pass a `radial_profiles` result to
`core_history` at several radii without reading the volumes again. For a
lighter reduction with only profiles and counts, use `radial_history`.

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
