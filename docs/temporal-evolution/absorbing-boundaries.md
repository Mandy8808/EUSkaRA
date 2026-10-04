[Temporal evolution](index.md) · [Simulation workflow](../workflows/simulation.md) · [Documentation home](../index.md)

# Absorbing boundaries

An absorbing layer gradually removes outgoing field near the edges of the box.
This reduces the wave that crosses a periodic boundary and returns through the
opposite face. The option is implemented and disabled by default.

The main change is simple: **absorption is part of every evolution step; saving
only records the resulting state.** The original integrator remains available
unchanged. The new integrator completes all its substeps before returning a state
that can be saved.

This page follows the order of operations, then connects each operation to its
module, configuration and output. Blue diagram boxes mark additions or changes
relative to the original evolution. Gravity uses periodic Poisson by default;
the [isolated VGF solver](gravity-solvers.md) is a separate option. Damping
the field alone does not remove gravitational images.

## How the original evolution advances a step

For each component, Euskera evolves

$$
i\partial_t\psi_a=\left[-\frac12\nabla^2+V[\rho]\right]\psi_a,
\qquad \rho=\sum_a|\psi_a|^2,
\qquad V[\rho]=\Phi[\rho]+\frac{\lambda}{2}\rho.
$$

Here $\lambda$ is `lambda_value`. With the default periodic solver, `Upotential`
obtains the self-gravitational potential using

$$
\nabla^2\Phi_{\rm self}=4\pi(\rho-\bar\rho),
\qquad \widehat\Phi_{\rm self}(0)=0,
$$

and adds the prescribed central potential when `cmass != 0`. With
`potential_boundary="isolated"`, the VGF solver instead solves the free-space
problem without subtracting mean density. Both choices use the same adapter;
see the [gravity solver guide](gravity-solvers.md).

The integrator splits a step of duration $h$ into two operations:

| Operation | Action on the field | What needs updating afterwards? |
| --- | --- | --- |
| Potential kick $P_\tau$ | $\psi\leftarrow e^{-i\tau V}\psi$ | Phase changes; density and potential stay the same. |
| Kinetic drift $K_h$ | $\psi\leftarrow\mathcal F^{-1}[e^{-ihk^2/2}\mathcal F\psi]$ | Density changes; recalculate density and potential. |

In execution order, a complete conservative step is

```text
P(h/2) → K(h) → update density and potential → P(h/2)
```

The two potential half-kicks surround one full kinetic drift. Together they
approximate evolution over **one interval h**, not two intervals. A half-kick is
a substep of the numerical composition, not a separate advance of the physical
clock. The recorded time increases by $h$ per iteration.

### Why the original code sometimes applies a full kick

`integrators.pkp.PKP` combines adjacent potential half-kicks. The closing
half-kick of one step and the opening half-kick of the next use the same
potential, because neither changes density:

$$
P_{h/2}[V]P_{h/2}[V]=P_h[V].
$$

The code can therefore leave a closing half-kick pending until the next
iteration. It must complete that kick before saving the field or evaluating
phase-dependent diagnostics.

```mermaid
flowchart TD
    I["Prepare field, density and potential; initial output at t = 0"] --> Q{"Is the closing half-kick already complete?"}
    Q -->|"Yes: initial state or after output"| H["Apply opening half-kick P h/2"]
    Q -->|"No: previous closing kick is pending"| F["Apply full kick P h: previous close + next opening"]
    H --> K["Kinetic drift K h"]
    F --> K
    K --> U["Update density and potential; closing kick is now pending"]
    U --> S{"Any selected output at this step?"}
    S -->|Yes| C["Complete closing half-kick P h/2"]
    C --> O["Evaluate diagnostics and save"]
    S -->|No| N{"More steps?"}
    O --> N
    N -->|Yes| Q
    N -->|No| E["Complete any pending half-kick; finish output"]
```

For example, take three steps and save after the second:

```text
Iteration 1: P0(h/2) → K(h) → update V1              [closing kick pending]
Iteration 2: P1(h)   → K(h) → update V2 → P2(h/2)    [SAVE at t = 2h]
Iteration 3: P2(h/2) → K(h) → update V3 → P3(h/2)    [END at t = 3h]
```

The two occurrences of `P2(h/2)` have different roles: the first closes the
second step before saving; the second opens the third step. Without that output,
they would be a single `P2(h)`.

In the code, `halfstepornot=True` means that the next iteration starts with a
half-kick. It is set initially and after output closes the pending kick. A
candidate output time with no selected fields or diagnostics does not close it.
The final pending kick is completed even if the output rules request no final
snapshot.

## What absorption changes

The absorbing layer adds a nonnegative, time-independent rate $W(\mathbf x)$:

$$
i\partial_t\psi_a=\left[-\frac12\nabla^2+V[\rho]-iW\right]\psi_a.
$$

Its exact substep is

$$
A_\tau\psi_a=e^{-W\tau}\psi_a,
\qquad |\psi_a^{\rm after}|^2=e^{-2W\tau}|\psi_a^{\rm before}|^2.
$$

Unlike a real potential kick, this changes amplitude and density. The removed
mass also stops sourcing the gravitational potential. We therefore update both
density and potential after absorption. The rate $W$ has units of inverse time;
the same rate acts on every field component. The field is never renormalized
after damping.

### Default: half absorption before and after each conservative step

`absorber_scheme="symmetric"` uses

```text
A(h/2) → update density/potential
       → P(h/2) → K(h) → update density/potential → P(h/2)
       → A(h/2) → update density/potential
       → state at t + h, ready for diagnostics and saving
```

If $S_h$ denotes the complete conservative step, this is $A_{h/2}S_hA_{h/2}$.
Splitting the damping into two halves treats the beginning and end of the step
symmetrically. For smooth solutions at fixed spatial resolution, this gives
second-order temporal accuracy. A full damping step placed only after $S_h$
generally gives first-order accuracy because damping and propagation do not
commute.

```mermaid
flowchart TD
    I["State at t: field, density and potential agree"] --> A["ADDED: absorb for h/2 and accumulate lost mass"]
    A --> U["ADDED: update density and potential after damping"]
    U --> P["Potential half-kick P h/2"]
    P --> K["Kinetic drift K h"]
    K --> R["Update density and potential"]
    R --> C["CHANGED: always complete closing half-kick P h/2"]
    C --> B["ADDED: absorb for h/2 and accumulate lost mass"]
    B --> V["ADDED: update density and potential after damping"]
    V --> S["State at t + h: field, density and potential agree"]
    S --> D{"Selected fields or diagnostics due?"}
    D -->|Yes| O["CHANGED: evaluate and save without another kick"]
    D -->|No| L["ADDED: write mass balance when due"]
    O --> L
    L --> N{"More steps?"}
    N -->|Yes| I
    N -->|No| E["Finish output; no pending kick"]
    classDef base fill:#F3F4F6,stroke:#64748B,color:#172C40;
    classDef change fill:#DBEAFE,stroke:#2563EB,stroke-width:2px,color:#172554;
    class I,P,K,R,S,D,N base;
    class A,U,C,B,V,O,L,E change;
```

This implementation deliberately completes every step. It does not combine
kicks across iterations. There are three calls to the potential solver per
symmetric step: after the first absorption, after the drift and after the final
absorption. This makes the density, potential and saved field consistent.

### Alternative: one absorption substep at the end

`absorber_scheme="post_step"` uses

```text
P(h/2) → K(h) → update density/potential → P(h/2)
       → A(h) → update density/potential → state at t + h
```

This follows the placement of the mask in WaveDM.jl's algorithm 1. Euskera also
updates density and potential after the mask so that diagnostics and saved fields
refer to the damped state. This route makes two potential-solver calls per step.
It is provided for comparison; its generally first-order splitting error is
distinct from the choice of spatial profile.

### Why absorption is not applied only when saving

Saving may occur every few steps or only at the end. Applying damping only then
would let outgoing waves propagate, wrap around the box and contribute to gravity
between outputs. Even applying $A_{mh}$ every $m$ steps is generally different
from interleaving damping and propagation at every step.

For a fixed timestep and number of steps, changing the output selection should
not change the dynamics. Both absorbing schemes apply damping every step and
only read the completed state when an output is due. There is **no extra
half-kick or absorption operation triggered by saving** in this route.

## Choosing the spatial profile

The profile determines **where and how strongly** the field is damped. The
temporal scheme determines **when** damping acts within each step. They are
independent configuration choices and share one profile module, `absorber.py`.

Euskera uses a cell-centred cubic box of side $L=\mathtt{gridlength}$:

$$
x_i=-L/2+(i+1/2)\Delta x,\qquad \Delta x=L/N.
$$

The field has shape `(components, N, N, N)` and $W$ has shape `(N, N, N)`.
In both profiles, contributions from the three axes add, so edges and corners
receive contributions from more than one face.

### WaveDM tanh profile

`absorber_profile="wavedm_tanh"` implements equation 22 of WaveDM.jl as a rate:

$$
W=\eta\sum_{u\in\{x,y,z\}}b(u),\qquad
b(u)=2-\tanh\left(\frac{u+L/2}{w}\right)
       +\tanh\left(\frac{u-L/2}{w}\right).
$$

Here `absorber_strength` is $\eta$ (the paper's $\alpha$), and `absorber_width`
is $w=L/N_b$. This width is a **transition scale**. The profile has exponential
tails, so damping is small but not exactly zero in the interior.

The code evaluates the equivalent expression below to avoid subtracting
nearly equal numbers:

```python
def side(u):
    left = np.exp(-2.0 * (u + length / 2.0) / width)
    right = np.exp(-2.0 * (length / 2.0 - u) / width)
    return 2.0 * left / (1.0 + left) + 2.0 * right / (1.0 + right)

rate = strength * (side(x) + side(y) + side(z))
```

No threshold truncates the tails. The continuous tanh function is smooth, but
its periodic extension need not match all derivatives at opposite faces; its
smoothness alone does not establish global spectral convergence.

### Polynomial profile

`absorber_profile="polynomial"` uses a quintic ramp:

$$
q(u)=\operatorname{clip}\left(\frac{|u|-(L/2-w)}{w},0,1\right),
\qquad s(q)=6q^5-15q^4+10q^3,
\qquad W=\eta\sum_u s(q(u)).
$$

Here $w$ is the **actual layer width measured inward from each face**. Damping
is exactly zero in the interior cube $|x|,|y|,|z|\le L/2-w$. The joined profile
is $C^2$. This is Euskera's comparison profile, not the WaveDM formula.

```python
def side(u):
    q = np.clip((np.abs(u) - (length / 2.0 - width)) / width, 0.0, 1.0)
    return q**3 * (10.0 - 15.0*q + 6.0*q*q)

rate = strength * (side(x) + side(y) + side(z))
```

The same numerical width does not make the two profiles equivalent. Compare
reflected waves, integrated attenuation and changes in the physical interior.
For tanh, also measure the cumulative effect of the interior tails over the
full simulation time.

## Enabling the option

Pass an `EvolutionConfig` through the existing `euskera.evolve` interface:

```python
from euskera import EvolutionConfig

config = EvolutionConfig(
    gridlength=40.0, resol=256, tmax=10.0,
    absorber_enabled=True,
    absorber_profile="wavedm_tanh",
    absorber_scheme="symmetric",
    absorber_width=2.0,
    absorber_strength=1.0,
)
# euskera.evolve(model_parameters, evolution_config=config, ...)
```

These values illustrate the API; they are not calibrated for a particular
physical system. See the [executable example](../../notebooks/workflows/absorbing_boundaries.ipynb)
for a complete small run and the [simulation guide](../simulations.md) for output
and diagnostic configuration.

| Field | Default | Meaning and validation |
| --- | --- | --- |
| `absorber_enabled` | `False` | Boolean. Disabled selects the original `PKP` route. |
| `absorber_profile` | `"wavedm_tanh"` | `"wavedm_tanh"` or `"polynomial"`. |
| `absorber_scheme` | `"symmetric"` | `"symmetric"` or `"post_step"`. |
| `absorber_width` | `None` | Required when enabled; finite and $0<w<L/2$. |
| `absorber_strength` | `0.0` | Finite, nonnegative rate in inverse code-time units. |
| `absorber_min_width_cells` | `8.0` | Advisory minimum cells across the width; positive finite value or `None`. |
| `absorber_balance_tolerance` | `1e-8` | Advisory mass-balance residual threshold; positive finite value or `None`. |

The legacy evolution dictionary accepts the same fields. Selectors are always
validated; a supplied width is validated even when absorption is disabled.
Boolean values are rejected for width and strength. A warning is issued when
$w/\Delta x$ is below `absorber_min_width_cells` (8 by default); this is a
resolution warning threshold, not a guarantee
of adequate absorption. Enabling the option with zero strength still runs the
new integrator, allowing direct comparison with `PKP`.

## How the modules fit together

`evolve.py` prepares the run. It builds the absorber only when enabled and calls
the dispatcher once. The dispatcher selects the original or absorbing evolution
loop. It does not compute profiles or implement numerical operations.

```mermaid
flowchart TD
    E["evolve.py: models, grids, initial fields and output"] --> D["integrators/dispatcher.py"]
    D -->|"absorber_enabled=False"| P["integrators/pkp.py: conservative route"]
    D -->|"absorber_enabled=True"| A["integrators/absorbing.py"]
    B["absorber.py: rate and damping factors prepared once"] --> A
    P --> U["potential.py: density sum and potential adapter"]
    A --> U
    U --> G["gravity: selected periodic or isolated VGF solver"]
    P --> O["Existing diagnostics and field writers"]
    A --> O
    A --> M["io/absorption.py: cumulative mass balance"]
    classDef added fill:#DBEAFE,stroke:#2563EB,stroke-width:2px,color:#172554;
    class D,A,B,M added;
```

| Module | Responsibility |
| --- | --- |
| [config.py](../../euskera/evolution/config.py) | Validate and serialize evolution settings. |
| [evolve.py](../../euskera/evolution/evolve.py) | Prepare the absorber, initial masses, metadata and balance writer. |
| [integrators/dispatcher.py](../../euskera/evolution/integrators/dispatcher.py) | Select the evolution route once per run. |
| [integrators/pkp.py](../../euskera/evolution/integrators/pkp.py) | Original combined-kick `PKP` implementation, numerically unchanged. |
| [absorber.py](../../euskera/evolution/absorber.py) | Both rates, precomputed factors and application of damping. |
| [integrators/absorbing.py](../../euskera/evolution/integrators/absorbing.py) | Both temporal schemes, completed steps and output scheduling. |
| [absorption.py](../../euskera/io/absorption.py) | Incremental CSV mass balance. |
| [provenance.py](../../euskera/io/provenance.py) | Effective run metadata. |
| [planning.py](../../euskera/io/planning.py) | Additional memory and storage estimates. |

The main internal interfaces are:

```python
build_absorber(x, y, z, config, dt)
# Returns Absorber(rate, factor, loss_weight, scheme, dt), or None if disabled.

apply_absorber(psi, factor, loss_weight, cell_volume)
# Updates psi in place; returns the removed mass per component.

absorbing_step(psi, rho, phi, *, dt, absorber,
               fft, ifft, exp_k, update_potential, lambda_value, cell_volume)
# Returns psi, rho, phi, and the removed mass per component for this step.
```

`build_absorber` prepares `factor = exp(-W*tau)` and
`loss_weight = -expm1(-2*W*tau)` once, with $\tau=h/2$ or $h$ according to the
scheme. FFT plans are also prepared outside the step loop.

For the symmetric scheme, `absorbing_step` executes the following sequence:

```python
loss = apply_absorber(psi, absorber.factor, absorber.loss_weight, cell_volume)
rho, phi = update_potential(psi)
psi *= np.exp(-0.5j * dt * (phi + 0.5 * lambda_value * rho))
psi = ifft(exp_k * fft(psi))
rho, phi = update_potential(psi)
psi = psi * np.exp(-0.5j * dt * (phi + 0.5 * lambda_value * rho))
loss += apply_absorber(psi, absorber.factor, absorber.loss_weight, cell_volume)
rho, phi = update_potential(psi)
return psi, rho, phi, loss
```

The closing kick creates an owned field array. This prevents pyFFTW's reusable
inverse-transform buffer from also holding the live state while diagnostics use
the same plans. A regression compares evolution with and without diagnostics.

The `update_potential` adapter returns `(rho, phi)`, reversing the existing
`Upotential` return order `(phi, rho)` when supplied with a prepared solver
or legacy FFT plans.
The callback also allows free-wave tests with zero potential without adding a
new public physics option. Both evolution loops return `(rho, phi)` to the
coordinator; the public `euskera.evolve` return value remains `None`.

## What is saved and how mass is accounted for

At each damping substep, the implementation measures the removed mass **before**
multiplying the field by the damping factor:

$$
\Delta M_a=\Delta V\sum |\psi_a^{\rm before}|^2(1-e^{-2W\tau}),
\qquad \Delta V=(L/N)^3.
$$

Using `-expm1(-2*W*tau)` avoids cancellation for small $W\tau$. Components are
processed separately to avoid a temporary array the size of the entire
multicomponent field. Losses accumulate every substep, including steps where
no fields are saved.

The check is therefore a **mass balance**, including deliberately removed mass:

$$
\epsilon_M(t)=\frac{M(t)+M_{\rm absorbed}(t)-M(0)}{M(0)}.
$$

The initial total mass must be positive. Empty components are allowed and use
a signed absolute balance error. Mass means field norm in code units, as in
`Npar`, not solar masses. Energy and momentum can still be recorded, but are
not expected to be conserved under damping.

| Output | Behaviour with absorption enabled |
| --- | --- |
| Selected fields and diagnostics | Use existing geometry and selection rules; sample after the complete step, with matching `psi`, `rho` and `phi`. |
| `absorption_history.csv` | Always written, even when `Numb_Part=False` or no fields are selected. |
| `run_metadata.json` | Includes effective settings, initial component masses, width convention, width in cells, rate extrema, profile/CSV versions and periodic gravity. |

### Field snapshots, diagnostics and the balance have separate roles

A field snapshot stores the selected part of the **remaining field**:
`psi` is complex and retains all components, `rho` is their summed density,
and `phi` is the potential recomputed from that density, including any configured
central potential. A plane or line is a slice of the full simulation, not a
separate evolution. The initial field is sampled before any damping, if the
output selection includes time zero.

Diagnostics are evaluated on the same completed state as fields when their
rules request them. Enabling a diagnostic does not force full-volume output.
Conversely, the mandatory absorption history does not require enabling `Numb_Part`.
It independently calculates remaining component masses from the complete field,
even when only a plane, a line or no fields are saved.

The balance is a scalar time series. It does **not** save the removed complex
field or a spatial map of absorbed mass. Its history cannot reconstruct waves
that have been damped away.

### CSV column definitions

The CSV columns are

```text
step, time,
mass_remaining_total, mass_absorbed_total, mass_balance_error,
mass_remaining_a, mass_absorbed_a, mass_balance_error_abs_a
```

| Column | Definition |
| --- | --- |
| `step` | Number of completed integration steps, starting at zero. |
| `time` | Physical simulation time in code units: `step * ht`. |
| `mass_remaining_total` | Sum of current component masses over the entire box. |
| `mass_absorbed_total` | Sum of all losses accumulated since time zero. |
| `mass_balance_error` | Signed relative error: `(remaining + absorbed - initial) / initial`, using total masses. |
| `mass_remaining_a` | Current mass of component `a`, integrated over the box. |
| `mass_absorbed_a` | Cumulative removed mass of component `a`. |
| `mass_balance_error_abs_a` | Signed, unnormalized error: `remaining_a + absorbed_a - initial_a`; `abs` means absolute units, not absolute value. |

The final group repeats for each component, starting with suffix `_0`. The
component error is $M_a(t)+M_{{\rm absorbed},a}(t)-M_a(0)$, with its sign.
Absorbed masses always accumulate from the initial state, not the previous save.

### When accumulation and writing happen

The writer records the initial state, each multiple of `its_per_save`, and the
final step without duplicating a row. Selective field rules do not suppress
these balance samples. `time = step * ht`; the initial row has zero loss and
zero error. The format is the same for NPZ and HDF5 runs.

For example, suppose the integration takes 12 steps and the common output
calendar has three intervals (`its_per_save=4`). With `Final()` for fields:

| Integration step | Damping and loss accumulation | CSV row | Field snapshot |
| --- | --- | --- | --- |
| 0 | No damping yet | Initial masses, zero losses | No |
| 1–3 | Every step | No | No |
| 4 | Every step | Cumulative losses from steps 1–4 | No |
| 5–7 | Every step | No | No |
| 8 | Every step | Cumulative losses from steps 1–8 | No |
| 9–11 | Every step | No | No |
| 12 | Every step | Cumulative losses from steps 1–12 | Final state |

For `symmetric`, each step contributes two damping losses; for `post_step`, it
contributes one. `AbsorptionHistory.add()` receives their sum after every full
step. At a balance sample, `sample()` computes remaining masses and `write()`
appends one row. A repeated request for the same step does not duplicate it.
The CSV `step` is an integration-step number: field `snapshot_index` instead
numbers candidate output samples. Match the two histories by physical time.

### Files and metadata

For a selective NPZ run saving final volumes of `psi`, `rho` and `phi`, the
completed output directory contains:

```text
run/
├── parameters.txt          existing human-readable parameter record
├── run_metadata.json       effective configuration and absorber metadata
├── output_manifest.json    selected streams, geometry and sampling information
├── end_grid.npz            grid coordinates
├── end_volume_psi.npz       selected complex-field snapshots
├── end_volume_rho.npz       selected total-density snapshots
├── end_volume_phi.npz       selected potential snapshots
└── absorption_history.csv  cumulative mass balance, including time zero
```

Requested diagnostics add their usual streams, such as
`end_save_energies_Numb_Part.npz`. Choosing HDF5 changes the grid, field and
diagnostic archive extension to `.hdf5`; the balance remains CSV and metadata
remains JSON. Legacy `data_save` uses its existing stream names rather than the
selective names above. The shared writers create per-sample files during the
run and consolidate them into `end_...` archives on successful completion,
using the configured cleanup policy.

The relevant JSON keys are:

| JSON location | Stored information |
| --- | --- |
| `evolution.absorber_*` | Enabled flag, profile, scheme, width and strength. |
| `timestep`, `steps`, `fft_backend` | Actual numerical timestep, number of steps and FFT backend. |
| `absorption.initial_masses` | Initial mass of each component. |
| `absorption.history` | Relative filename `absorption_history.csv`. |
| `absorption.width_convention`, `absorption.width_in_cells` | Meaning of the width and its value divided by cell spacing. |
| `absorption.rate_min`, `absorption.rate_max` | Minimum and maximum rate on the actual grid. |
| `absorption.profile_version`, `absorption.schema_version` | Profile definition and balance schema versions. |
| `absorption.gravity_boundary`, `absorption.mass_units` | Effective solver boundary (`periodic` or `isolated`) and field norm in code units. |

With absorption disabled, there is no absorption CSV or `absorption` metadata
section. With absorption enabled and zero strength, both are present and all
accumulated losses remain zero.

### Reading the saved state and checking the balance

For the final-volume example above:

```python
import csv
import json
from pathlib import Path
import numpy as np
from euskera import read_output

run = Path("runs/my_absorbing_run")
metadata = json.loads((run / "run_metadata.json").read_text())
with (run / metadata["absorption"]["history"]).open(newline="") as stream:
    rows = list(csv.DictReader(stream))

time = np.array([float(row["time"]) for row in rows])
remaining = np.array([float(row["mass_remaining_total"]) for row in rows])
absorbed = np.array([float(row["mass_absorbed_total"]) for row in rows])
initial = sum(metadata["absorption"]["initial_masses"])
balance_error = (remaining + absorbed - initial) / initial
print("Maximum relative mass-balance error:", np.max(np.abs(balance_error)))

saved = read_output(run, "volume_psi", last=1)
psi_final = saved["data"][-1]  # (components, nx, ny, nz)
dx = metadata["evolution"]["gridlength"] / metadata["evolution"]["resol"]
mass_from_field = dx**3 * np.sum(np.abs(psi_final)**2)
print("Saved time:", saved["time"][-1])
print("Mass from final field / final balance row:", mass_from_field, remaining[-1])
```

Compare masses only at matching times, and use a full volume for this check:
a saved slice cannot determine the total mass. For plotting, label remaining
mass, absorbed mass and balance error separately. A falling remaining mass is
the expected physical effect of damping; the balance error measures whether
that loss has been accounted for.

### Interrupted runs and resource use

The writer flushes each row and closes on exceptions. Snapshot writers close
each individual file; the absorbing integrator consolidates outputs only after
successful completion. On failure, existing source snapshots and balance rows
remain available, with no invented completion record. This is not a checkpoint
or restart mechanism.

The resource planner includes three real $N^3$ arrays for the rate, factor and
loss weight, one real temporary array, component accumulators and the CSV.
These absorber arrays are allocated only when enabled. The rate volume is not
saved with every snapshot: the grid, settings and profile version define it.
See [selective saving](../selective-output.md) and
[output planning](../output-planning.md) for the shared output machinery.

## Validation: what is checked and what remains

The automated tests check configuration, profiles, exact damping, integrator
selection, mass accounting, saved-state consistency and temporal order:

| Tests | Checks |
| --- | --- |
| [Profiles and damping](../../tests/test_absorber.py) | Nonnegative rates, tanh formula equivalence, polynomial interior, exact exponential damping and component losses. |
| [Dispatcher](../../tests/test_evolution_dispatcher.py) | Only the chosen integrator is called; original arguments are preserved. |
| [Absorbing evolution](../../tests/test_absorbing_evolution.py) | Matching saved field/density/potential and temporal convergence with spatially varying damping. |
| [Output and compatibility](../../tests/test_absorption_output.py) | Zero-strength agreement with the original route, CSV/metadata, NPZ/HDF5 selection and final balance samples. |

For a smooth problem at fixed grid resolution, halving $h$ should reduce the
leading global error by about four for `symmetric` and two for `post_step`.
Tests use the complex field and spatially varying $W$: a uniform damping rate
that commutes with free propagation cannot demonstrate the general order.
The automated suite was run on 2026-10-02 in the `ciencia` conda environment
(Python 3.12.13, pyFFTW 0.15.1): 304 tests passed, including NumPy and pyFFTW
cases. The pyFFTW diagnostics regression verifies that shared FFT buffers cannot
modify the evolving field. Backend tests remain optional and are skipped when
pyFFTW is absent. The later [gravity validation record](gravity-solvers.md#validation)
documents 337 full-suite passes in `ciencia`, with no skips, after VGF backend
integration. These results do not certify physical calibration beyond the tested cases.

The [workflow notebook](../../notebooks/workflows/absorbing_boundaries.ipynb)
provides a small three-dimensional run and a free outgoing packet compared with
its infinite-space analytical solution. Its interior field error includes
attenuation, reflection, re-entry and discretization; it is not a pure reflection
coefficient. A small mass-balance error alone does not imply small reflection.

The next scientific checks are:

1. Vary resolution, layer width, strength and wave velocity. In three dimensions,
   include waves incident on faces, edges and corners.
2. Compare against a larger domain before waves return through its boundaries.
   Increase $N$ with $L$ to keep spatial resolution fixed.
3. For a self-gravitating object, compare interior mass, central density and
   frequencies while moving the layer farther away. Keep the same periodic
   potential treatment so that gravity errors are not confused with absorption.
4. Measure cumulative damping in the central region for the tanh profile.

`dtime` adjusts the number of steps to `save_number`. When testing output
independence or temporal convergence, fix the timestep in the numerical core or
check the effective timestep in the run metadata. The example parameters do not
establish a preferred profile for all physical systems.

## References

- [Meng and Dong, WaveDM.jl (2026)](https://arxiv.org/pdf/2606.25026): equation 22 supplies the tanh mask; algorithm 1 places it after the conservative step. The symmetric placement and polynomial alternative are Euskera choices.
- [Strang, On the Construction and Comparison of Difference Schemes (1968)](https://doi.org/10.1137/0705041): symmetric operator composition.
- [Li, Hui and Bryan, Numerical and Perturbative Computations of the Fuzzy Dark Matter Model (2018)](https://arxiv.org/pdf/1810.01915): wave-dynamics numerics and resolution requirements.

## Calibration notebooks and readiness

Two additional workflows turn the remaining validation into reproducible
experiments:

| Notebook | What it varies | Saved results |
| --- | --- | --- |
| [Outgoing-wave calibration](../../notebooks/workflows/absorber_reflection_calibration.ipynb) | Both profiles, layer widths, strengths and positive velocities; timestep and grid refinements for candidate settings. | `reflection_sweep.csv`, individual history CSVs, `reflection_refinement.csv`, experiment settings and a comparison plot. |
| [Self-gravity calibration](../../notebooks/workflows/absorber_self_gravity_calibration.ipynb) | Both profiles, widths and strengths around the repository's scalar soliton; undamped, larger-box and reduced-timestep controls. | Standard run outputs and absorption ledgers, per-run `core_observables.csv`, `self_gravity_comparison.csv`, experiment settings and a comparison plot. |

The free-wave notebook uses an analytical infinite-space reference. Its fixed
interior region allows comparisons across widths. Negative-wavenumber mass is
a backscatter indicator, while interior error also detects periodic re-entry.
These are complementary measurements, not a single universal reflection
coefficient. The self-gravity notebook measures interior mass, central-cell
density and a sampled core phase-rate proxy. Absolute phase rates are compared
only within the same box because the periodic potential gauge changes with box
size. The radial initial profile need not be an exact equilibrium of the finite
periodic discretization; the undamped run measures its baseline drift.

The two calibration notebooks above have reduced `EUSKERA_SMOKE_TEST=1` runs and are discovered by the
existing workflow notebook runner. Passing the smoke run verifies execution and
mass accounting, not physical accuracy. Use the normal sweeps and refine them
for the intended experiment before selecting parameters.

### What is already implemented

The dispatcher, both spatial profiles, both temporal schemes, potential updates,
mass ledger, effective metadata and shared output integration are present.
No additional production integrator module is needed to run these experiments.

### What remains before scientific use is fully validated

1. **Set acceptance criteria for the intended simulation.** Specify acceptable
   interior field/phase error, reflected signal and changes in core observables.
   Do not choose tolerances from whichever results a sweep happens to produce.
2. **Calibrate and refine the completed initial 3D study.** All 12 face, edge,
   corner and oblique cases completed. Face and oblique return remain substantial;
   only corner tanh meets both selected limits. See the [3D report and recommended
   simulation workflow](../reports/absorber-3d-report.md), also available in Spanish.
   Check optional larger-domain references before boundary contamination.
3. **Complete convergence studies for selected settings.** The wave notebook
   demonstrates separate timestep and grid refinements. The self-gravity notebook
   supplies baseline controls; the manual convergence notebook now prepares refined grids,
   smaller timesteps, longer durations and a perturbed object. The user has executed an initial study; the
   [saved-result review](../reports/absorption-workflow-review.md) discusses its
   temporal convergence and remaining spatial-sampling uncertainty.
4. **Verify the initial object.** Quantify radial interpolation/cutoff errors and
   undamped finite-box drift before attributing changes to the absorbing layer.
5. **Retain backend regression coverage.** NumPy and pyFFTW checks now pass in
   `ciencia`; repeat them after numerical changes or backend upgrades. This item
   is completed for the current implementation, unlike the pending physical studies.

An [isolated VGF Poisson solver](gravity-solvers.md) is available independently
of this layer when the physical problem requires isolated gravity. Restart support and
reducing repeated Poisson solves are also separate enhancements; neither is
required to carry out the calibration experiments above.

## Advisory warnings and user-controlled tolerances

A correct balance answers: **did we account for all mass removed?** It does not
answer: **did we remove only the unwanted outgoing wave?** For example, removing
10% of the core and adding it accurately to the absorbed-mass ledger leaves the
balance error at roundoff. It can still change the physical object substantially.
The tanh profile has nonzero interior tails. At a fixed point its damping-only
density reduction over time T is `1 - exp(-2*W*T)`; this estimate explains why
small tails accumulate, but is not a prediction for a moving, self-gravitating
field. Polynomial damping is exactly zero within its interior cube.

### During a simulation

Two inexpensive checks are available through `EvolutionConfig`:

| Setting | Default | When it warns |
| --- | --- | --- |
| `absorber_min_width_cells` | `8.0` | Once during preparation if width/dx is below this value. |
| `absorber_balance_tolerance` | `1e-8` | Once per run, on the first written balance sample whose absolute relative residual exceeds the threshold or is nonfinite. |

Both accept `None` to disable the check. The balance row is written before the
warning and later rows continue to be written. These settings are saved in the
existing `evolution` metadata. Changing them does not change damping, the
potential, the timestep or output selection. They are warning levels, not
convergence claims. Invalid parameters, I/O failures and other programming or
configuration errors remain errors rather than advisory physical warnings.

```python
config = EvolutionConfig(
    absorber_enabled=True, absorber_width=2.0, absorber_strength=0.2,
    absorber_min_width_cells=10.0,
    absorber_balance_tolerance=1e-7,
)
```

### After a calibration or convergence study

Reflection and changes to the object require reference data; a single run cannot
reliably infer them from total absorbed mass. The reusable
[assessment module](../../euskera/observables/absorption_validation.py) compares
measured metrics with editable defaults:

| Metric | Default advisory limit | Definition |
| --- | --- | --- |
| `mass_balance_error` | `1e-8` | Maximum absolute relative residual including absorbed mass. |
| `backscatter_fraction` | `1e-3` | Excess negative-wavenumber mass divided by initial total mass, for the 1D positive-velocity test. This is a proxy, not a general 3D reflection coefficient. |
| `interior_field_error` | `1e-2` | Interior complex-field L2 error divided by the square root of initial total mass. The analysis notebook uses the largest sampled error after nominal layer entry. |
| `core_mass_change` | `1e-2` | Maximum absolute difference from a reference, divided by initial reference core mass. |
| `central_density_change` | `1e-2` | Maximum absolute difference from a reference, divided by initial reference central-cell density. |
| `core_phase_error_rad` | `0.1` | Maximum difference of initially aligned, unwrapped core phases, in radians, using the same box and potential gauge. |

These values are exploratory defaults chosen to flag cases worth inspecting.
They are not universal accuracy requirements or a guarantee of acceptable
reflection. Field-amplitude error, reflected mass and phase error are different
quantities. No default threshold is imposed on total absorbed mass, which may
include substantial physical radiation.

```python
from euskera.observables import AbsorptionTolerances, assess_absorption

limits = AbsorptionTolerances(core_mass_change=0.005, core_phase_error_rad=None)
report = assess_absorption({"core_mass_change": 0.02}, limits)
# Emits an advisory warning and returns report rows; does not stop a simulation.
```

Rows have `metric`, `value`, `limit` and `status`. The statuses are
`within_limit`, `warning`, `nonfinite`, `not_measured` and `disabled`.
Missing measurements are not treated as passing. Assessment does not modify
fields or retune parameters. Standard Python warning filters still apply; a
user's `-W error` policy can turn warnings into exceptions, but Euskera does not
install that policy.

The [warning-analysis notebook](../../notebooks/workflows/absorber_warning_analysis.ipynb)
reads the existing calibration summaries and the new convergence results. It
writes `warning_thresholds.json`, `absorption_warning_report.csv` (including
source paths and comparison context), and a plot when measured data are present.
It launches no simulations. The older self-gravity calibration reports a phase
*rate*, so its phase-error criterion is correctly left unmeasured.

## Three-dimensional incidence experiment

The original packet sweep is one-dimensional. The implemented 3D study retains
the same damping kernel and uses a separable free Gaussian with an analytical
infinite-space reference. Start with directions proportional to `(1,0,0)`,
`(1,1,0)` and `(1,1,1)` to reach a face, edge and corner, plus unequal-component
directions such as `(1,0.3,0.2)` for oblique incidence. Normalize each direction
before multiplying by a fixed speed; otherwise the cases change speed as well
as angle. Repeat selected negative directions to check opposite-face symmetry.

For each direction, hold packet width, speed, dx and dt fixed while sweeping
absorber width and strength. Place the packet far enough inside every layer
and choose observation times relative to its actual first boundary encounter.
Use one common physical interior across profiles and widths. Measure complex
field error there over time, remaining/absorbed mass, and inward current through
an interior observation surface. In code units the current is
`j = Im(sum_a(conj(psi_a) * grad(psi_a)))`. Integrating negative normal current
provides a return-flux indicator; backflow, repeated crossings and periodic
re-entry mean it is not automatically a pure reflection coefficient.

Use the analytical reference to separate physical packet spreading from numerical
return signals. A larger periodic box at the same dx provides an additional
check before its wave reaches that box's boundaries. Report temporal windows
and reference incoming flux explicitly. Then refine dx and dt separately.
The [3D incidence notebook](../../notebooks/workflows/absorber_incidence_3d.ipynb)
now implements this experiment for manual execution in `ciencia`. All 12 initial cases have completed; see the
[3D results and simulation recommendations](../reports/absorber-3d-report.md).
Completion does not establish a calibrated, converged absorber for all directions.

## Manual convergence study

The [convergence notebook](../../notebooks/workflows/absorber_convergence_study.ipynb)
adds a 3% localized radial amplitude perturbation to the repository's scalar
profile. It prepares matching absorbing and undamped runs, three timesteps at
fixed grid, and three grids at fixed timestep. It examines increasing time
windows from the same long runs, with no change of dt between windows.

The notebook previews resources, records actual timesteps, saves complex-field
volumes and mass/energy diagnostics, and derives core mass, central density,
core phase, outer mass and absorbed mass one volume at a time. Outputs include
`resource_plan.csv`, `study_settings.json`, per-run `convergence_observables.csv`,
`convergence_comparisons.csv` and a plot. Spatial core sums and central-cell
averages themselves carry discretization error, which is part of this study.
A finest-grid run is a numerical reference, not an exact solution.

The convergence and warning notebooks are manual studies. Their initial
user-executed results are reviewed in the [saved-experiment report](../reports/absorption-workflow-review.md).
Select the `ciencia` kernel and adjust paths and study parameters for further runs.
Their metadata marks them for manual execution; the smoke runner skips them
unless explicitly invoked with `--include-manual`. That flag does not reduce
the convergence study to a cheap smoke run. The numerical test suite is separate
and does not execute these notebooks.


### Running and reading the 3D test

The [3D notebook](../../notebooks/workflows/absorber_incidence_3d.ipynb) holds speed,
packet width, dx and dt fixed while changing normalized propagation direction.
It includes an undamped control per direction and independently selectable
widths, strengths and profiles. Optional refinements change dt, N and flux
sampling separately; an optional doubled box preserves dx. The default sweep
has 12 cases. The plan is displayed before the simulation cell runs.

Current is integrated on a fixed interior cube using interpolated normal current
at cell faces and midpoint surface quadrature. Inward and outward fluxes are
recorded for both the numerical and analytical fields. The integrated positive
excess inward flux is a return indicator, not a unique reflection coefficient;
repeated crossings can even make it exceed the initial mass. The separate
`RETURN_FLUX_WARNING` default is `1e-3` and is user-editable or disabled with
`None`. It must not be confused with the 1D negative-wavenumber criterion.

Outputs are `incidence_3d_plan.csv`, `incidence_3d_settings.json`, a history CSV
and final central-plane NPZ per case, `incidence_3d_summary.csv`,
`incidence_3d_warnings.csv`, `incidence_3d_thresholds.json` and a comparison plot.
History columns contain actual step/time, interior error/mass, remaining/absorbed
mass, signed mass-balance residual, instantaneous fluxes, normalized integrated
fluxes and accumulated excess return. NPZ planes retain complex numerical and
analytical fields, actual plane coordinate, axes and final time. Full field
histories are not saved. Case results and partial summaries are written after
each completed run; they do not provide restart checkpoints.

### Why the pyFFTW buffer correction matters

A pyFFTW plan can return its reusable output array. Previously, the absorbing
step assigned that array to `psi` and applied its closing kick in place. The
field therefore still shared storage with the inverse-transform output. Energy
or momentum diagnostics reused the inverse plan, overwriting that storage with
a transformed field or derivative. Diagnostics could consequently change the
state that was saved and used for the next evolution step.

The closing kick now allocates an owned array:

```python
# Previous closing kick: retained the inverse-plan output buffer.
psi *= phase_factor

# Current closing kick: independent storage for the completed field.
psi = psi * phase_factor
```

This changes storage ownership, not the mathematical operation. The original
`PKP` route already materializes its closing kick with `numexpr.evaluate`;
NumPy FFT calls return fresh transform arrays, so they did not expose this same
failure. The regression now compares otherwise identical absorbing runs with
and without diagnostics, for both schemes and both FFT backends, checks saved
field/density consistency and checks the accumulated mass balance. Passing
those tests does not replace the remaining physical calibration and convergence studies.

## Six-soliton halo comparison

The manual [absorbing-boundary study](../../notebooks/absorbing_boundary_study/README.md)
provides three matched six-soliton collision simulations (periodic, tanh and
polynomial) and one comparison notebook. It preserves identical initial fields,
saves complex volumes for per-face flux analysis, and compares mass accounting,
energy, momentum, angular/time density profiles and synchronized 2D videos.
The notebooks are prepared, not yet executed; halo formation and the chosen
absorber settings require physical and numerical validation.
