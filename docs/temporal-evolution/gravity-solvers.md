[Temporal evolution](index.md) · [Absorbing boundaries](absorbing-boundaries.md)

# Modular gravitational potential solvers

Both time integrators use the same prepared self-gravity solver. The configuration
selects the physical boundary and numerical method independently of absorption:

```python
from euskera import EvolutionConfig

config = EvolutionConfig(
    gridlength=12, resol=32,
    potential_boundary="isolated",
    potential_solver="vgf",
    potential_backend="auto",  # pyFFTW when installed, otherwise NumPy
)
# Pass evolution_config=config to euskera.evolve(...).
```

Defaults are `potential_boundary="periodic"`, `potential_solver="auto"` and
`potential_backend="auto"`. The auto method selects periodic or VGF according to
the boundary; the auto backend uses pyFFTW if installed, otherwise NumPy. Explicit
pyFFTW selection requires the optional package. Run metadata and parameters record
the resolved method and backend. Legacy simulation_parameters_update mappings
also accept these three keys.

Boundary, method and FFT backend answer different questions:

| Setting | Meaning | Supported values |
| --- | --- | --- |
| `potential_boundary` | Physical gravitational boundary condition | `periodic` (default), `isolated` |
| `potential_solver` | Algorithm for that boundary condition | `auto` (default), `periodic`, `vgf` |
| `potential_backend` | Library executing the FFTs | `auto` (default), `numpy`, `pyfftw` |

The implemented boundary/method pairs are periodic/periodic and isolated/vgf.
`potential_solver="auto"` chooses the matching method. James and
Hockney–Eastwood are future extensions, not selectable implementations.

| FFT backend selection | pyFFTW installed | pyFFTW absent |
| --- | --- | --- |
| `auto` | Use pyFFTW | Use NumPy |
| `numpy` | Use NumPy | Use NumPy |
| `pyfftw` | Use pyFFTW | Raise an ImportError |

VGF uses this choice for both kernel preparation and subsequent updates.
pyFFTW is optional; `auto` does not require it.

## How Upotential connects to gravity

`evolve` constructs one solver before the initial potential evaluation and passes
that same object to every subsequent Upotential call, including after absorption.
The solver retains its prepared state between calls.

Time-integration choices are grouped in `evolution/integrators/`, while gravity
methods are grouped in `evolution/gravity/`. Both the conservative and absorbing
integrators call the same potential adapter. See the
[evolution layout](../architecture.md#evolution-organization).

```mermaid
flowchart TD
    C["EvolutionConfig: boundary, method, backend"] --> F["Factory: create one solver per run"]
    F --> S["Prepared PeriodicSolver or VGFSolver"]
    E["Evolution: component densities"] --> U["Upotential: sum component densities"]
    S --> Q["solver.solve: calculate self-gravity"]
    U --> Q
    Q --> A["Upotential: add prescribed central potential"]
    A --> R["Return total potential and density to evolution"]
```

The responsibilities are:

| Module | Responsibility |
| --- | --- |
| [potential.py](../../euskera/evolution/potential.py) | Component summation, solver delegation, central gravity and legacy return conventions. |
| [gravity/factory.py](../../euskera/evolution/gravity/factory.py) | Validate and construct the chosen solver. |
| [gravity/periodic.py](../../euskera/evolution/gravity/periodic.py) | Single periodic kernel extracted from the original Upotential, plus its prepared wrapper. |
| [gravity/vgf.py](../../euskera/evolution/gravity/vgf.py) | Prepare and apply VGF quadrature for isolated gravity. |
| [fft_backend.py](../../euskera/evolution/fft_backend.py) | Shared backend selection and complex/real FFT plans; the old gravity path is an alias. |

Standalone legacy Upotential calls without a solver also delegate to the same
periodic kernel; there is no second periodic Poisson implementation in potential.py.

## Physical and array contract

The solver accepts the total real density on the uniform cubic grid and returns
an owned float64 potential array with the same shape. It solves in the code's
units, with G=1. The prepared solver is reusable but is not thread safe. External
central gravity is added by Upotential, rather than by the self-gravity solver.
Existing standalone Upotential calls and cached legacy FFT plan tuples remain
supported.

There is one periodic implementation: `gravity/periodic.py:periodic_poisson`.
It contains the original Upotential FFT, NumExpr division by k², zero-mode
assignment and inverse FFT. Both PeriodicSolver and legacy Upotential calls use
this kernel. PeriodicSolver prepares the standard KGrid and retains the FFTW
plan pair between updates; legacy calls use the supplied rkarray2 and plans.
Upotential handles density summation and central gravity for every solver.
Its original return convention is preserved: three values without obj, two
with obj. PeriodicSolver copies the inverse result for independent ownership;
legacy FFTW outputs can still reference a reused inverse-plan buffer.

- Periodic: solves ∇²φ = 4π(ρ − mean(ρ)), with mean(φ)=0.
- Isolated VGF: solves the free-space problem ∇²φ = 4πρ, with φ vanishing at
  infinity and density zero outside the represented box. It neither subtracts
  mean density nor discards the zero Fourier mode.

An isolated potential is generally nonzero on the box faces. Schrödinger's
kinetic FFT remains periodic; use an independently configured absorber to
attenuate outgoing waves. Removed mass no longer contributes to the potential.
Potential offsets differ between these boundary choices, so absolute phase
frequencies and gravitational energies need a consistent convention when compared.

## VGF construction and normalization

The implementation follows sections 2 and 4, equations 10 and 13 of
[Vico, Greengard and Ferrando (2016)](https://arxiv.org/abs/1604.03155).
For a cube of length L, the radius R=1.8L exceeds the source-target diameter
sqrt(3)L. It also separates the retained displacements from kernel images on
the preparation domain of period 4L.

The transform of the truncated gravitational kernel is evaluated as

```text
K_hat(k) = -2π R² sinc(R |k| / (2π))²
```

Here sinc(x)=sin(πx)/(πx); this gives the finite zero-mode value -2πR² without
cancellation near zero. Preparation evaluates this transform on a (4N)³ grid,
inverse transforms it to quadrature weights, selects signed offsets in [-N,N),
and transforms those weights into a reusable (2N)³ convolution kernel. Subsequent
solves pad density with zeros, multiply Fourier coefficients and extract the
original cube. FFT normalization already incorporates the volume scaling of the
weights; an additional dx³ multiplication would be incorrect.

The singular cell is handled by VGF quadrature weights, not by a manually chosen
softening or cell-average replacement. Fast convergence requires a smooth,
well-resolved source with a smooth zero extension. A sharp cutoff at the box
boundary reduces convergence.

Preparation and repeated updates use the same selected backend. With pyFFTW,
the preparation inverse transform on 4N uses a temporary FFTW_ESTIMATE plan.
The plan and its large arrays are released after extracting the weights. The
persistent 2N forward plan also transforms the kernel once; its result is copied
so subsequent transforms cannot overwrite the kernel. Repeated updates reuse
the 2N forward/inverse plans and density padding. With NumPy, both phases use
NumPy transforms. The auto setting falls back to NumPy when pyFFTW is absent;
only an explicit pyfftw setting requires the optional package.

### Preparation versus repeated updates

Here N is the number of grid points **per side**, not the total cell count.

| Grid | Purpose | Lifetime |
| --- | --- | --- |
| N³ | Physical density and returned potential | Throughout evolution |
| (4N)³ | Generate VGF quadrature weights | Preparation only |
| (2N)³ | Embed the convolution with zero padding | Reused for every potential update |

```mermaid
flowchart TD
    A["Resolve backend: auto, numpy or pyfftw"] --> B
    subgraph PREP["Once per solver"]
        B["Evaluate truncated kernel transform on 4N"]
        B --> C["Inverse FFT with selected backend"]
        C --> D["Extract weights for the 2N convolution"]
        D --> E["Release 4N arrays; temporary FFTW plan is not retained"]
        E --> F["Prepare persistent 2N FFT pair when using FFTW"]
        F --> G["Transform kernel on 2N; keep an independent copy"]
    end
    G --> H
    subgraph UPDATE["Every density update"]
        H["Copy new density into existing zero-padded array"]
        H --> I["Forward FFT using selected backend"]
        I --> J["Multiply by the stored kernel transform"]
        J --> K["Inverse FFT using selected backend"]
        K --> L["Extract and copy potential in the original N cube"]
    end
    L --> M["Evolution changes the field and density"]
    M --> H
```

For pyFFTW, calling the stored forward/inverse objects executes existing plans;
it does not rebuild them. The temporary 4N plan uses `FFTW_ESTIMATE` because it
executes only once. Kernel preparation also executes the persistent 2N forward
plan once. NumPy follows the same numerical flow without FFTW plan objects.

Two copies have different purposes: the stored kernel must survive reuse of the
forward FFT buffer, and each returned potential must survive reuse of the inverse
buffer. The kernel and plans are rebuilt when creating a new solver for a new
grid. This change makes backend selection consistent; it does not by itself
establish a speed improvement over NumPy.

### Memory planning

Peak preparation memory can substantially exceed steady-state memory. Resource
preflight includes a conservative additional allowance of 32(4N)³ + 64(2N)³ bytes;
backend FFT workspaces and Python/model overhead remain additional. Set
OutputConfig(max_memory_bytes=...) to reject oversized runs before allocation.

## Direct use and extensions

```python
from euskera.evolution.gravity import GravityGrid, build_potential_solver

solver = build_potential_solver(
    GravityGrid(32, 12.), boundary="isolated", method="vgf", backend="auto"
)
phi = solver.solve(rho)  # rho.shape == (32, 32, 32)
```

The factory maps (boundary, method) pairs to constructors implementing
PotentialSolver.solve(rho). To add Hockney–Eastwood or James, implement that
contract and register the constructor in the factory. Integrators need no new
branches. These two algorithms are not yet implemented; unsupported combinations
are rejected during configuration validation. James may use its own interior and
boundary solvers rather than the real FFT helper.

## Validation

[Solver tests](../../tests/test_gravity_solvers.py) check Gaussian analytic
potential throughout the cube, convergence, full 4N quadrature equivalence,
translation, physical length scaling, periodic plane waves, component summation,
central potential and output ownership. Small runs verify that saved fields,
densities and potentials agree for PKP and both absorbing schemes. Optional
pyFFTW checks run only when that backend is installed. These tests do not replace
physical calibration for a selected halo and absorbing layer.

Validation recorded on 2026-10-03 used two different environments and scopes:

| Environment | Scope | Result |
| --- | --- | --- |
| `ciencia`, pyFFTW 0.15.1 and NumPy 2.4.6 | Complete test suite | 337 passed; no skips |
| `.venv`, pyFFTW absent | `tests/test_gravity_solvers.py` only | 19 passed; 6 skipped |

The six omitted cases use `pytest.importorskip("pyfftw")`. They require actual
FFTW execution and are skipped only when it is unavailable:

| FFTW checks | Cases |
| --- | --- |
| VGF agreement with NumPy and output/kernel ownership, at two resolutions | 2 |
| VGF preparation backend, temporary storage release and persistent plan reuse, for `auto` and `pyfftw` | 2 |
| Periodic compatibility and cached plans, for odd and even resolutions | 2 |

All six executed and passed in `ciencia`. A skip in the NumPy-only environment
is neither a failure nor an untested FFTW path across the combined validation.
The backend checks also simulate missing pyFFTW to test auto fallback and the
error for an explicit unavailable pyfftw request.

The FFTW preparation tests reject NumPy FFT calls when FFTW is selected.
Periodic checks also cover caller-supplied k² grids. A separate comparison against the original Upotential
source matched exactly in 32 cases across NumPy/pyFFTW, odd/even grids, central
gravity and repeated updates, for both legacy and modular entry points.

See [development and validation](../development.md#gravity-solver-backends)
for commands to reproduce the checks.


### Shared FFT infrastructure

FFT implementation utilities now live in `evolution/fft_backend.py`;
`evolution/gravity/fft_backend.py` remains a compatibility alias. `ComplexFFT`
prepares the wavefunction pair once per integration; `RealFFT` and the shared
real-plan builders serve VGF and periodic gravity. Inverse normalization,
component-independent axes and FFTW buffer ownership are unchanged.
`potential_backend` controls gravity only; wave evolution still selects FFTW
when installed, falling back to NumPy. Initial diagnostics retain the original
NumPy calculation. See [development](../development.md#evolution-backend-verification)
for full fallback and cross-backend comparison checks.
