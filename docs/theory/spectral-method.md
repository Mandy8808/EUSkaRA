# Spectral method and stability

**English** · [Español](../es/theory/spectral-method.md)

## Scope

[Free scalar multiplets](#ell-boson-equations) use orbital channels.
The vector perturbation formulation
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
| Channels by parity | [spectral.ell_boson](../../euskara/spectral/ell_boson.py) |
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

<a id="ell-boson-equations"></a>

## Free scalar multiplets

Use [Eqs. 74–81 of arXiv:2310.18405](https://arxiv.org/html/2310.18405#S5.E74).
For a complete multiplet set $\sigma=r^\ell f$, $u=E_B-\Phi_B$ and
$(a_L,b_L)=r(A_L,B_L)$. At fixed $J$ use $|J-\ell|\le L\le J+\ell$.
Both coefficients vanish at $0,R$. With time dependence $e^{\lambda t}$
the radial equations are

$$
\begin{aligned}
D_L &= \partial_r^2+u-\frac{L(L+1)}{r^2}, &
G_J &= \left(\partial_r^2-\frac{J(J+1)}{r^2}\right)^{-1}, \\
c_L &= \sqrt{\frac{2L+1}{2J+1}}\,\langle L0,\ell0\mid J0\rangle, &
Z_{LL'} &= c_L c_{L'} .
\end{aligned}
$$

$$
\begin{aligned}
 D_L b_L &= -i\lambda a_L, \\
 D_L a_L-2\sigma c_L\,G_J\left[\sigma\sum_{L'}c_{L'}a_{L'}\right]
 &= -i\lambda b_L .
\end{aligned}
$$

The even sector has $\ell+J+L$ even. Its angular coupling has rank one,
so a single $G_J$ suffices for all channels. In the odd sector $c_L=0$.
Each $-D_L$ is a real self-adjoint radial Hamiltonian in the continuum.
A level $\epsilon$ generates $\lambda=\pm i\epsilon$. For $J\le 2\ell$
the channel $L=\ell$ admits $a_L=0$ and $b_L=r\sigma$, with all other
channels zero. This stationary mode has the parity of $J$. A finite box and
numerical errors can split it near zero. The low even $J=1$ translation
mode also depends on the outer boundary.

The matrix problem returns $\lambda=i\mu$. The background convention
`en = 2 E_B` applies only to the energy. Rescaling from AGS by $s$ gives
$r=r_{\rm AGS}/s$ and $\lambda=s^2\lambda_{\rm AGS}$. See the
[worked example and checks](../spectral-stability/index.md#ell-boson-spectrum).
