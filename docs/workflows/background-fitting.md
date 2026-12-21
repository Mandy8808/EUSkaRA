# Construct a radial background

**English** · [Español](../es/workflows/background-fitting.md)

Choose the method according to the data you have. All three functions in `euskara.backgrounds.solvers` use [background units](../theory/conventions.md) and return a `BackgroundResult`.

| Available data | Function | What it checks |
| --- | --- | --- |
| Central amplitudes, nodes and potential brackets | `shooting` | Field and derivative crossings out to the requested radius |
| Seed, amplitudes and outer radius | `fitting` | Outer field residuals after Newton correction |
| Approximate profiles and one constraint per component | `collocation` | Equations, boundary values, particle numbers and branch |

## From shooting to fitting

This example solves for two fields in a common gravitational potential. The brackets bound the central values of $u_i=E_i-V$. The solver reports energies in the exterior vacuum gauge.

```python
from euskara.backgrounds import solvers

a = [0.28, 0.25]
nodes = [0, 1]
seed = solvers.shooting(a, nodes, [[0.001, 2.0]] * 2, r_max=20.)
seed.validate()
fit = solvers.fitting(initial=seed, tol=1e-10)
fit.validate()
print(fit.summary())
```

If shooting exhausts its budget it returns a partial seed with `converged=False`. Check the radius and `residuals` before using it. To start Newton directly, supply `amplitudes`, `potentials`, `nodes` and `r_max` instead of `initial`. Pass increasing intermediate radii via `radii` to extend the domain gradually.

## Collocation constraints

For each occupied component prescribe its amplitude or its particle number. Use `None` for the free entries. You can supply all numbers via `particle_numbers` or specify a total and positive fractions summing to one. Continuation follows the branch through intermediate fraction vectors.

```python
fixed = solvers.collocation(fit, nodes=nodes, r_max=20., amplitudes=a)
number = solvers.collocation(
    fit, nodes=nodes, r_max=60., total_particles=43.5,
    fractions=[0.4, 0.6], continuation=[[0.2, 0.8], [0.3, 0.7]],
)
mixed = solvers.collocation(
    fit, nodes=nodes, r_max=60., amplitudes=[number.central_amplitudes[0], None],
    particle_numbers=[None, 26.1],
)
for result in (fixed, number, mixed):
    result.validate()
    print(result.particle_numbers, result.nodes, result.energies)
```

At $R=60$ and $N=43.5$, the solution has $N_x=17.4$, $N_y=26.1$ and energies near −0.457303 and −0.264058. The mixed constraint reproduces that state. The first call uses different amplitudes and radius. Compare methods at equal radius and repeat on a larger domain to estimate truncation effects.

To start collocation from sampled data, supply a mapping of `r`, `profiles`, `derivatives`, `potential`, `potential_derivative` and `energies`. Field arrays have shape `(components, radii)`. If mesh refinement fails, inspect the seed and reduce the step between targets. Node counts are checked after each solve because collocation can change branches.

## Active fields

Shooting and Newton preserve the indices of zero fields. Include only occupied components in collocation. For single-field radial polarization use `gamma=1` and multiply by the radius to reconstruct the physical amplitude. Set self-interaction with `Lambda`.

## Diagnostics and files

`summary()` reports amplitudes, energies, residuals and masses. `history` records shooting trials, Newton residuals and conditioning, or continuation stages. `plot()` shows physical fields and potential. `save(path)` and `solvers.BackgroundResult.load(path)` use numeric NPZ files with JSON metadata. These files remain in background units. Apply the documented conversion before evolution.

## Matching to the asymptotic tail

Use `result.to_profile()` when the numerical domain covers the required cutoff. To extend it, set `outer_radius` in background units. A finite-domain fit imposes $f_i(R)=0$. Normalizing the tail at that zero would erase it.

In the vacuum gauge $V\simeq-B/r$ with $B=\sum_i N_i/(4\pi)$ from all fields combined. Neglecting local self-interaction in the low-density region gives the exterior equation

$$
f_i''+\frac{2(1+\gamma)}r f_i'+\left(E_i+\frac{B}{r}\right)f_i\simeq 0.
$$

Substituting $r^{p_i}e^{-k_i r}$ and cancelling the constant and $1/r$ terms gives $k_i=\sqrt{-E_i}$ and $p_i=B/(2k_i)-1-\gamma$. Each bound energy is negative. Normalizing at $a$ retains the field sign.

$$
L_i(r)=f_i(a)\exp[-k_i(r-a)]\,(r/a)^{p_i}.
$$

This power times an exponential is the leading term. To solve the exterior equation at finite radii, set $z=2k_i r$ and $f_i=e^{-k_i r}u(z)$. The resulting equation is $zu''+(2+2\gamma-z)u'+p_i u=0$. Matching uses the decaying branch expressed through Tricomi's function $U$.

$$
T_i(r)=f_i(a)e^{-k_i(r-a)}
\frac{U(-p_i,2+2\gamma,2k_i r)}{U(-p_i,2+2\gamma,2k_i a)}.
$$

Since $U(-p,b,z)\sim z^p$, the leading term is $L_i$. The derivative follows from $\partial_z U(-p,b,z)=p U(1-p,b+1,z)$.

1. Choose $a$ beyond the last node where the physical field is falling in magnitude. The default is `match_radius=0.72*R` rounded up to a grid point. The endpoint $b$ lies approximately halfway between $a$ and $R$ on that mesh.
2. On $[a,b]$ use $s=(r-a)/(b-a)$ and $w=s^2(3-2s)$. The field is $F_i=(1-w)f_i+wT_i$. The derivative includes $w'(T_i-f_i)$. Since $w'$ vanishes at both ends, the field and its first derivative join continuously. Use the same weight for the potential and $-B/r$.
3. Keep the numerical solution below $a$ and use the analytic tail beyond $b$. `tail_points` controls the extra points beyond $R$. The radial factor $r^\gamma$ enters when constructing physical amplitudes.

The implementation checks nodes and requires $|f_i'(a)/f_i(a)-T_i'(a)/T_i(a)|\leq0.1 k_i$ for each occupied field. Each relative change in $N_i$ must be at most `mass_rtol`, which defaults to $10^{-6}$. A failed check rejects the join. Vary $a$ and enlarge the integration domain when needed. Increasing only the export radius leaves the numerical solution unchanged.

### Reproducible example

The [matching notebook](../../notebooks/backgrounds/05_asymptotic_matching.ipynb) uses the second multifrequency configuration with amplitudes $(0.145,0.23)$, nodes $(0,1)$, $R=60$ and $N_y\simeq35.097824$. The table shows $\Delta N_y$ relative to this numerical solution. The first three rows use the same starting and final radii.

| Calculation | Start | Final radius | Change in $N_y$ |
| --- | ---: | ---: | ---: |
| Former slope without the grid spacing | 32.985 | 132.985 | $+6.33\times10^{-3}$ |
| Corrected local slope | 32.985 | 132.985 | $+2.30\times10^{-6}$ |
| Smooth matching | 32.985 | 132.985 | $+5\times10^{-12}$ |
| Default smooth matching | 43.2 | 140 | $+3\times10^{-12}$ |

**Comparison with the previous archive.** For entry 1 of `profiles_multifrequency.npz`, integrating $4\pi r^2 f_y^2$ by Simpson's rule on each mesh gives $N_y=34.654009$ in the previous archive and $35.097824$ in the regenerated file. The 1.28% change includes recomputing the background and resampling. To isolate the tail, compare the same background before and after matching. Extending from $R=60$ to $150$ gives $\Delta N_y\simeq 2.92\times10^{-12}$. Solving again through $R=90$ with tolerance $10^{-9}$ changes $N_y$ by $-1.16\times10^{-8}$ relative to the unextended background. This entry seeds the separate $N=43.5$ problem whose solution has $N_y=26.1$.

**Independent amplitude check.** Solving out to $R=90$ gives $f_y(60)\simeq-1.59231\times10^{-9}$. When normalized at $a=43.2$, the relative error at $r=60$ is 7.5 % with $L_y$ and about three parts per million with $T_y$. This region contributes little to the integrated mass. A small change in $N_i$ alone cannot establish local accuracy. The last digits of $\Delta N_y$ depend on quadrature.

`extend(..., met=1)` estimates the slope of $\log|r^{1+\gamma} f|$ between two samples, dividing by $\Delta r$. `met=2` normalizes the tail using the same $k_i$ computed from $E_i$. Both low-level routines join at one point. Use `to_profile` or `export_profile` for the smooth transition and its checks.

### Prepare initial conditions

The example writes one configuration with an inactive third component. A temporary directory protects the reference data.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from euskara.backgrounds import load_profile, solvers

a = [.145, .23]
seed = solvers.shooting(a, [0, 1], [[.001, 2.]]*2, r_max=16.)
seed.validate()
fit = solvers.fitting(seed, radii=[16, 18, 20], r_max=22., tol=1e-9)
result = solvers.collocation(fit, nodes=[0, 1], amplitudes=a, r_max=60., tol=1e-8)
with TemporaryDirectory() as folder:
    path = Path(folder) / "two_frequencies.npz"
    result.export_profile(path, outer_radius=140., components=3, units="evolution")
    profile = load_profile(path)
print(profile.tail, profile.betas, profile.particle_numbers)
tables = profile.sample(dr=.002, cutoff=30.)
assert tables.shape == (3, 15001)
```

`load_profile` returns a `RadialProfile` in evolution units by default. Both `match_radius` and `outer_radius` and diagnostics in `profile.tail` always use background units. The reader applies $r_E=r_B/\sqrt{2}$, $\psi_E=r_B^\gamma f_B/\sqrt{2\pi}$ and $\lambda_E=4\pi\Lambda$ once. It preserves energies and potential. `sample` returns one table per component at the requested spacing without extrapolation.

- `result.save(path)` stores a solver checkpoint. `result.export_profile(path)` creates a numeric NPZ with `r`, `profiles`, `betas` and explicit units. Replacing an existing file requires `overwrite=True`. Omitting `outer_radius` keeps the original domain.
- Earlier unlabelled numeric `r/profiles/betas` files use evolution units. Request `units="background"` to recover physical amplitudes in background units.
- From the project root, `load_profile("profiles/profiles_multifrequency.npz", index=1, trusted=True)` reads the second reference configuration. Different meshes use the union of knots within their common support. Historical multifield archives assume zero coupling. Only use `trusted=True` with known files because these archives deserialize Python objects.
- Shooting identifies a branch. Exporting a seed alone does not establish equilibrium. Refine the seed and check sensitivity to $R$ before interpreting an evolution.

See the [numerical method](../methods/boundary-value-method.md) and the runnable examples.

- [Shooting](../../notebooks/backgrounds/01_shooting_method.ipynb)
- [Sensitivity fitting](../../notebooks/backgrounds/02_fitting_method.ipynb)
- [Collocation and mixed constraints](../../notebooks/backgrounds/03_collocation_method.ipynb)
- [Method comparison](../../notebooks/backgrounds/04_solver_comparison.ipynb)
- [Original fixed-N example](../../notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb)

### Reference profiles for evolution

The four regenerated collections retain their original filenames and array
layouts. Those collections and `three_frequencies_012.npz` use matched tails
through $R=150$ in background units. The three-frequency simulation loads
the latter file with occupied node counts $(0,1,2)$. The fixed-mass example
`multifrequency_N43p5_fraction0p6.npz` starts from the second configuration
in `profiles_multifrequency.npz` and retains its own numerical solution through
$R=60$ without adding a tail. Its companion JSON records masses and residuals.
Use the same background file for the spectral calculation and the evolution.
