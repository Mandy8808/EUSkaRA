# Mathematical conventions and the PDF manual

**English** · [Español](../es/theory/conventions.md)

The [English mathematical manual](../../references/EUSkaRA_manual_en.pdf), with
its [versioned LaTeX source](../../references/euskara_manual_en.tex), explains the
implemented equations continuously. Use the [code guide](../code-guide/index.md)
for executable examples, array contracts and extension recipes. The original
[SP derivation](../../references/SP_system.pdf) remains complementary reading.

## Keep the three conventions distinct

| Pipeline | Relevant convention | Implementation |
| --- | --- | --- |
| Evolution | `i*dpsi/dt = (-Laplacian/2 + phi + lambda_value*rho/2)*psi`, `rho = sum(abs(psi)**2)` | [Integrators](../../euskara/evolution/integrators/pkp.py) |
| Radial backgrounds | Reduced amplitudes `f`, physical radial amplitude `s = r**gamma*f`, effective potential `u = E - phi_B`; density coupling `LambT` | [Radial systems](../../euskara/backgrounds/systems.py) |
| Spectral perturbations | Independent `lambda_n`, `lambda_s`, polarization and angular sector; solver eigenvalue `mu` corresponds to exponent `Lambda = i*mu` | [Operators](../../euskara/spectral/operators.py), [eigensolver](../../euskara/spectral/eigensolver.py) |

Evolution solves `Laplacian(phi_self) = 4*pi*rho` in free space. The periodic
zero-mode prescription instead uses `4*pi*(rho - mean(rho))` and fixes mean
potential to zero. VGF changes the gravitational boundary condition; the
kinetic FFT still uses the periodic computational box.

For the compatible density-dependent radial sector and the notebook scaling:

```text
r_E      = r_B / sqrt(2)
psi_E    = r_B**gamma * f_B / sqrt(2*pi)
phi_E    = E_B - u_B
E_E      = E_B
lambda_E = 4*pi*LambT
M_E      = M_B / (2*pi*sqrt(2)**3)
```

The total particle number scales as $N_E=N_B/(4\pi\sqrt{2})$. The factor
accounts for both the squared amplitude and the volume element. To target
$N_E$ for an [ℓ-boson multiplet](../workflows/background-fitting.md#ell-boson-backgrounds),
pass $N_B=4\pi\sqrt{2}\,N_E$ to `total_particles`.

Reconstruct the angular field as appropriate to the model before using a
reduced radial profile. This bridge does not implement the full general vector
interaction in the evolution integrator. The manual derives the more general
length rescaling and distinguishes continuous scaling from radial table lookup,
truncation, finite-domain tails and discrete quadrature.

`massVal` takes density, without another square. `Npar` takes wave amplitude.
The frequency estimate `energEng` is not the total energy functional of an
arbitrary field. Physical-unit conversions require an explicit amplitude
normalization and choice of length scale; the API does not attach units.

## Checks behind the correspondence

- [Theory convention tests](../../tests/test_theory_conventions.py) substitute
  the actual radial ODE derivatives into the transformed stationary and Poisson
  equations for different couplings, component counts and length scales. They
  also verify the radial mass conversion, including `gamma=1` reconstruction.
- [Phase tests](../../tests/test_evolution_phase_convention.py) compare numerical
  evolution with analytic phases, including both FFT backends in `ciencia`.
- [Mass tests](../../tests/test_radial_mass.py) check the density-input contract
  against analytic radial integrals.
- [Scientific regression tests](../../tests/test_scientific_regressions.py) and
  [spectral numerical tests](../../tests/test_spectral_numerics.py) check energy,
  momentum, sector assembly, differentiation and eigenvector residuals.

These checks cover coefficient consistency and small numerical cases. Physical
convergence still requires varying resolution, domain, timestep and boundaries.
See the [audit record](../reports/documentation-code-audit-2026-10-07.md) for
the executed checks and the [PDF build instructions](../../references/README.md).
