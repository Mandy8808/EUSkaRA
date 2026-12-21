# Quickstart

**English** · [Español](es/quickstart.md)

## From initial condition to figure

Choose a fresh output directory in a writable location. The example uses
only the installed package.

```bash
python -m euskara.quickstart runs/example
```

Open `runs/example/density.png`. The two curves show density along the $x$ axis
at $t=0$ and $t=0.5$. The example evolves $\psi=\exp(-r^2/2)$ on a $25^3$
grid of side 12 with periodic gravity and no absorption. It saves 17 samples,
checks the initial cut $\rho(x,0,0)=\exp(-x^2)$ and requires a maximum relative
norm drift below $10^{-10}$. Expect $N(0)\simeq5.568328$. This tests installation
and output reading. Physical convergence requires varying the grid, domain
and time step. See the [source](../euskara/quickstart.py) and the
[frequency analysis](analysis.md#frequency-probes). The example also stores density volumes for [core analysis](analysis.md#postprocessing).

## Python configuration

The stable simulation entry point is `euskara.evolve`. Model selection keeps
the existing dictionary format:

```python
import euskara

model_parameters = {
    "gaussian_function": [{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
}

euskara.evolve(
    model_parameters,
    simulation_parameters_update={
        "gridlength": 4.0, "resol": 32, "tmax": 0.1,
    },
    salva_data_update={"address": "runs/quickstart", "save_number": 2},
)
```

Use a dedicated output directory; generated NPZ files and the `parameters`
file should not be committed. The available model names are `soliton`,
`gaussian_function`, `ell_boson` and `proca`.

Typed settings can be used for evolution, output and diagnostics:

```python
from euskara.evolution import EvolutionConfig
from euskara.io import OutputConfig
from euskara.observables import DiagnosticsConfig

euskara.evolve(
    model_parameters,
    evolution_config=EvolutionConfig(gridlength=4, resol=32, tmax=0.1),
    output_config=OutputConfig(address="runs/quickstart_typed", save_number=2),
    diagnostics_config=DiagnosticsConfig(),
)
```

This does not type model parameters: `model_parameters` remains a dictionary
by design. See [migration](migration.md), [simulations](simulations.md), and
the [notebooks](../notebooks/).
