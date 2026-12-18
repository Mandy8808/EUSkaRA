"""Named initial arrays supplied to an evolution integrator."""

from dataclasses import dataclass
import numpy as np


@dataclass
class EvolutionState:
    """Initial wavefunction, total density and total gravitational potential.

    Replaces fields = [phisp, psi, rho] with named attributes.
    phi corresponds to phisp; psi has shape (components, N, N, N), while
    rho and phi have shape (N, N, N).

    Retains references to input arrays without copying. Integrators use them
    as initial state and work with local variables: they may modify shared
    arrays and reassign those variables during evolution. This object is not
    synchronized as a final-state container. Integrators still return
    (rho, phi).
    """

    psi: np.ndarray
    rho: np.ndarray
    phi: np.ndarray
