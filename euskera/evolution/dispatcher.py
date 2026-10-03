"""Choose the evolution algorithm once, before its time loop."""
from . import evolut_routines, absorbing_evolution


def run_evolution(field_components, fields, param, distDat, num_steps, obj,
                  kvec, simulation_parameters, comp_conserv, data_save_obj,
                  info=False, output_schedule=None, *, absorber=None, absorption_balance=None):
    args = (field_components, fields, param, distDat, num_steps, obj, kvec,
            simulation_parameters, comp_conserv, data_save_obj)
    options = dict(info=info, output_schedule=output_schedule)
    if simulation_parameters.get('absorber_enabled', False):
        if absorber is None or absorption_balance is None:
            raise ValueError('Enabled absorption requires a prepared absorber and mass history')
        return absorbing_evolution.evolve(*args, **options, absorber=absorber,
                                         absorption_balance=absorption_balance)
    return evolut_routines.PKP(*args, **options)
