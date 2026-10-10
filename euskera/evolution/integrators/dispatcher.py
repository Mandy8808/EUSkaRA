"""Choose the evolution algorithm once, before its time loop."""
from .parameters import IntegratorParameters
from .state import EvolutionState
from .grids import EvolutionGrids
from . import pkp, absorbing

def run_evolution(field_components, state: EvolutionState, params: IntegratorParameters, grids: EvolutionGrids, obj,
                  kvec, simulation_parameters, comp_conserv, data_save_obj,
                  info=False, output_schedule=None, *, time_plan, absorber=None, absorption_balance=None):
    """Dispatch a prepared run to PKP or synchronized absorbing evolution.

    Arguments follow PKP: state.psi has shape (field_components, N, N, N),
    state.rho/phi have shape (N, N, N), grids supplies matching radial/Fourier
    arrays, and params supplies non-temporal settings in evolution code units.
    obj solves self-gravity; kvec supplies Fourier coordinates for diagnostics.
    simulation_parameters and comp_conserv are resolved configuration mappings;
    data_save_obj or output_schedule supplies prepared output writers.

    time_plan is the required authoritative timestep/step-count/base cadence.
    absorber_enabled selects the absorbing route, which requires both absorber
    and absorption_balance; missing objects raise ValueError. Otherwise PKP
    is used. There is no arbitrary integrator-name registry or selector here.

    Returns final (rho, phi), not psi or an updated final-state container.
    The selected integrator can modify shared arrays, write scheduled samples
    and finalize output on success. It propagates numerical/writer exceptions;
    it does not perform a convergence study or rollback output on failure.
    """
    args = (field_components, state, params, grids, obj, kvec,
            simulation_parameters, comp_conserv, data_save_obj)
    options = dict(info=info, output_schedule=output_schedule, time_plan=time_plan)
    if simulation_parameters.get('absorber_enabled', False):
        if absorber is None or absorption_balance is None:
            raise ValueError('Enabled absorption requires a prepared absorber and mass history')
        return absorbing.evolve(*args, **options, absorber=absorber,
                                         absorption_balance=absorption_balance)
    return pkp.PKP(*args, **options)
