"""Prepare damping and mass accounting without opening output files."""

from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
import numpy as np

from euskera.evolution.absorber import Absorber, build_absorber, component_masses
from euskera.io.absorption import AbsorptionHistory
from .initial_conditions import InitialConditions
from .time_plan import TimePlan


@dataclass
class PreparedAbsorption:
    """Damping operator, initial component masses and unopened history context.

    absorber e initial_masses conservan los nombres usados por el coordinador.
    history_context equivale a balance_context: evolve controla su apertura y
    cierre con with, despues de validar los campos y reservar la salida.
    Sin absorcion, los dos primeros son None y el contexto devuelve None.
    """

    absorber: Absorber | None
    initial_masses: np.ndarray | None
    history_context: AbstractContextManager[AbsorptionHistory | None]


def prepare_absorption(initial: InitialConditions, evolution: dict,
                       output: dict, time_plan: TimePlan) -> PreparedAbsorption:
    """Build damping, measure masses and validate history before any file I/O."""
    absorber = build_absorber(initial.x, initial.y, initial.z, evolution, time_plan.dt)
    if absorber is None:
        return PreparedAbsorption(
            absorber=None, initial_masses=None, history_context=nullcontext(None),
        )

    cell_volume = (evolution["gridlength"] / evolution["resol"])**3
    initial_masses = component_masses(initial.psi, cell_volume)
    # El constructor valida las masas; el CSV se abre solo al entrar al contexto.
    history = AbsorptionHistory(
        output["address"], initial_masses,
        balance_tolerance=evolution["absorber_balance_tolerance"],
    )
    return PreparedAbsorption(
        absorber=absorber, initial_masses=initial_masses, history_context=history,
    )
