"""Prepare model fields and spatial/Fourier grids before solving gravity."""

from dataclasses import dataclass
import numpy as np

from euskara.core import grids as gd
from euskara.evolution.integrators.grids import EvolutionGrids
from euskara.models.models import Models


@dataclass
class InitialConditions:
    """Named outputs of model evaluation and Fourier grid preparation.

    psi is the initial wavefunction; component_densities corresponds to rho_i
    (per-component densities, not total density rho). x, y, z retain sparse
    spatial coordinates; fourier_coordinates corresponds to kvec.
    grids holds the radial and k² references used by integrators.
    Arrays are not copied and the potential is not calculated here. EvolutionState
    is built later, when the coordinator obtains phi and total density.
    """

    psi: np.ndarray
    component_densities: np.ndarray
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray
    fourier_coordinates: list[np.ndarray]
    grids: EvolutionGrids


def prepare_initial_conditions(model: Models, field_components: int,
                               evolution: dict) -> InitialConditions:
    """Evaluate the prepared model, then build real and complex FFT grids.

    The coordinator validates and constructs the model before this call.
    Preserve the original order: call_model, real KGrid, complex KGrid.
    """
    (x, y, z, radius), (psi, component_densities) = model.call_model(
        field_components=field_components, parameters_simulation=evolution,
    )
    gridlength = evolution["gridlength"]
    resol = evolution["resol"]
    _, real_k_squared = gd.KGrid(gridlength=gridlength, resol=resol, realspace=True)
    kvec, k_squared = gd.KGrid(gridlength=gridlength, resol=resol)
    return InitialConditions(
        psi=psi, component_densities=component_densities, x=x, y=y, z=z,
        fourier_coordinates=kvec,
        grids=EvolutionGrids(radius=radius, k_squared=k_squared,
                             real_fft_k_squared=real_k_squared),
    )
