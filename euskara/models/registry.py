"""Model definitions shared by composition and pre-allocation validation."""

from dataclasses import dataclass
from collections.abc import Callable, Mapping
from types import MappingProxyType
import numpy as np

from .soliton_model import Soli_Model
from .gaussiana_model import Gaussiana_Model
from .ell_model import ell_Model
from .proca_model import proca_Model


@dataclass(frozen=True)
class ModelDefinition:
    """Constructor, schema and checks for one initial-condition model.

    constructor receives the aggregated parameter lists from update_parameters.
    validate_configuration receives one original contribution, component count
    and an error prefix, and must raise on invalid input without allocating fields.
    required_parameters are checked during Models construction, before component
    count is known. validate_evolution optionally checks resolved run settings.
    Parameter types are copied into a read-only mapping. Definitions describe
    initial conditions, not a new evolution equation or storage format.

    Register a definition in MODEL_DEFINITIONS and document parameter shapes,
    units and component constraints. The constructor follows the model tutorial:
    it builds/reuses cubic grids and a complex wave of shape (C, N, N, N).
    Configuration validators must reject invalid contributions before allocation;
    evolution validators receive resolved run settings. Required parameters not
    present in parameter_types raise ValueError at definition construction.
    field_representation fixes the rotation law when the model defines one.
    radial_profiles requests a preflight check of the tables against Plim.
    This class does not convert units, run an integrator or write output.
    """

    constructor: Callable
    parameter_types: Mapping[str, tuple[type, ...]]
    validate_configuration: Callable
    required_parameters: tuple[str, ...] = ()
    validate_evolution: Callable | None = None
    # A model may fix how its amplitudes transform under spatial rotations.
    field_representation: str | None = None
    radial_profiles: bool = False

    def __post_init__(self):
        if self.field_representation not in (None, "scalar", "vector"):
            raise ValueError("Invalid model field_representation")
        object.__setattr__(self, "parameter_types", MappingProxyType(dict(self.parameter_types)))
        if set(self.required_parameters) - self.parameter_types.keys():
            raise ValueError("Required model parameters must belong to the parameter schema")


def _numeric_parameters(config, sizes, prefix):
    for key, size in sizes.items():
        if key not in config:
            raise ValueError(f'{prefix}.{key} is required')
        value = np.asarray(config[key])
        if value.dtype.kind not in 'ifu' or not np.isfinite(value).all():
            raise ValueError(f'{prefix}.{key} must contain finite real numbers')
        if value.shape != (() if size is None else (size,)):
            raise ValueError(f'{prefix}.{key} has an invalid shape')
        if key in ('sigma', 'alphas', 'dr') and np.any(value <= 0):
            raise ValueError(f'{prefix}.{key} must be positive')


def _validate_gaussian(config, components, prefix):
    _numeric_parameters(config, {'positions_gaussiana': 3, 'sigma': 3, 'amplitude': None}, prefix)


def _validate_radial(config, components, prefix):
    _numeric_parameters(config, {'positions': 3, 'velocities': 3, 'phases': 1,
                                 'alphas': 1, 'dr': 1, 'betas': components}, prefix)
    profiles = config.get('profiles', [])
    if len(profiles) != components:
        raise ValueError(f'{prefix}.profiles needs one profile per component')
    for j, profile in enumerate(profiles):
        array = np.asarray(profile)
        if (array.ndim != 1 or array.size < 2 or array.dtype.kind not in 'ifu'
                or not np.isfinite(array).all()):
            raise ValueError(f'{prefix}.profiles[{j}] must be a finite real 1D array with at least two values')


def _validate_ell(config, components, prefix):
    _validate_radial(config, components, prefix)
    _numeric_parameters(config, {'ell': 1}, prefix)
    ell = config['ell'][0]
    if ell < 0 or int(ell) != ell or components != 2 * ell + 1:
        raise ValueError(f'{prefix}.ell requires a nonnegative integer and 2*ell+1 components')


def _validate_proca(config, components, prefix):
    _validate_radial(config, components, prefix)
    if components != 3 or config.get('polarization') not in (
        ['radial'], ['circular'], ['linear_x'], ['linear_y'], ['linear_z'],
        ('radial',), ('circular',), ('linear_x',), ('linear_y',), ('linear_z',)):
        raise ValueError(f'{prefix}.polarization requires a supported polarization and three components')


def _validate_radial_evolution(settings):
    if settings['Boverlap'] and settings['Plim'] >= settings['rmax']:
        raise ValueError("Plim must be less than rmax when Boverlap is enabled")


_RADIAL_TYPES = {key: (tuple, list) for key in
                 ('profiles', 'positions', 'velocities', 'betas', 'phases', 'alphas', 'dr')}
_GAUSSIAN_TYPES = {'positions_gaussiana': (tuple, list), 'sigma': (tuple, list),
                   'amplitude': (int, float)}

# Add a definition here to integrate a model into Models and evolve. Generic
# consumers must not infer model behavior from names such as "gaussian_function".
MODEL_DEFINITIONS = {
    'soliton': ModelDefinition(Soli_Model, _RADIAL_TYPES, _validate_radial,
                               validate_evolution=_validate_radial_evolution, radial_profiles=True),
    'gaussian_function': ModelDefinition(Gaussiana_Model, _GAUSSIAN_TYPES,
                                         _validate_gaussian, tuple(_GAUSSIAN_TYPES)),
    'ell_boson': ModelDefinition(ell_Model, {**_RADIAL_TYPES, 'ell': (tuple, list)},
                                 _validate_ell, validate_evolution=_validate_radial_evolution, radial_profiles=True,
                                 field_representation="scalar"),
    'proca': ModelDefinition(proca_Model, {**_RADIAL_TYPES, 'polarization': (tuple, list)},
                             _validate_proca, validate_evolution=_validate_radial_evolution, radial_profiles=True,
                                 field_representation="vector"),
}


def _get_definition(name):
    try:
        return MODEL_DEFINITIONS[name]
    except KeyError:
        raise ValueError(f"Unknown model. Available models: {list(MODEL_DEFINITIONS)}.") from None
