"""Prepare a reusable gravity solver and the initial total potential."""

from dataclasses import dataclass

from euskara.evolution.gravity import GravityGrid, PotentialSolver, build_potential_solver
from euskara.evolution.integrators.state import EvolutionState
from euskara.evolution import potential as pt
from .initial_conditions import InitialConditions


@dataclass
class PreparedGravity:
    """Reusable solver and initial wavefunction/density/potential references."""

    solver: PotentialSolver
    state: EvolutionState


def prepare_gravity(initial: InitialConditions, evolution: dict) -> PreparedGravity:
    """Construct the selected solver and evaluate the initial total potential.

    evolution/gravity implements the methods; this module only prepares them.
    Upotential retains the component-density sum and external cmass term.
    state.phi corresponds to phisp and state.rho to total density;
    state.psi retains the initial reference without copying.
    The coordinator records solver.method and solver.backend in metadata:
    this function neither modifies configuration nor writes files.
    """
    resol = evolution["resol"]
    threads = evolution["num_threads"]
    solver = build_potential_solver(
        GravityGrid(resol, evolution["gridlength"]),
        boundary=evolution["potential_boundary"],
        method=evolution["potential_solver"],
        backend=evolution["potential_backend"], threads=threads,
    )
    phi, rho = pt.Upotential(
        initial.psi.shape[0], initial.component_densities,
        initial.grids.radius, initial.grids.real_fft_k_squared, threads,
        cmass=evolution["cmass"], resol=resol, obj=solver,
    )
    return PreparedGravity(
        solver=solver, state=EvolutionState(psi=initial.psi, rho=rho, phi=phi),
    )
