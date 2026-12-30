# Running simulations

**English** · [Español](es/simulations.md)

Configure the physical model with dictionary-based `model_parameters`, then
choose numerical evolution and output settings. The four model names are
documented in [architecture](architecture.md) and their parameter shapes are
shown in the [API guide](api.md) and [examples](../notebooks/).

For new runs, explicit typed settings make the three supported configuration
groups clear:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

evolution = EvolutionConfig(gridlength=10, resol=128, tmax=1)
output = OutputConfig(address="runs/my_experiment", save_number=20)
diagnostics = DiagnosticsConfig()
euskara.evolve(model_parameters, evolution_config=evolution,
               output_config=output, diagnostics_config=diagnostics)
```

The legacy mappings `simulation_parameters_update`, `salva_data_update` and
`comp_conserv_update` remain supported. NPZ snapshots and a parameters file
are written under `address` by default; HDF5 is available through the saving
API when `h5py` is installed. Keep run outputs outside tracked source
directories and record the parameter file with results.

For reproducibility, keep the notebook, configuration and package version
together. See [workflows](workflows.md) and [visualisation](visualization.md).

<a id="campaign-labels"></a>

## Naming a simulation

The [simulation notebooks](../notebooks/simulations/README.md) use
`runs/simulations/<family>/<experiment>/<case>/`. For example, `proca_radial/n1`
identifies the first radial excitation. Add an optional variant to compare
resolutions or boundary conditions. Here `L80_R180` denotes a box of length
80 and 180 points per axis. The evolution configuration sets those values.

```python
from pathlib import Path
from euskara.io import OutputConfig

base = Path("runs/simulations/vector")
labels = dict(experiment="proca_radial", case="n1", nodes=[1], variant="L80_R180")
target = base / labels["experiment"] / labels["case"] / labels["variant"]
output = OutputConfig(address=str(target), save_number=20, campaign=labels)
```

The `campaign` dictionary is optional. When supplied it requires `experiment`
and `case`. Use letters A–Z or a–z and digits, with dots, underscores or
hyphens after the first character. The optional `variant` follows the same
rule. Only `address` determines the destination. The templates use
`EUSKARA_SIMULATION_OUTPUT` to override the family directory. Choose an
empty directory for every run.

`nodes` is an optional sequence of nonnegative integers. Use `[1]` for a
single excited radial profile, `[0, 0]` for the radial and linear inputs of
the collision, and `[0, 1, 2]` for the occupied $x,y,z$ profiles in the
three-frequency example. The node count describes a radial state, independent
of its storage index. A custom file at index 0 can contain an excited state.
Omit `nodes` or pass `None` when unknown. Labels are declarations by the caller.
For custom input review the case and counts before evolving.

The writer records `output.campaign` in `run_metadata.json` and `campaign`
in `parameters.txt`. See the [analysis inventory](analysis.md#campaign-inventory)
and the [historical catalogue](../runs/catalog.csv).

## Gravitational boundary and FFT backend

Gravity is periodic by default. To select isolated VGF gravity, use:

```python
evolution = EvolutionConfig(
    gridlength=12, resol=32, tmax=1,
    potential_boundary="isolated",
    potential_solver="vgf",
    potential_backend="auto",
)
```

`auto` uses pyFFTW when installed and NumPy otherwise, including VGF kernel
preparation. An explicit `numpy` selection always uses NumPy; an explicit
`pyfftw` selection requires that optional package. The solver is constructed once
and reused throughout the run. See the [gravity guide and flow diagrams](temporal-evolution/gravity-solvers.md)
for the shared periodic implementation, VGF preparation, plan reuse and memory
requirements. Run metadata records the resolved method and backend.

## Runs with absorption

Enable an absorbing layer through `EvolutionConfig`. The
[absorbing-boundary guide](temporal-evolution/absorbing-boundaries.md#enabling-the-option)
covers the settings and step sequence. Its
[saving guide](temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for)
lists the generated files, CSV columns, sampling times and reading examples.
Fields and diagnostics retain the existing output rules; the additional
`absorption_history.csv` is always written when absorption is enabled, even with
no selected fields or diagnostics. It records remaining and cumulative absorbed
mass in code units. Absorption and gravitational boundaries are independent:
the default is periodic gravity, with isolated VGF available through the settings above.

The optional `absorber_min_width_cells` and `absorber_balance_tolerance` settings
control advisory runtime warnings; they do not change the dynamics. Reflection
and core-change warnings require reference runs and are evaluated in the
[post-run analysis](temporal-evolution/absorbing-boundaries.md#advisory-warnings-and-user-controlled-tolerances).

## Gaussian configurations

Each entry in `gaussian_function` must provide `positions_gaussiana`,
`amplitude`, and `sigma`. Dictionary key order has no effect:

```python
model_parameters = {
    "gaussian_function": [{
        "amplitude": 1.0,
        "sigma": [1.0, 0.8, 1.2],
        "positions_gaussiana": [0.0, 0.0, 0.0],
    }]
}
```

Missing parameters raise `ValueError` instead of silently dropping a Gaussian.
Direct users of `Gaussiana_Model` must supply equally long parameter lists.

## HDF5 diagnostics

Select `OutputConfig(format="hdf5", ...)` to write HDF5 output. When
`save_energies` is enabled, `evolve` passes the enabled diagnostic names to
storage automatically. The consolidated `end_save_energies.hdf5` contains
one group per saved snapshot:

```text
save_energies_0/
    mass_total
    mass_components
    energy
    momentum
    frequency_samples
save_energies_1/
    ...
t
```

Only enabled quantities are present. `Numb_Part` produces `mass_total` and
`mass_components`; `Energ` produces `energy`; `Pi` produces the three-vector
`momentum`. `Frequency` produces complex `frequency_samples`: these are
wavefunction values at the tracked positions, not fitted frequencies.
Each snapshot group records `schema_version=1` and `diagnostic_names` in
calculation order. With all diagnostics disabled, snapshot groups are empty.

The group suffixes and legacy `t` dataset remain save counters. New runs also
save `snapshot_index` (explicit counters) and `time` (physical times in code
units), supplied by the integrator at each completed save step. Use `time`
for analysis instead of reconstructing it from the number of files. Current
runs require `t0=0`; `tmax` is duration, and nonzero `t0` is rejected.
Direct `StoreSolution.save_file` calls may pass `physical_time`; the `time`
dataset is omitted when any timestamp was not supplied, rather than guessed.

Read the named quantities with:

```python
from euskara.io import read_hdf5_diagnostics

snapshots = read_hdf5_diagnostics("runs/my_experiment/end_save_energies.hdf5")
for counter, quantities in snapshots.items():
    print(counter, quantities.get("energy"))
```

The reader returns a dictionary in numerical snapshot order; each value is a
quantity dictionary containing numeric scalars or arrays. It checks the schema
version and does not read legacy unlabelled diagnostic datasets. Standard HDF5
field and grid datasets remain readable with `h5py` as before. The positional return of `Conserv` is unchanged. New NPZ diagnostics use numeric records. For legacy object arrays see [migration](migration.md#numeric-diagnostics).

For direct storage calls, provide names in the exact order of the `Conserv`
output, for example:

```python
from euskara.io import StoreSolution

store = StoreSolution(
    "runs/my_experiment", "save_energies", format="hdf5",
    diagnostic_names=["Numb_Part", "Energ"],
)
# cData must contain [particle_number_result, energy_result] in that order.
store.save_file(cData, ti=0)
store.close_file("end_save_energies")
```

Alternatively, pass `comp_conserv` to `data_Objgenerator`. Diagnostic names are
required for HDF5 diagnostic storage; the writer does not guess them from
array positions or shapes.


## Input validation and run preparation

Both legacy dictionaries and typed configurations are validated after merging,
before output directories or parameter files are created. Initial fields,
potential and enabled initial energy are constructed and checked before output.
Numeric settings must be finite; Gaussian widths, profile spacing and scales
must be positive. Each radial profile must be a finite real one-dimensional
array with at least two samples. Configurations require consistent component
counts, three components for Proca polarization, and `2*ell+1` for ell models.
Unknown output formats, saving flags and diagnostic options are rejected.
Only energy methods 1 and 2 are accepted. A supplied dataclass that was mutated
after construction is revalidated at run start.

## Sampling radial amplitudes

For `soliton`, `proca` and `ell_boson`, each object uses
$s=\sqrt{\alpha}\,|\mathbf{x}-\mathbf{x}_0|$. Both `Plim` and `dr` refer
to this coordinate in evolution units. The cutoff radius in the box is
`Plim/sqrt(alpha)`. Each component uses a uniform table starting at zero.
Choose the radial spacing independently of the Cartesian spacing.

```python
from euskara import EvolutionConfig

cfg = EvolutionConfig(
    Plim=4.0,
    radial_interpolation="linear",
    radial_extrapolation="error",
)
```

- `linear` interpolates the signed amplitude before applying angular factors,
  polarizations and phases. Between samples it uses $(1-w)f_j+w f_{j+1}$, with
  $u=s/\mathrm{dr}$, $j=\lfloor u\rfloor$ and $w=u-j$. At the endpoint it uses the final sample.
- `left` selects $f_j$ for historical lower-bin sampling. Reproducing a campaign
  also requires the original table and spacing.
- `error` requires $(M-1)\,\mathrm{dr}\geq\mathrm{Plim}$ for every table of
  $M$ samples, allowing floating-point roundoff. Validation identifies the
  object and component before grid allocation or output creation.
- `zero` truncates each component beyond its last sample. This can introduce a
  discontinuity. Both methods set the field to zero outside `Plim`.

For example, `dr=0.01` and `Plim=4` require at least 401 values. A table with
101 entries reaches 1. To retain a physical tail, [extend the background](workflows/background-fitting.md)
before sampling. When the cutoff falls between nodes, `RadialProfile.sample`
includes the next node or asks you to adjust `dr` if it lies beyond the source domain.
The initializer preserves the supplied normalization. Check $N(0)$ at fixed
Cartesian spacing with the [worked example](../notebooks/backgrounds/08_radial_initialization.ipynb).
The run records both options in `run_metadata.json`.

## Run provenance and optional profile copies

Every `evolve` run writes `run_metadata.json` alongside `parameters.txt`. It
records a unique run ID, creation time, Python and package versions, FFT backend,
effective model/numerical/output/diagnostic settings, integration step size and
step count. Effective model scales reflect the existing alpha=1 rule when
self-interaction is enabled.

`versions.euskara` records the version of the imported module. Interpret the
Git fields according to where Python loaded EUSkaRA.

- **Source checkout or editable install.** The current commit must track both
  `pyproject.toml` and `euskara/io/provenance.py` at the package root.
  `git.revision` identifies that commit. `git.dirty` reports pending changes
  anywhere in that checkout, including untracked files visible to Git.
- **Installed wheel or source distribution.** A regular installation in
  `site-packages` records `null` in both fields, even when the virtual
  environment is inside the Git repository for your analysis.

An unavailable value is `null`. Only `git.dirty: false` confirms a clean
status. Preserve local changes separately and keep the exact distribution
or source revision with the run. Older metadata can contain the enclosing
repository's commit, so verify that revision before reusing it.

Radial profile descriptors contain SHA-256 hashes computed from dtype, shape
and contiguous array bytes. Hashes identify data but cannot recreate them.
To save the actual arrays as numeric entries in `input_profiles.npz`, use:

```python
output = OutputConfig(address="runs/reproducible", copy_profiles=True)
```

The profile descriptor's `copy_key` identifies its entry in that archive.
Gaussian-only runs have no input radial profiles to copy. Keep the metadata,
profile archive and matching source revision together for reproducibility.
NPZ and HDF5 snapshots both retain `t` and add `snapshot_index` and `time`.

## Output by variable, geometry, and time

See [selective output](selective-output.md) for `SaveRule`, `All`, `Last`, `TimeRange`, `Final`, independent diagnostics, all three planes and axes, and reading actual coordinates.

## Consolidation and disk space

Both NPZ and HDF5 save snapshots first and consolidate them at the end into
one physical archive **per enabled output**, such as `end_save_rho.npz` or
`end_save_rho.hdf5`. Choose when to delete the snapshots:

```python
output = OutputConfig(
    address="runs/my_experiment",
    format="npz",                         # or "hdf5"
    cleanup_policy="after_success",       # default; or "incremental"
    consolidation_batch_size=16,          # positive number of source files
)
```

| Policy | Snapshot deletion | Disk-space tradeoff |
| --- | --- | --- |
| `after_success` (default) | After the complete archive is closed, verified and published | Originals and the complete new archive coexist. |
| `incremental` | After each batch is closed, reopened, verified and recorded | Only pending originals coexist with the growing archive; corruption can lose data whose originals were deleted. |

Incremental cleanup emits a `RuntimeWarning` about this risk. The batch size
counts source files, including grid/time metadata where applicable, not bytes.
Smaller batches release space earlier but require more close/verify/journal
operations. It does not set a fixed disk-space limit.

For one consolidation, let **S** be the original files' total size, **N** the
new archive size, and **A** an existing destination's size (zero if absent).
The default policy peaks near **S + N + A**, plus small journal and filesystem
overheads: about **N** additional free space is needed. Incremental usage is
approximately **pending originals + growing archive + A**; the current batch
remains on disk until verified. Compression means these sizes need not match.
NPZ consolidation uses DEFLATE; this HDF5 path does not enable compression.
Other simulation outputs also occupy disk independently of these quantities.

The new archive is built in a uniquely named `.consolidation-*.partial` file
beside the destination. Publication renames it on the same filesystem, without
another full copy. An existing final archive is kept until replacement. Content
checksums are compared after copying, and the whole archive is verified before
publication. Verification adds reads, not another complete on-disk copy.

The same settings work in legacy `salva_data_update` dictionaries, in
`StoreSolution(..., cleanup_policy=..., consolidation_batch_size=...)`, and in
`JoinFilesInOneZip` / `JoinFilesInOneHDF5` from `euskara.io.save_data`.

### Retrying an interrupted consolidation

On failure, retain the remaining snapshots, the hidden partial archive, and
`<destination>.consolidation.json`. The journal records the original source
list, verified batches and content checksums. Retry `close_file` using the
same destination and cleanup policy; do not rerun the simulation or rewrite
snapshots. A new store can resume without losing the saved physical times:

```python
from euskara.io import StoreSolution

store = StoreSolution(
    "runs/my_experiment", "save_rho", format="npz",  # or "hdf5"
    cleanup_policy="incremental",                  # match the failed attempt
)
store.close_file("end_save_rho")
```

For the low-level functions, pass the original list/pattern, or `[]` when a
journal exists, and the same output path and policy. Recovery verifies completed
data, avoids duplicate members, and can finish interrupted cleanup after
publication. Changed sources are not deleted. After success, the journal and
partial name disappear, leaving the final archive.

Recovery requires a readable partial archive. A kill or power failure during
an active ZIP/HDF5 write may corrupt it; the journal is not a backup and cannot
repair this. A failed recovery stops without deleting further originals. With
`after_success`, a failure before publication leaves all originals available
for a fresh consolidation. With `incremental`, previously deleted originals
may be unrecoverable. Files and journals are synchronized before cleanup, with
directory synchronization on POSIX, but storage/filesystem durability still
applies. Use a single writer per output and do not modify sources during
consolidation. These policies protect consolidation, not snapshot writes during
the simulation itself.


## Resource planning and common readers

See [output planning](output-planning.md) for `estimate_resources`, configurable
output/RAM budgets, protection of existing results, and a common reader for
classic/selective NPZ and HDF5 output.

## Ell-boson scope

`solvers.ell_boson` computes a [free scalar background](workflows/background-fitting.md#ell-boson-backgrounds)
for integer $\ell\ge0$. Call `profile.to_ell_boson(dr, cutoff)` on the physical
profile. The 3D initializer applies normalized harmonics ordered from
$m=-\ell$ to $\ell$. Set `field_components=2*ell+1`, `Plim=cutoff` and
`lambda_value=0.`. For $\ell=2$ all five components share one radial profile.

For [spectra by parity](spectral-stability/index.md#ell-boson-spectrum),
pass the radial background to `spectral.ell_boson_spectrum`. Total angular
momentum $J$ and orbital channels $L$ describe the perturbation. The index
$m$ labels the background components on the 3D grid.
