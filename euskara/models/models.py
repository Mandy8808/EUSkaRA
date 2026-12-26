"""MODELS REGISTRY AND HANDLER FOR EUSkaRA SIMULATIONS"""

from .registry import MODEL_DEFINITIONS, _get_definition
from ._radial import check_coverage, validate_sampling

# Compatibility constructor map. Built-in names and schemas are declared only
# in registry.py. Existing constructor overrides for known models remain usable.
MODEL_REGISTRY = {name: definition.constructor
                  for name, definition in MODEL_DEFINITIONS.items()}

# Models Class (to choosed the model) =======================
class Models():
    """ 
    Main class used to composable physical models

    All models must implement:

        apply(field_components, parameters_simulation,
              grid_data=None, psi=None)

    and return:

        grid_data, psi, rho_i
    """
    
    # Class attribute
    ###################

    def __init__(self, info=False, **kwargs):
        """
        Initialize the Models class.

        Parameters:
        - info (bool): Whether to print initialization details.
        - kwargs (dict): Dictionary where keys are model names, and values are lists of parameter update dictionaries.
        """
        if not kwargs: raise ValueError("At least one model must be specified.")

        self.name = list(kwargs)
        self.parameters_mod = {}
        for name in self.name:
            definition = _get_definition(name)
            configurations = kwargs[name]
            if isinstance(configurations, (list, tuple)):
                for configuration in configurations:
                    if isinstance(configuration, dict):
                        missing = set(definition.required_parameters) - configuration.keys()
                        if missing:
                            raise ValueError(f"Model configuration is missing: {sorted(missing)}")
            self.parameters_mod[name] = update_parameters(
                configurations, definition.parameter_types,
            )
        self.model = {
            name: MODEL_REGISTRY.get(name, _get_definition(name).constructor)(self.parameters_mod[name])
            for name in self.name
        }

        if info:
            print(f"Models initialized in order: {self.name}")
            print(f"Parameters: {self.parameters_mod}")
            
    def call_model(self, field_components, parameters_simulation):
        """
        Apply model contributions in insertion order on one shared cubic grid.

        Parameters:
            field_components: number of the components of the field.
            parameters_simulation: Simulation parameters.

        Returns:
            grid_data, [psi, rho_i]. grid_data is [x, y, z, radius], where
            coordinates have sparse shapes (N,1,1), (1,N,1), (1,1,N) and
            radius has shape (N,N,N). psi and rho_i have shape (C,N,N,N),
            with C=field_components and N=resol. psi is complex amplitude;
            rho_i is abs(psi)**2 per component, not total density.

        Notes:
            Each model receives the preceding grid and wave by reference and
            may update the wave in place. Density is recomputed from the
            combined wave. No files are written by this coordinator.
        """

        # Direct users (including notebooks) can bypass evolve's preflight.
        # Check all contributions before any model constructs the shared grid.
        for name, grouped in self.parameters_mod.items():
            if _get_definition(name).radial_profiles:
                validate_sampling(parameters_simulation.get("radial_interpolation", "linear"),
                                  parameters_simulation.get("radial_extrapolation", "error"))
                for i, (tables, dr) in enumerate(zip(grouped["profiles"], grouped["dr"])):
                    check_coverage(tables, dr[0], parameters_simulation, f"{name}[{i}]")

        grid_data = None
        psi = None
        rho_i = None

        for name in self.name:
            model_self = self.model[name]

            grid_data, psi, rho_i = model_self.apply(
                field_components,
                parameters_simulation,
                grid_data=grid_data,
                psi=psi
            )
        
        return grid_data, [psi, rho_i]
    
    
########### Extra functions (Outside of the class)
#############################################################################

def update_parameters(parameters_update, model_type):
    """
    Give the modelo_parameters dictionary from parameters_update.
    
    Parameters:
        parameters_update (list of dicts): New values to update.
        model_type (dict): Expected types for each parameter.
    
    Returns:
        dict: Updated modelo_parameters.
    """
    
    if not isinstance(parameters_update, (list, tuple)): raise TypeError(f"Expected a list or tuple of parameters_update, got {type(parameters_update)}.")
    
    modelo_parameters = {}
    for parameters_update_temp in parameters_update:
        if not isinstance(parameters_update_temp, dict):
            raise TypeError(f"Each item in parameters_update must be a dictionary, got {type(parameters_update_temp)}.")

        for name, element_update in parameters_update_temp.items():
            expected_type = model_type.get(name)
                
            if expected_type is None: raise ValueError(f"Unknown parameter: '{name}' is not a valid model parameter.")
            if not isinstance(element_update, expected_type): raise TypeError(f"The parameter '{name}' must be of type {expected_type}, but got {type(element_update)}.")

            modelo_parameters.setdefault(name, []).append(element_update)
    
    return modelo_parameters

def dict_type(name):
    """
    Returns a dictionary specifying the expected data types for different parameters
    based on the given model name.
    """
    
    # Return an independent dictionary, preserving the historical return type.
    return dict(_get_definition(name).parameter_types)


def solitonProf(field_components, parameters_sol, simulation_parameters):
    """
    Compute the scalar field using the soliton model given a radial profile.
    """
    model_used = Models(**parameters_sol)
    grid_data, (_, rho_i) = model_used.call_model(field_components=field_components,
                                                                    parameters_simulation=simulation_parameters)
    
    xarray, yarray, zarray, _ = grid_data
    
    import numexpr as ne
    rho = ne.evaluate("sum(rho_i, axis=0)")
    
    return  (xarray, yarray, zarray), rho
