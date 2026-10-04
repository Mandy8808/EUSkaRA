"""Prepare a reusable gravity solver and the initial total potential."""

from dataclasses import dataclass

from euskera.evolution.gravity import GravityGrid, PotentialSolver, build_potential_solver
from euskera.evolution.integrators.state import EvolutionState
from euskera.evolution import potential as pt
from .initial_conditions import InitialConditions


@dataclass
class PreparedGravity:
    """Reusable solver and initial wavefunction/density/potential references."""

    solver: PotentialSolver
    state: EvolutionState


def prepare_gravity(initial: InitialConditions, evolution: dict) -> PreparedGravity:
    """Construct the selected solver and evaluate the initial total potential.

    evolution/gravity implementa los metodos; este modulo solo los prepara.
    Upotential conserva la suma de densidades por componente y la contribucion
    externa de cmass. state.phi equivale a phisp y state.rho a la densidad total;
    state.psi conserva la referencia inicial sin copiarla.
    El coordinador registra solver.method y solver.backend en los metadatos:
    esta funcion no modifica la configuracion ni escribe archivos.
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
