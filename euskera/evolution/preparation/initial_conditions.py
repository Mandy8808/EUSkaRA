"""Prepare model fields and spatial/Fourier grids before solving gravity."""

from dataclasses import dataclass
import numpy as np

from euskera.core import grids as gd
from euskera.evolution.integrators.grids import EvolutionGrids
from euskera.models.models import Models


@dataclass
class InitialConditions:
    """Named outputs of model evaluation and Fourier grid preparation.

    psi es la onda inicial; component_densities equivale a rho_i (densidades
    por componente, no la densidad total rho). x, y, z conservan las coordenadas
    espaciales dispersas y fourier_coordinates equivale a kvec.
    grids contiene las referencias radiales y de k² que usan los integradores.
    No se copian arrays ni se calcula el potencial. EvolutionState se construye
    despues, cuando el coordinador obtiene phi y la densidad total.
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

    El coordinador valida y construye el modelo antes de esta llamada. Aqui se
    conserva el orden original: call_model, KGrid real, KGrid compleja.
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
