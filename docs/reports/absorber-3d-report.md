[Temporal evolution](../temporal-evolution/index.md) · [Absorbing-boundary guide](../temporal-evolution/absorbing-boundaries.md) · [Español](absorber-3d-report-es.md)

# Completed 3D absorber experiment

Reviewed on 3 October 2026 from existing user-executed outputs. All 12 cases completed; no simulations were rerun for this report. This supersedes the earlier empty-directory failure.

**The experiment is complete; the tested parameters are not validated for all directions.**

The full report includes equations, diagrams, tables and a six-step simulation workflow:

- [English PDF](../../output/pdf/absorber-3d-report.pdf) · [editable LaTeX](../../output/pdf/absorber-3d-report.tex).
- [Spanish PDF](../../output/pdf/absorber-3d-report-es.pdf) · [editable LaTeX](../../output/pdf/absorber-3d-report-es.tex).
- [Executable protocol](../../notebooks/workflows/absorber_incidence_3d.ipynb).

## Setup and geometry

A free Gaussian packet (no self-gravity or self-interaction) travels towards a face, edge, corner or oblique direction. Each direction has an undamped periodic control, a polynomial absorber and a tanh absorber. The reference is the analytical free-space solution.

| Parameter | Value |
| --- | --- |
| Box and grid | L = 40; 64³; dx = 0.625 |
| Time step / diagnostic interval | 0.04 / 0.2 |
| Packet width / speed | 2 / 3 |
| Absorber width / strength | 4 / 0.5 |
| Observation cube | absolute value of each coordinate < 10 |
| Scheme / backend | symmetric / pyFFTW |
| Final times: face, edge, corner, oblique | 12; 17; 20.8; 12.76 |

![Implemented profiles and their spatial extent](../temporal-evolution/figures/absorber-box-profiles.png)

The polynomial is exactly zero inside the inner cube with half-width L/2 − w. Tanh has nonzero interior tails. Width and strength have different integrated effects across profiles; equal settings do not mean equal attenuation. Contributions from all three axes add.

## Results and interpretation

Return is the time integral of the positive excess of numerical inward flux over analytical inward flux, divided by initial mass. It includes reflection, periodic re-entry and repeated crossings; it is not a pure reflection coefficient.

| Direction | Control return (%) | Polynomial return (%) | Tanh return (%) | Polynomial late field error (%) | Tanh late field error (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Face | 89.29 | 24.12 | 14.66 | 48.27 | 37.40 |
| Edge | 65.37 | 1.827 | 0.475 | 12.88 | 6.460 |
| Corner | 48.28 | 0.0846 | 0.00823 | 2.640 | 0.7764 |
| Oblique | 47.56 | 12.25 | 7.244 | 27.89 | 21.35 |

Field error is the square root of the interior integral of squared complex-field error divided by initial total mass. The table gives its maximum after nominal layer entry, using the same window for all profiles in each direction. It is not normalized by instantaneous interior mass.

Only corner tanh satisfies both screening limits (return ≤ 0.1%, field error ≤ 1%). All mass-balance errors are below 1.01e-13. Correct mass accounting does not certify adequate absorption. The stronger corner attenuation is consistent with multiple axis contributions and different exposure times; it does not establish performance in other directions.

The layer spans 6.4 cells, below the advisory eight. No grid, timestep or flux-sampling refinements were included in this run. Face and oblique return remain substantial. These free-wave results do not validate preservation of a self-gravitating core.

## Recommended simulation workflow

1. Define the protected physical region and required duration. Choose the box size to leave room for the object's motion, tails and outgoing radiation.
2. Start with the polynomial if direct core damping must be excluded. Keep the protected region inside L/2 − w in every coordinate, with a buffer. For tanh, evaluate the rate throughout that region.
3. Resolve and calibrate the layer. Eight cells is an advisory starting point, not a guarantee. Sweep width and strength at relevant wavelengths and speeds, beginning with face incidence and then other directions.
4. Enable absorption with the symmetric scheme. Refine grid, timestep and diagnostic sampling independently. The tested width 4 and strength 0.5 are not a validated production recommendation.
5. Check the actual self-gravitating object, both unperturbed and radiating, against matched undamped and suitable larger-box controls. Compare core mass, central density, phase and scientific observables. Removing exterior mass can change gravity without direct core damping.
6. Save configuration, mass histories and sufficient field outputs. Review remaining plus absorbed mass, return and interior errors together. Use configurable advisory warnings; do not equate passing balance with physical validation.

See [saved outputs and mass accounting](../temporal-evolution/absorbing-boundaries.md#what-is-saved-and-how-mass-is-accounted-for), [warning definitions](../temporal-evolution/absorbing-boundaries.md#advisory-warnings-and-user-controlled-tolerances), and the [broader experiment review](absorption-workflow-review.md).

Absorption leaves the gravitational solver periodic. Isolated Poisson boundaries are a separate future feature.

## Provenance

Local data are under `runs/workflows/absorber_incidence_3d/`: settings, plan, summary, thresholds, warnings, case histories and final complex-field planes. These generated runs need not be available in a clean checkout; the tables and downloadable reports preserve the reviewed summary. Profile equations come from [absorber.py](../../euskera/evolution/absorber.py).
