"""Named initial arrays supplied to an evolution integrator."""

from dataclasses import dataclass
import numpy as np


@dataclass
class EvolutionState:
    """Initial wavefunction, total density and total gravitational potential.

    Sustituye fields = [phisp, psi, rho] por atributos con nombres.
    phi equivale a phisp; psi tiene forma (componentes, N, N, N), mientras
    rho y phi tienen forma (N, N, N).

    Conserva referencias a los arrays recibidos, sin copiarlos. Los integradores
    los toman como estado inicial y trabajan con variables locales: pueden
    modificar arrays compartidos y reasignar esas variables durante la evolucion.
    Este objeto no se sincroniza como contenedor del estado final. El retorno
    de los integradores sigue siendo (rho, phi).
    """

    psi: np.ndarray
    rho: np.ndarray
    phi: np.ndarray
