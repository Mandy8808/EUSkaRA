# Boundary-value numerical method

**English** · [Español](../es/methods/boundary-value-method.md)

## Reference

The iterative boundary-value methodology implemented by the background
helpers is described in [arXiv:2208.13221](https://arxiv.org/pdf/2208.13221).
That paper discusses shooting formulations, Newton-type corrections and the
linear algebra used to enforce conditions at the far boundary.

This reference is a numerical-method reference. It does not define the
physical background equations; those are documented in
[Background solutions](../theory/background-solutions.md).

<a id="two-distinct-operations"></a>

## Three complementary methods

### Shooting

Shooting takes the midpoint of each central potential interval. It monitors zeros and turning points per active field and preserves the indices of empty fields. The first excess crossing stops a trial. The corresponding bracket is updated before reintegration. Reaching the requested radius on the selected branch provides a seed.

### Fitting

Newton correction fixes central amplitudes and adjusts central potentials. For $C$ fields the augmented system contains $4C(C+1)$ variables. Each sensitivity block starts with a unit derivative for its own central potential.

## Fitting iteration

The solver measures the residual at the requested radius and solves $J\delta c=-F$. It halves the update when the full step increases the residual. The low-level function accepts each absolute boundary error at or below `tol + residual_rtol * abs(target)`. The high-level target is zero outer fields. Truncated integration, nonfinite sensitivities, a singular matrix, stagnation and iteration exhaustion produce explicit errors.

## Collocation

The third option uses [solve_bvp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_bvp.html) with unknown parameters $E_i$. It integrates a common potential with $u_i=E_i-V$ and represents the singular term through the matrix `S`. Each field adds a cumulative integral.

$$
I_i'(r)=r^{2+2\gamma}f_i^2,\qquad I_i(0)=0,\qquad N_i=4\pi I_i(R).
$$

$$
f_i'(0)=V'(0)=0,\qquad f_i(R)=0,\qquad V(R)+R V'(R)=0.
$$

For $C$ occupied components there are $3C+2$ functions and $C$ energies. The $4C+2$ conditions include one choice per component, fixing $f_i(0)$ or $N_i$. The outer condition approximates decay at finite radius. Check radius sensitivity and repeat at higher resolution. The solver cross-checks masses with Simpson quadrature and audits nodes at two resolutions with three relative thresholds.

See the [three-method workflow](../workflows/background-fitting.md).
