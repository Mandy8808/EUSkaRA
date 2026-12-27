[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Temporal evolution

**English** · [Español](../es/temporal-evolution/index.md)

Prepare a three-dimensional initial field, evolve it and inspect physical
diagnostics and saved outputs.

The [evolution code walkthrough](../code-guide/evolution.md) traces preparation,
stepping and storage, with array contracts and a complete executable example.

## Quick start

Follow the [minimal simulation](../quickstart.md) or run the
[Gaussian workflow notebook](../../notebooks/workflows/gaussian_simulation.ipynb).
The [visualization notebook](../../notebooks/workflows/visualize_generated_data.ipynb)
and [selective-output notebook](../../notebooks/workflows/selective_output.ipynb)
show how to inspect results and control what is saved.

## Theory and numerical methods

The [simulation workflow](../workflows/simulation.md) and
[architecture guide](../architecture.md) introduce model construction, Fourier
potential solving and split-step evolution.
Gravity is periodic by default, setting the zero mode to zero. The optional
[isolated VGF solver](gravity-solvers.md) uses free-space quadrature instead.
`PKP` alternates potential updates in physical space with
kinetic evolution in Fourier space. Self-interaction is included when configured.

The [gravity solver guide](gravity-solvers.md) includes configuration tables,
the connection between Upotential and gravity modules, and VGF flow diagrams
separating one-time preparation from repeated updates. Its backend selection
uses pyFFTW when available and NumPy otherwise, in both phases.

## Optional absorbing boundaries

The [absorbing-boundary guide](absorbing-boundaries.md) follows an evolution
step from its opening half-kick to its saved state. It explains why the original
integrator combines kicks, how damping changes that sequence, and why absorption
must act at every step rather than only when saving. Blue diagram boxes identify
the absorbing route and its changes.

The option is disabled by default. Choose a spatial profile and a temporal
scheme through `EvolutionConfig`; the [workflow notebook](../../notebooks/workflows/absorbing_boundaries.ipynb)
provides an executable example. Gravity is configured independently of absorption.
The guide also defines
[exactly what is saved](absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for),
including the cumulative mass balance and how to read it.

For parameter selection, use the [wave-reflection sweep](../../notebooks/workflows/absorber_reflection_calibration.ipynb)
and [self-gravitating-object comparison](../../notebooks/workflows/absorber_self_gravity_calibration.ipynb).
The [readiness checklist](absorbing-boundaries.md#calibration-notebooks-and-readiness)
distinguishes implemented functionality from remaining scientific validation.

For the next stage, the [manual convergence study](../../notebooks/workflows/absorber_convergence_study.ipynb)
prepares refined runs of a perturbed soliton. The [warning analysis](../../notebooks/workflows/absorber_warning_analysis.ipynb)
reads saved results and applies editable advisory limits. See
[warning definitions](absorbing-boundaries.md#advisory-warnings-and-user-controlled-tolerances)
and the [3D incidence test](absorbing-boundaries.md#three-dimensional-incidence-experiment).

The [3D incidence notebook](../../notebooks/workflows/absorber_incidence_3d.ipynb)
provides face, edge, corner and oblique tests, analytical field/current references
and optional refinements. The initial 12-case run is complete; see the [results and recommended simulation workflow](../reports/absorber-3d-report.md), with English and Spanish reports.

## Implementation

```mermaid
flowchart LR
    C[Configuration] --> M[Models and grids]
    M --> P[Initial field and potential]
    P --> R{Absorption enabled?}
    R -->|No| T[Original PKP integrator]
    R -->|Yes| A[Absorbing integrator]
    T --> D[Diagnostics]
    T --> S[Saved fields]
    A --> D
    A --> S
    A --> B[Cumulative mass balance]
    classDef added fill:#DBEAFE,stroke:#2563EB,color:#172554;
    class A,B added;
    S --> V[Reading and visualization]
```

A conceptual full step is potential half-step → Fourier kinetic step → recompute
density and potential → potential half-step. The original implementation combines adjacent
potential kicks and closes the pending half-step when sampling outputs. The
absorbing integrator completes both kicks and damping before any output; saving
does not apply an additional operation.

| Routine | Role | Implementation |
| --- | --- | --- |
| `evolve` | Coordinate configuration and simulation | [Source](../../euskara/evolution/evolve.py#L33) |
| `Models` | Validate and construct initial fields | [Source](../../euskara/models/models.py#L11) |
| `RealGrid` | Spatial grid | [Source](../../euskara/core/grids.py#L17) |
| `KGrid` | Fourier grid | [Source](../../euskara/core/grids.py#L52) |
| `Upotential` | Combine self-gravity, central potential and total density | [Source](../../euskara/evolution/potential.py#L11) |
| `run_evolution` | Select the original or absorbing integrator | [Source](../../euskara/evolution/integrators/dispatcher.py) |
| `absorbing_step` | Complete a step with damping and return component losses | [Source](../../euskara/evolution/integrators/absorbing.py) |
| `PKP` | Advance fields without absorption and sample results | [Source](../../euskara/evolution/integrators/pkp.py#L28) |
| `Conserv` | Dispatch requested diagnostics | [Source](../../euskara/observables/simulation_conserv_quant.py#L17) |
| `StoreSolution` | Persist simulation samples | [Source](../../euskara/io/save_data.py#L122) |

## Conserved quantities and diagnostics

The implementations live in `integrators/`, independently of the solvers in
`gravity/`. See the [directory layout](../architecture.md#evolution-organization)
and [compatible legacy imports](../migration.md#evolution-integrator-imports).

`Npar` computes each component norm as
$N_a=\Delta V\sum_{ijk}|\psi_{a,ijk}|^2$, with
$\Delta V=(\mathrm{gridlength}/\mathrm{resol})^3$.
It returns both the total norm and component norms.
`Energ` sums kinetic, external-potential, self-gravitational and self-interaction
contributions and applies the cell volume. `Pi` computes momentum using Fourier
derivatives. Their implementations are in
[simulation observables](../../euskara/observables/simulation_conserv_quant.py).

| Regime | $N$ and $N_a$ | Energy $E$ | Linear momentum $P_i$ |
| --- | --- | --- | --- |
| Periodic gravity, no external mass or absorption | Constant up to roundoff for unitary steps | Monitor integrator drift | Translation symmetry predicts conservation. Check aliasing and resolution. |
| Isolated VGF gravity, no external mass or absorption | Same unitary balance | Check drift and finite-domain effects | Test box and boundary sensitivity. The kinetic step is still periodic. |
| Fixed central mass, no absorption | Constant | Include the static external potential energy | An external force can change field momentum. |
| Absorption with either gravity boundary | Compare $N(t)+N_{\rm abs}(t)$ to $N(0)$ | The remaining field exchanges energy | The layer can remove momentum. |

Real local self-interaction with constant coupling preserves phase symmetry.
For $Q(0)\ne0$ record $(Q(t)-Q(0))/|Q(0)|$. Use absolute changes when the
initial value vanishes or is very small. For late-only output report the
first available time and use the same reference for cumulative losses from
`absorption_history.csv`. Small drift alone cannot establish convergence.
Vary grid spacing, box size and time step. The angular diagnostic below is opt-in.

### Linear momentum in a boosted collision

Two in-phase ground-state solitons start at $x=-10$ and $x=10$ with
$v_x=0.55$ and $v_x=-0.25$, respectively. The common boost of $0.15$
gives the pair nonzero total momentum. In a symmetric head-on collision,
opposite errors can cancel. Both runs use periodic gravity, $L=64$,
zero self-interaction, no central mass and no absorber.

We used [linear amplitude interpolation](../simulations.md#sampling-radial-amplitudes)
with `dr=0.005` and `Plim=8`. The [historical series](../../notebooks/momentum_study/boosted_collision_left.csv)
uses `radial_interpolation="left"`. The absolute difference in $N(0)$ between
grids was $2.17\times10^{-8}$ with `linear` and $7.21\times10^{-3}$ with `left`.

EUSkaRA 2.0 took 640 steps of $\Delta t=0.0625$. At each of the 81 saved
times $t_j=j/2$, we computed
$\epsilon_P(t_j)=\lVert\mathbf{P}(t_j)-\mathbf{P}(0)\rVert_2/N(0)$.
This measures drift in velocity units. Each grid uses its own measured
initial momentum and particle number.

| Grid | Maximum $\epsilon_P$ | Time of maximum | $\epsilon_P(40)$ |
| --- | ---: | ---: | ---: |
| $96^3$ | $5.171\times10^{-3}$ | $28.5$ | $4.996\times10^{-3}$ |
| $128^3$ | $3.877\times10^{-4}$ | $18.5$ | $3.636\times10^{-4}$ |

The sampled maximum fell by a factor of 13.34 at fixed time step.
The maximum relative energy drift increased slightly, from
$3.05\times10^{-3}$ to $3.42\times10^{-3}$.
This comparison tests spatial sensitivity for this collision. Two grids
cannot establish a convergence order or isolate the source of the drift.
For both runs, an independent Fourier sum using Parseval's identity
reproduced each component of `Pi` at $t=0$ and $t=40$ to within $10^{-12}$.

See the [reproduction settings](../../notebooks/momentum_study/README.md)
and [diagnostic time series](../../notebooks/momentum_study/boosted_collision.csv).

### Angular momentum

Enable `Ji=True` to compute $\mathbf J=\mathbf L+\mathbf S$ about the box center.
Pass `diagnostics` to `evolve` as `diagnostics_config`. For selective output include
`rule` in `OutputConfig(rules=[rule], ...)`. Classic output uses `save_energies`.
Both formats return three real arrays of shape `(nt, 3)` in $x,y,z$ order.

```python
import euskara as eu

diagnostics = eu.DiagnosticsConfig(Pi=True, Ji=True)
rule = eu.SaveRule("diagnostics", ["Pi", "Ji"], save_initial=True)

def angular_history(run):
    result = eu.read_output(run, "save_energies_Ji")
    data = result["data"]
    return result["time"], data["orbital_momentum"], data["spin"], data["angular_momentum"]
```

The orbital term integrates position crossed with the current used by `Pi`.
Both diagnostics share the spectral derivatives at coincident samples.
In a right-handed Cartesian basis the intrinsic term is
$\mathbf S=-i\int\boldsymbol\psi^*\times\boldsymbol\psi\,d^3x$.
Polarization labels are unnecessary for this calculation.

| Input with `field_representation="auto"` | Interpretation |
| --- | --- |
| `proca` | Cartesian vector with three components |
| `ell_boson`, including $\ell=1$ | Scalar multiplet, $\mathbf S=0$ |
| Generic model or raw array | Three components give a Cartesian vector. Other counts give scalar fields. |

For three independent scalar fields in a generic model, set
`EvolutionConfig(field_representation="scalar")`. The generic triplet convention
in this table applies to `Ji` and `Si`. With `Ji=False`, an undeclared triplet
keeps `"auto"`. Set `"vector"` for known Cartesian components.
Evolution records the model's rotation law even with `Ji` disabled and
rejects incompatible declarations before writing any output. The
[remnant analysis](../analysis.md) uses the recorded choice.
Represent a Cartesian vector with a vanishing component by retaining its zero array.
For a saved volume, pass the recorded choice to
`eu.Ji(psi, gridlength, field_representation=..., origin=(0, 0, 0))`.
Use `eu.Li` or `eu.Si` for one contribution. A density plane alone is insufficient.

The orbital term changes by $-\mathbf a\times\mathbf P$ when the origin moves
by $\mathbf a$ in the same box coordinates. Rotations are not a continuous
symmetry of a periodic cube. Check the box size and matter near the faces
as well as the mesh and time step. Absorption can remove angular momentum.
In the [off-axis study](../../notebooks/angular_momentum_study/README.md),
increasing the box side from 48 to 60 at fixed $\Delta x=0.75$ and
$\Delta t=0.0625$ reduced the sampled maximum of
$\lVert\mathbf J(t)-\mathbf J(0)\rVert_2/N(0)$ from 0.00958 to 0.00306.
This comparison applies to the reported initial state and time interval.

## Outputs and visualization

- [Simulation configuration and storage](../simulations.md).
- [Output planning and common readers](../output-planning.md).
- [Selective saving](../selective-output.md).
- [Visualization](../visualization.md).
- [Angular and temporal averages](../radial-averages.md): definitions and numerical calculation.

## Validation

See [convergence tests](../../tests/test_convergence.py),
[kinetic-energy tests](../../tests/test_kinetic_energy.py) and
[scientific regressions](../../tests/test_scientific_regressions.py).
The [development guide](../development.md) explains how to run these checks and
the small executable notebooks.

The [saved-experiment review](../reports/absorption-workflow-review.md) separates
temporal/spatial convergence, absorption effects and the completed initial 3D test and its remaining calibration limits.
See the [analysis roadmap](../../notebooks/analysis/README.md) for the next stage.

## Six-soliton halo comparison

The manual [absorbing-boundary study](../../notebooks/absorbing_boundary_study/README.md)
provides three matched six-soliton collision simulations (periodic, tanh and
polynomial) and one comparison notebook. It preserves identical initial fields,
saves complex volumes for per-face flux analysis, and compares mass accounting,
energy, momentum, angular/time density profiles and synchronized 2D videos.
The notebooks are prepared, not yet executed; halo formation and the chosen
absorber settings require physical and numerical validation.

The [saved-simulation analysis guide](../analysis.md) connects inspection, radial
profiles, frequencies, multi-run comparison and visualization notebooks.


### Progress display

Both PKP and absorbing evolution print a progress bar after each completed
integration step, including with `info=False`. The percentage is completed
steps divided by total steps. Output is flushed immediately; `info=True` adds
route-specific timing/step messages. Preparation of fields, FFT plans and VGF
kernels happens before this integration progress bar starts.

## Time and phase convention

The conservative evolution uses

$$i\partial_t\psi_a = \left[-\frac12\nabla^2 + \phi
  + \frac{\lambda}{2}\rho\right]\psi_a,\qquad
  \rho=\sum_a|\psi_a|^2.$$

Thus a Fourier mode with constant effective potential `V` evolves as
`exp(-i*(k_squared/2 + V)*t)`. A potential half-kick has multiplier
`exp(-i*dt*V/2)`. Both conservative and absorbing integration routes use this
sign; absorption adds damping, not a reversal of phase rotation.

The dimensionless SP equation in [the theoretical source](../../references/main.tex)
had an erroneous minus sign on its left-hand side; it is corrected to `+i`.
The integrators' numerical multipliers have not changed. Both the
[regenerated derivation](../../references/SP_system.pdf) and the new
[mathematical manual](../../references/EUSkaRA_manual_en.pdf) include the correction.
See [normalizations and verification](../theory/conventions.md) when connecting
backgrounds and evolution. Analytic plane-wave checks in
[phase-convention tests](../../tests/test_evolution_phase_convention.py) cover
kinetic and constant-potential phases, self-interaction, both FFT backends and
both absorbing schemes at zero damping, including different sampling cadences.
