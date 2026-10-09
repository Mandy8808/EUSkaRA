"""Validate initial-condition dictionaries before allocation or output."""
from .registry import _get_definition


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
    for name in models:
        check = _get_definition(name).validate_evolution
        if check is not None:
            check(settings)
