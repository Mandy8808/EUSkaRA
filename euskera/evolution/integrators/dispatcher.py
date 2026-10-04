"""Choose the evolution algorithm once, before its time loop."""
from .parameters import IntegratorParameters
from .state import EvolutionState
from .grids import EvolutionGrids
from . import pkp, absorbing

# Old dispatcher attributes still refer to the same canonical modules.
evolut_routines = pkp
absorbing_evolution = absorbing


def run_evolution(field_components, state: EvolutionState, params: IntegratorParameters, grids: EvolutionGrids, obj,
                  kvec, simulation_parameters, comp_conserv, data_save_obj,
                  info=False, output_schedule=None, *, time_plan, absorber=None, absorption_balance=None):
    args = (field_components, state, params, grids, obj, kvec,
            simulation_parameters, comp_conserv, data_save_obj)
    options = dict(info=info, output_schedule=output_schedule, time_plan=time_plan)
    if simulation_parameters.get('absorber_enabled', False):
        if absorber is None or absorption_balance is None:
            raise ValueError('Enabled absorption requires a prepared absorber and mass history')
        return absorbing.evolve(*args, **options, absorber=absorber,
                                         absorption_balance=absorption_balance)
    return pkp.PKP(*args, **options)
