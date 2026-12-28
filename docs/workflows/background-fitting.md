# Construct a radial background

**English** · [Español](../es/workflows/background-fitting.md)

Choose the method according to the data you have. All three functions in `euskara.backgrounds.solvers` use [background units](../theory/conventions.md) and return a `BackgroundResult`.

| Available data | Function | What it checks |
| --- | --- | --- |
| Central amplitudes, nodes and potential brackets | `shooting` | Field and derivative crossings out to the requested radius |
| Seed, amplitudes and outer radius | `fitting` | Outer field residuals after Newton correction |
| Approximate profiles and one constraint per component | `collocation` | Equations, boundary values, particle numbers and branch |

For a single field, pass the validated result to [ProcaBackground](../spectral-stability/index.md#proca-background).
Choose `"linear"` or `"circular"` for $\gamma=0$, or `"radial"` for $\gamma=1$.
For a larger spectral domain, first extend the solution with `result.to_profile(outer_radius=...)`.
The radial case converts $f$ to $\sigma=rf$ once. Supply both couplings if the spin interaction is present.

For a multifrequency Proca background, pass a validated result directly to [MultifrequencyBackground](../spectral-stability/index.md#multifrequency-background). The adapter retains the common potential even for rows with zero amplitude.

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

To bracket the cutoff, `sample` includes the first node at or beyond it. If that node exceeds the domain, adjust `dr` or extend the background before sampling. See [3D initialization](../simulations.md#sampling-radial-amplitudes).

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

<a id="ell-boson-backgrounds"></a>

## Free ℓ-boson stars

Choose a nonnegative integer $\ell$ and an interior node count $n$.
One radial profile $\sigma=r^\ell f$ and a common stationary energy $E_B$
describe the multiplet. The initializer multiplies $\sigma$ by
$\sqrt{4\pi/(2\ell+1)}\,Y_{\ell m}$. Summing the densities gives $\rho_B=\sigma^2$.
In [background units](../theory/conventions.md), $u=E_B-\Phi_B$ and

$$ f''+\frac{2(\ell+1)}r f'=-u f,\qquad
u''+\frac2r u'=-r^{2\ell}f^2,\qquad N_B=4\pi\int r^2\sigma^2\,dr. $$

The numerical problem uses $f'(0)=u'(0)=0$, $u(0)=1$ and $f(R)=0$.
Exclude the geometric zero at the origin for $\ell>0$ and the imposed outer
zero from the node count. The vacuum gauge gives $E_B=u(R)+Ru'(R)<0$.

| `normalization` | Constraint | Use |
| --- | --- | --- |
| `"natural"` | $u(0)=1$ | Default solver scale |
| `"ags"` | $N_B=4\pi(2\ell+1)$ | Compare with [AGS](https://github.com/Mandy8808/Papers-numerical-implementation/tree/2a09310a0ece9e932e954798621b1e84468a7dec/AGS_ell_boson) |
| `"particles"` | $N_B=$ `total_particles` | Compare branches at fixed total number |

**Units of `total_particles`.** This argument sets the multiplet total in
background units ($N_B$). To target $N_E$ in evolution units, use
$N_B=4\pi\sqrt{2}\,N_E$. For example, $N_E=43.5$ requires
`total_particles=4*np.pi*np.sqrt(2)*43.5` ($N_B\simeq773.061631$).
In the example below, `total_particles=43.5` gives $N_E\simeq2.447735$.
`to_profile(units="evolution")` already applies the conversion to the profile.

```python
from euskara.backgrounds import solvers

b = solvers.ell_boson(2, nodes=1)
ags = solvers.normalize_ell_boson(b, "ags")
fixed = solvers.normalize_ell_boson(b, "particles", total_particles=43.5)
print(b.nodes, b.energies[0], ags.ags_energy, fixed.total_particles)

profile = b.to_profile(outer_radius=2*b.r[-1])
model = profile.to_ell_boson(dr=0.002, cutoff=10.)
field_components = 2*b.ell + 1
```

Select a scale during the solve or change it afterwards without repeating the
integration. For $\sigma_s(r)=s^2\sigma(sr)$, $N_s=sN_B$ and $E_s=s^2E_B$.
`energies[0]` reports $E_B$ in the selected scale. `ags_energy` always
returns the article quantity `en`, equal to $2E_B$ in AGS units.

`method="shooting"` bisects $f(0)$. `"fitting"` refines this estimate using
sensitivities. The default `"collocation"` solves on a larger domain for tail
matching. Use the same `r_max` in natural units for method comparisons.
Rescaling changes the returned radius. Residuals and history refer to the
original solve. At high $\ell$ or $n$, check nodes, energy and flux as you
vary `r_max`, `points` and `tol`. Floating-point precision limits the usable range.

**Transfer to 3D.** `profiles[0]` stores $f$. `to_profile` reconstructs
$\sigma$ and its derivative before unit conversion. Matching uses radii of the
rescaled background and checks the change in $N_B$. If the Tricomi evaluation
loses numerical range, the solver integrates the logarithmic slope of the
decaying solution inwards. `export_profile` and `load_profile` preserve $\ell$
and one profile. Both `dr` and `cutoff` are in evolution units. Set `Plim=cutoff`
and `lambda_value=0.`. Compare the grid norm with $N_E=N_B/(4\pi\sqrt2)$.
Each harmonic carries $N_E/(2\ell+1)$ in the continuum.

See the [normalization example](../../notebooks/backgrounds/06_ell_boson_backgrounds.ipynb)
and the [tail and 3D evolution example](../../notebooks/backgrounds/07_ell_boson_3d.ipynb).
Use the radial solution to compute [spectra by parity](../spectral-stability/index.md#ell-boson-spectrum).
