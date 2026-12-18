"""Modular self-gravity solvers (external potentials are handled separately)."""
from .base import GravityGrid, PotentialSolver
from .factory import build_potential_solver

__all__ = ["GravityGrid", "PotentialSolver", "build_potential_solver"]
