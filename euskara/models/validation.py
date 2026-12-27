"""Validate initial-condition dictionaries before allocation or output."""
from .registry import _get_definition
from ._radial import check_coverage


def validate_models(models, components):
    """Validate the structure and contents of initial-condition models.

    Parameters
    ----------
    models : dict
        Dictionary of model configurations to validate.
    components : int
        Number of field components expected for each model.

    Raises
    ------
    ValueError
        If any validation check fails.
    """
    if isinstance(components, bool) or not isinstance(components, int) or components < 1:
        raise ValueError('field_components must be a positive integer')
    if not isinstance(models, dict) or not models:
        raise ValueError('model_parameters must be a nonempty dictionary')
    
    for name, configurations in models.items():
        definition = _get_definition(name)
        if not isinstance(configurations, (list, tuple)) or not configurations:
            raise ValueError(f'{name} requires a nonempty configuration list')
        
        for index, config in enumerate(configurations):
            prefix = f'{name}[{index}]'
            if not isinstance(config, dict):
                raise ValueError(f'{prefix} must be a dictionary')
            
            definition.validate_configuration(config, components, prefix)


def validate_model_evolution(models, settings):
    """Apply each selected model's constraints to resolved evolution settings."""
    for name, contributions in models.items():
        definition = _get_definition(name)
        if definition.validate_evolution is not None:
            definition.validate_evolution(settings)
        if definition.radial_profiles:
            for i, config in enumerate(contributions):
                check_coverage(config["profiles"], config["dr"][0], settings, f"{name}[{i}]")


def _resolve_representation(models, components, requested, *, infer_triplet=True):
    """Resolve the rotation law, allowing Ji's triplet convention only on request."""
    from ..observables.angular_momentum import _representation

    declared = {_get_definition(name).field_representation for name in models} - {None}
    if len(declared) > 1 or (declared and requested != "auto" and requested not in declared):
        raise ValueError("Conflicting field_representation for these models")
    if not infer_triplet and not declared and components == 3 and requested == "auto":
        return "auto"
    return _representation(components, next(iter(declared), requested))
