"""Internal grid construction, allocation and shape checks for initial models.

Model classes retain backend selection and scientific validation. These helpers
neither register models nor configure threads or change profile formulas.
"""


from euskera.core import grids as gd


def allocate_wavefunction(resol, field_components=None, *, zeros):
    """Allocate a fresh complex128 zero field with the caller's allocator.

    Without a component count, return a (N,N,N) scratch field; with a truthy
    count C, return (C,N,N,N). The model supplies NumPy or pyFFTW's zero allocator
    so its existing backend flag and aligned-allocation behavior remain local.
    """
    shape = (resol, resol, resol)
    if field_components:
        shape = (field_components,) + shape
    return zeros(shape, dtype='complex128')


def validate_radial_parameter_shapes(parameters, field_components):
    """Check contribution-vector lengths in an aggregated radial-model mapping.

    This preserves the direct model methods' partial-mapping acceptance and
    error messages. Complete configuration, finiteness and physical constraints
    remain the responsibility of the registry validators and model-specific code.
    """
    parameter_sizes = {
        'positions': 3, 'velocities': 3, 'phases': 1, 'alphas': 1, 'dr': 1,
        'profiles': field_components, 'betas': field_components,
    }
    for name, expected in parameter_sizes.items():
        for element in parameters.get(name, []):
            if len(element) != expected:
                raise ValueError(
                    f"Parameter '{name}' must have {expected} elements, but got {len(element)}."
                )


def create_grid_and_wavefunction(resol, gridlength, field_components, initialize_wavefunction):
    """Create one cell-centered grid and allocate its component wave.

    Return ([x, y, z, radius], psi), retaining sparse coordinate shapes from
    RealGrid and delegating allocation to the model's own method/backend.
    Call only for a new field; composition must reuse the supplied grid/wave.
    Simulation-setting defaults and thread configuration belong to the caller.
    """
    coordinates, radius = gd.RealGrid(gridlength=gridlength, resol=resol)
    grid_data = [*coordinates, radius]
    psi = initialize_wavefunction(resol, field_components)
    return grid_data, psi
