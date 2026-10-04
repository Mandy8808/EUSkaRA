"""Prepare named temporal parameters using the existing timestep calculation."""

from dataclasses import dataclass
from typing import Any, Mapping

from euskera.tools.tools import dtime


@dataclass(frozen=True)
class TimePlan:
    """Fixed timestep and base output cadence for a simulation.

    Mappings: dt = ht; num_steps = num_steps; save_every = its_per_save.
    save_every counts steps between samples in the base calendar. OutputSchedule
    rules select their outputs from that calendar; they do not define
    another timestep. The initial state is saved separately.
    """

    dt: float
    num_steps: int
    save_every: int


def prepare_time_plan(evolution: Mapping[str, Any],
                      output: Mapping[str, Any]) -> TimePlan:
    """Build a plan from resolved settings, preserving dtime's arithmetic."""
    # dtime remains the sole implementation of timestep arithmetic and rounding.
    # Its legacy return order is (ht, its_per_save, num_steps).
    dt, save_every, num_steps = dtime(
        evolution["tmax"], evolution["gridlength"], evolution["resol"],
        evolution["step_factor"], output["save_number"],
    )
    return TimePlan(dt=dt, num_steps=num_steps, save_every=save_every)
