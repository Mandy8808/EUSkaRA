# Understanding and extending EUSkaRA

**English** · [Español](../es/code-guide/index.md)

[Documentation home](../index.md) · [API policy](../api-policy.md)

Read this guide to trace data from an input configuration to numerical results.
The [API inventory](../api-inventory.md) is the lookup reference for individual
functions; these pages explain how the important functions work together.

The [complete experiment](../../notebooks/workflows/00_complete_scientific_workflow.ipynb) follows one nodeless Proca star
through all three calculations. See the [worked example](../workflows.md#complete-experiment)
to reproduce the density spectrum and core budget.

| Task | Walkthrough | Result |
| --- | --- | --- |
| Construct a radial background | [Background pipeline](backgrounds.md) | Radial amplitudes and background potentials |
| Analyse linear perturbations | [Spectral pipeline](spectral.md) | Eigenvalues, eigenvectors and residuals |
| Evolve a three-dimensional field | [Evolution pipeline](evolution.md) | Saved fields, diagnostics and run metadata |
| Add functionality | [Extension guide](extensions.md) | Model, observable, output or numerical method integrated into its consumers |

```mermaid
flowchart LR
    B[Radial equations and boundary conditions] --> P[Sampled background]
    P --> I[Interpolation and background conventions]
    I --> S[Spectral operators and modes]
    P --> M[Initial model on a cubic grid]
    A[Analytic initial model] --> M
    M --> E[Time integration]
    E --> O[Saved results]
    O --> R[Analysis and visualization]
```

These are related pipelines, not three mandatory stages of every experiment.
A Gaussian evolution does not require shooting or a spectral calculation.
Conversely, computing a spectrum does not run a three-dimensional evolution.
Interpolation, scaling and potential conventions must be checked at the bridges;
the background `u` variable is not automatically the evolution potential `phi`.

## Conventions to carry between functions

Use the dimensionless/code units of the selected scientific problem. The API
does not attach units or convert physical inputs. See the scientific sections
for normalization and scaling; do not infer equality of background and evolution
couplings solely from similar parameter names.
The [mathematical manual](../../references/EUSkaRA_manual_en.pdf) derives these
conventions and the radial-to-evolution conversion; its
[verification guide](../theory/conventions.md) links the numerical checks.

`C` below means the number of field components, `N` the cubic-grid resolution,
`m` the number of radial samples, and `S` the number of saved samples. Spatial
axes follow `(x, y, z)`; a component axis precedes them. Densities are real;
wavefunctions and eigenvectors can be complex. Density is formed as
`sum(abs(psi)**2, axis=0)`, preserving interference within each component but
not adding cross terms between independent components.

`massVal` takes density and applies its radial weight. `Npar` takes a
wavefunction and squares its magnitude. These are different input contracts.
Neither automatically supplies a conversion to a physical mass unit.

## Reading source and validating examples

Each walkthrough links the implementation responsible for a stage, states the
important return contracts and contains one complete small Python example.
From the repository root, execute the examples with the interpreter where
EUSkaRA is installed:

```bash
python scripts/run_code_guide.py
```

By default the runner executes the actual Python fences from the three pipeline pages
and four extension tutorials in both languages, each in a separate process. Use `--language en` or
`--language es` to select one edition. Use `--section extensions` or
`--section pipelines` to select a group. Evolution writes into a temporary directory and reads its
results before cleanup. It does not execute research notebooks or write into
existing runs. The small examples check array contracts, finite values and
numerical invariants/residuals; their parameters do not constitute a physical
convergence study. To test the NumPy fallback, repeat the command in an
environment without pyFFTW.

For changing code, consult the [development checks](../development.md), the
[API levels](../api-policy.md) and [compatibility migrations](../migration.md).
The [architecture](../architecture.md) describes module organization; the
walkthroughs here describe the data passed through it.

## Worked extension tutorials

- [Initial model](tutorials/new-model.md).
- [Time integrator](tutorials/new-integrator.md).
- [Gravitational boundary](tutorials/new-gravity-boundary.md).
- [Absorbing profile](tutorials/new-absorber-profile.md).
