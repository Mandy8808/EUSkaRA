# Add an initial model

**English** · [Español](../../es/code-guide/tutorials/new-model.md)

[Extension guide](../extensions.md) · [Code guide](../index.md)

This tutorial adds a constant imaginary field, composes it with a Gaussian and
runs it through `evolve`. It introduces an initial condition, not a new equation.
For periodic gravity, a uniform density has zero potential in the selected gauge;
with zero coupling and no central mass, its amplitude remains exactly constant.

## 1. Locate the implementation

Create `euskera/models/uniform_model.py` with `UniformModel`, then declare its
`ModelDefinition` in `euskera/models/registry.py`. [Implementation](../../../euskera/models/registry.py) shows the registry
contract. No new model-name branch is needed in `evolve` or `Models`.
The standalone example temporarily changes the registry with `patch.dict` so you
can run it without editing the installed package. Do not register models while
another simulation/thread is running.

## 2. Implement the array contract

The constructor receives aggregated lists: two contributions with `level=1`
and `level=2` become `{"level": [1, 2]}`. `apply` creates `(C,N,N,N)` complex128
amplitudes, or reuses both supplied grid and wave. Receiving only one is an error.
Coordinates are sparse and cell-centered; density is `abs(psi)**2` per component,
computed after summing amplitudes. Reuse preserves coordinate arrays. This example
supports one component, uses NumPy allocation and does not change library threads.

## 3. Register and validate before allocation

Declare accepted parameter types and required keys. The configuration validator
checks one original contribution; the evolution validator checks resolved run
settings. Reject nonfinite values, booleans masquerading as numbers, invalid
component counts and incompatible physics before writers are created. Direct
`Models.call_model` does not run the full evolution validation: call
`validate_models` for external input and preserve checks in the builder as needed.

## 4. Verify and integrate permanently

The example checks the exact field/density, both composition orders, reuse,
invalid-input rejection before output, and saved final fields. Move the class and
definition to source only after these checks pass, then restart Python. Add the
example to tests, document its units, and update the API inventory/map if you export
the class. A new dynamical interaction also requires integration and energy work;
this initial-condition registration does not provide it.

## Complete executable example

Run this entire block in one fresh process from the repository root. Temporary registration and output are restored/removed at the end.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import euskera as eu
from euskera.core import RealGrid
from euskera.models import Models, ModelDefinition, MODEL_DEFINITIONS
from euskera.models.validation import validate_models


class UniformModel:
    def __init__(self, parameters):
        # Models aggregates each contribution into a list.
        self.levels = parameters["level"]

    def apply(self, field_components, parameters_simulation, grid_data=None, psi=None):
        for level in self.levels:
            validate_uniform({"level": level}, field_components, "uniform_example")
        if (grid_data is None) != (psi is None):
            raise ValueError("grid_data and psi must be supplied together")
        if grid_data is None:
            coords, radius = RealGrid(parameters_simulation["gridlength"],
                                      parameters_simulation["resol"])
            grid_data = [*coords, radius]
            psi = np.zeros((field_components,) + radius.shape, dtype=np.complex128)
        psi[0] += 1j * sum(self.levels)
        return grid_data, psi, np.abs(psi)**2


def validate_uniform(config, components, prefix):
    level = config.get("level")
    if (components != 1 or isinstance(level, bool)
            or not isinstance(level, (int, float))
            or not np.isfinite(level) or level <= 0):
        raise ValueError(f"{prefix}.level requires one component and a positive finite level")


def validate_uniform_evolution(settings):
    if settings["cmass"] != 0:
        raise ValueError("This uniform example requires cmass=0")


definition = ModelDefinition(
    UniformModel, {"level": (int, float)}, validate_uniform,
    required_parameters=("level",), validate_evolution=validate_uniform_evolution,
)
settings = eu.EvolutionConfig(resol=8, gridlength=4., tmax=.02)
uniform = {"uniform_example": [{"level": 1.}, {"level": 2.}]}
gaussian = {"gaussian_function": [dict(
    positions_gaussiana=[0., 0., 0.], sigma=[.5, .5, .5], amplitude=1.)]}

# Temporary registration is only for this standalone example, before any run.
# A permanent model belongs in models/registry.py, followed by a fresh import.
with patch.dict(MODEL_DEFINITIONS, {"uniform_example": definition}):
    validate_models(uniform, 1)
    handler = Models(**uniform)
    grid, (psi, density) = handler.call_model(1, settings.to_dict())
    np.testing.assert_allclose(psi, 3j)
    np.testing.assert_allclose(density, 9.)
    saved_grid = [coord.copy() for coord in grid]
    returned_grid, combined, combined_density = Models(**gaussian).model[
        "gaussian_function"].apply(1, settings.to_dict(), grid_data=grid, psi=psi)
    assert returned_grid is grid
    expected = np.exp(-sum(coord**2 for coord in grid[:3]) / (2 * .5**2)) + 3j
    np.testing.assert_allclose(combined[0], expected)
    np.testing.assert_allclose(combined_density, np.abs(combined)**2)
    for original, reused in zip(saved_grid, grid):
        np.testing.assert_array_equal(original, reused)
    for models in ({**uniform, **gaussian}, {**gaussian, **uniform}):
        _, (wave, rho_i) = Models(**models).call_model(1, settings.to_dict())
        np.testing.assert_allclose(wave[0], expected)
        np.testing.assert_allclose(rho_i, np.abs(wave)**2)
    try:
        handler.model["uniform_example"].apply(1, settings.to_dict(), grid_data=grid)
    except ValueError:
        pass
    else:
        raise AssertionError("Incomplete grid/wave reuse was accepted")

    with TemporaryDirectory() as directory:
        output = Path(directory) / "valid"
        eu.evolve(uniform, evolution_config=settings,
                  output_config=eu.OutputConfig(address=str(output), save_number=2,
                      rules=[eu.SaveRule("volume", ["psi", "rho"], selection=eu.Final())]),
                  diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False))
        np.testing.assert_allclose(eu.read_output(str(output), "volume_psi")["data"], 3j, atol=1e-12)
        np.testing.assert_allclose(eu.read_output(str(output), "volume_rho")["data"], 9., atol=1e-12)
        invalid = Path(directory) / "invalid"
        try:
            eu.evolve({"uniform_example": [{"level": -1.}]},
                      evolution_config=settings,
                      output_config=eu.OutputConfig(address=str(invalid)))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid contribution was accepted")
        assert not invalid.exists()
print("Model: composition, validation and exact uniform evolution passed.")
```

See the [API reference contracts](../../reference-api.md#advanced-models) for signatures, shapes and limitations of these functions.
