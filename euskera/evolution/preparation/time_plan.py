"""Prepare named temporal parameters using the existing timestep calculation."""

from dataclasses import dataclass
from typing import Any, Mapping

from euskera.tools.tools import dtime


@dataclass(frozen=True)
class TimePlan:
    """Fixed timestep and base output cadence for a simulation.

    Equivalencias: dt = ht; num_steps = num_steps; save_every = its_per_save.
    save_every cuenta pasos entre muestras del calendario base. Las reglas de
    OutputSchedule seleccionan sus propias salidas sobre ese calendario; no
    definen otro paso temporal. El estado inicial se guarda por separado.
    """

    dt: float
    num_steps: int
    save_every: int


def prepare_time_plan(evolution: Mapping[str, Any],
                      output: Mapping[str, Any]) -> TimePlan:
    """Build a plan from resolved settings, preserving dtime's arithmetic."""
    # dtime sigue siendo la unica implementacion del calculo y redondeo.
    # Su retorno historico es (ht, its_per_save, num_steps).
    dt, save_every, num_steps = dtime(
        evolution["tmax"], evolution["gridlength"], evolution["resol"],
        evolution["step_factor"], output["save_number"],
    )
    return TimePlan(dt=dt, num_steps=num_steps, save_every=save_every)
