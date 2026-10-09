[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Stationary solutions

**English** · [Español](../es/stationary-solutions/index.md)

Construct radial background profiles, select a solution family and evaluate
physical quantities before using the profile in a stability or evolution study.

The [background code walkthrough](../code-guide/backgrounds.md) explains state
ordering, shooting, profile returns and the hand-off to other pipelines.

## Quick start

Begin with the [background profile notebook](../../notebooks/workflows/background_profile.ipynb)
for radial integration, observables and plotting. This small example demonstrates
an initial-value integration; it is not a converged bound-state solution.
For solution construction, follow the [linear](../../notebooks/backgrounds/profile_linear.ipynb),
[radial](../../notebooks/backgrounds/profile_radial.ipynb), or
[multifrequency](../../notebooks/backgrounds/profile_multifrequency.ipynb) research notebook.
See the [notebook setup](../../notebooks/workflows/README.md) for dependencies.

## Theory and numerical methods

- [Background theory](../theory/background-solutions.md): equations, solution families and boundary conditions.
- [Background overview](../backgrounds.md): scientific context and module correspondence.
- [Shooting](../workflows/background-shooting.md): frequency selection and node detection.
- [Fitting](../workflows/background-fitting.md) and [boundary-value correction](../methods/boundary-value-method.md).

## Implementation

```mermaid
flowchart LR
    S[Radial equations] --> I[Integration and shooting]
    I --> P[Profile extraction]
    P -. optional correction .-> F[Fitting]
    P --> A[Asymptotic extension]
    P --> Q[Physical quantities]
```

The diagram shows the roles in profile construction; the exact order and optional
steps depend on the notebook and solution family. The links below provide a
portable navigation equivalent when a viewer does not support diagram links.

| Routine | Role | Implementation |
| --- | --- | --- |
| `system` | Radial differential equations | [Source](../../euskera/backgrounds/systems.py#L7) |
| `freq_shoot` | Frequency search | [Source](../../euskera/backgrounds/shooting.py#L20) |
| `profilesFromSolut` | Extract profile data | [Source](../../euskera/backgrounds/profiles.py#L7) |
| `fitting` | Boundary correction | [Source](../../euskera/backgrounds/fitting.py#L5) |
| `extend` | Extend the profile | [Source](../../euskera/backgrounds/asymptotics.py#L65) |
| `massVal` | Radial mass integral | [Source](../../euskera/observables/background_conserv_quant.py#L58) |
| `energEng` | Energy eigenvalue | [Source](../../euskera/observables/background_conserv_quant.py#L11) |

## Physical quantities: definition and calculation

For radial samples `r` and summed squared profile amplitudes `sigtot`, `massVal`
computes

$$M = \mathrm{fac}\int_{r_{min}}^{r_{max}}r^{2(\gamma+1)}\,\mathrm{sigtot}(r)\,dr.$$

The default factor is $4\pi$. All public `massVal` imports use this density
contract: pass `np.abs(s)**2` for one amplitude, or the sum of squared magnitudes
for independent components. The reduced radial-polarization representation uses
$\gamma=1$ (physical amplitude $r s(r)$); already physical density uses
$\gamma=0$, including density computed from an already converted radial field.
The default integration interpolates the samples and uses adaptive quadrature;
Use `integrationMetho="simpson"` or `"trapezoid"` for sampled quadrature
(`"trapz"` is a supported alias). Unknown methods are rejected. See
[migration](../migration.md#radial-mass-one-density-contract) for root/tools calls
that previously passed amplitudes. This is a finite-domain
integral, so changing the outer radius and resolution is part of validation.

`energEng` evaluates $V_0-\int r^{2\gamma+1}\mathrm{sigtot}(r)\,dr$
over the supplied radial interval. This energy eigenvalue is distinct from the
energy functional implemented by `Tf`, `Ff` and `EnFuncion` in the same module.

## Validation and next steps

Check boundary behaviour, node count and convergence with radial extent and
resolution. The [background fitting tests](../../tests/test_background_fitting.py)
check correction behaviour; the [scientific workflow tests](../../tests/test_scientific_workflows.py)
provide additional small numerical checks.
Continue to [spectral stability](../spectral-stability/index.md) or use an appropriate
profile to construct initial data for [temporal evolution](../temporal-evolution/index.md).
