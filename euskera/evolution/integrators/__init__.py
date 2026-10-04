"""Time integration choices, selected independently of the gravity solver.

pkp advances the conservative system; absorbing adds dissipative substeps.
The dispatcher selects the route once per simulation.
"""
from .parameters import IntegratorParameters
from .state import EvolutionState
from .grids import EvolutionGrids
from .pkp import PKP
from .absorbing import absorbing_step
from .dispatcher import run_evolution

__all__ = ["PKP", "absorbing_step", "run_evolution", "IntegratorParameters", "EvolutionState", "EvolutionGrids"]
