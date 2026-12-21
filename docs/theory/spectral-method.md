# Spectral method and stability

**English** · [Español](../es/theory/spectral-method.md)

## Scope

The spectral formulation used for radial operators and perturbation spectra
follows [arXiv:2512.04376](https://arxiv.org/pdf/2512.04376). It is not the
same operation as constructing a background profile with shooting or fitting.

The spectral workflow takes a background as input, discretizes radial
operators with Chebyshev points, builds the perturbation blocks and solves an
eigenvalue problem.

## Computational flow

```mermaid
flowchart LR
    Profile[Background profile]
    Grid[Chebyshev grid]
    Operators[Radial operators]
    Blocks[Polarization blocks]
    Spectrum[Eigenvalues and modes]

    Profile --> Grid
    Grid --> Operators
    Operators --> Blocks
    Blocks --> Spectrum
```

## Code correspondence

| Scientific role | EUSkaRA module |
| --- | --- |
| Chebyshev points and differentiation matrices | [`spectral.chebyshev`](../../euskara/spectral/chebyshev.py) |
| Background radial operators | [`spectral.operators`](../../euskara/spectral/operators.py) |
| Polarization and multifrequency blocks | [`spectral.blocks`](../../euskara/spectral/blocks.py) |
| Eigenvalue assembly and solution | [`spectral.eigensolver`](../../euskara/spectral/eigensolver.py) |
| Eigenvalue organization | [`spectral.analysis`](../../euskara/spectral/analysis.py) |
| Spectral plots | [`visualization.spectral_plot`](../../euskara/visualization/spectral_plot.py) |

The public numerical entry points are:

```python
from euskara.spectral import LamJval, backgroundOper, cheb, spectrum
```

## Interpretation

The eigenvalues describe linear perturbation modes around a previously
constructed background. The spectral calculation therefore belongs after the
background workflow and before any interpretation of stability. It does not
replace the radial solver and it does not fit the background data.


For the `exp(lambda*t)` convention, growth and oscillation are independent.
See [shared mode classification](../spectral-stability/index.md#shared-mode-classification)
for thresholds and overlapping masks. When varying resolution or domain size,
[match eigenvalues](../spectral-stability/index.md#matching-eigenvalues-across-runs)
within each angular sector before estimating relative changes.

For a radial and poloidal mixture, see the
[eigenvector example](../spectral-stability/index.md#mode-components-and-eigenvectors)
and [resolution comparison](../spectral-stability/index.md#comparing-mode-reports).
The [manual](../../references/EUSkaRA_manual_en.pdf) explains the radial
normalization and time reconstruction.
