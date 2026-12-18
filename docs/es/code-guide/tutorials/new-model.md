<a id="new-model"></a>

# Añadir un modelo inicial

[English](../../../code-guide/tutorials/new-model.md) · **Español**

[Guía de extensión](../extensions.md) · [Guía de código](../index.md)

Este tutorial añade un campo imaginario constante, lo compone con una Gaussiana
y lo ejecuta con `evolve`. Introduce una condición inicial, no otra ecuación.
Con gravedad periódica, la densidad uniforme tiene potencial cero en el gauge
seleccionado; sin acoplamiento ni masa central, la amplitud permanece constante.

<a id="implementation-files"></a>

## 1. Localizar la implementación

Crea `euskara/models/uniform_model.py` con `UniformModel` y declara su
`ModelDefinition` en `euskara/models/registry.py`. [Implementación](../../../../euskara/models/registry.py) muestra el contrato.
No hace falta otra rama por nombre en `evolve` o `Models`. El ejemplo usa
`patch.dict` para registrar temporalmente el modelo sin editar el paquete.
No registres modelos mientras otra simulación/hilo está ejecutándose.

<a id="builder-contract"></a>

## 2. Implementar el contrato de arreglos

El constructor recibe listas agregadas: contribuciones con `level=1` y
`level=2` pasan a `{"level": [1, 2]}`. `apply` crea amplitudes complex128
`(C,N,N,N)` o reutiliza juntos malla y onda. Recibir solo uno es un error.
Las coordenadas son dispersas y centradas en celdas; la densidad es `abs(psi)**2`
por componente, calculada después de sumar amplitudes. La reutilización conserva
las coordenadas. Este ejemplo admite un componente, reserva con NumPy y no cambia hilos.

<a id="registration-and-validation"></a>

## 3. Registrar y validar antes de reservar

Declara tipos aceptados y claves obligatorias. El validador de configuración
comprueba una contribución original; el de evolución comprueba la configuración
resuelta del run. Rechaza valores no finitos, booleanos usados como números,
componentes incorrectos y física incompatible antes de abrir escritores.
`Models.call_model` directo no ejecuta toda la validación de evolución: usa
`validate_models` con entradas externas y conserva comprobaciones del builder cuando corresponda.

<a id="acceptance-checks"></a>

## 4. Verificar e integrar permanentemente

El ejemplo comprueba campo/densidad exactos, ambos órdenes de composición,
reutilización, rechazo antes de crear salida y campos finales guardados. Tras
pasar estas comprobaciones, mueve clase y definición a las fuentes y reinicia
Python. Añade pruebas y unidades; actualiza inventario/mapa API si exportas la
clase. Una interacción dinámica nueva exige cambiar integración y energía;
registrar una condición inicial no implementa esa interacción.

<a id="complete-executable-example"></a>

## Ejemplo ejecutable completo

Ejecuta el bloque completo en un proceso nuevo desde la raíz del repositorio. El registro temporal y la salida se restauran/eliminan al terminar.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import euskara as eu
from euskara.core import RealGrid
from euskara.models import Models, ModelDefinition, MODEL_DEFINITIONS
from euskara.models.validation import validate_models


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

Consulta los [contratos de referencia API](../../reference-api.md#advanced-models) para firmas, formas y limitaciones de estas funciones.
