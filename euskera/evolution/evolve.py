"""MAIN FILE FOR EVOLUTION ROUTINES"""

import numexpr as ne
import numpy as np

# Check if pyFFTW is available
try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftw = None
    pyfftwOpt = False

from euskera.evolution.diagnostics import compute_sample_diagnostics
from euskera.evolution.output import save_sample
from euskera.evolution.integrators import dispatcher as ev, IntegratorParameters
from euskera.models import models as md
from euskera.visualization import simulation_plots as pl
from euskera.tools import tools as to
from euskera.models.validation import validate_models
from euskera.io.provenance import write_run_metadata
from euskera.evolution.preparation import (
    resolve_configuration, prepare_time_plan, prepare_initial_conditions, prepare_gravity,
    prepare_absorption, prepare_output,
)
from euskera.io.planning import preflight, reserve_output

###################################################################################################


########### Main function
#############################################################################
def evolve(model_parameters,
           field_components=1,
           salva_data_update=None,
           simulation_parameters_update=None,
           comp_conserv_update=None,
           evolution_config=None,
           output_config=None,
           diagnostics_config=None,
           info=False):

    ######### CHECKING IF THE MODEL EXIST IN PALET OF MODEL
    #model_used = md.Models(modelo_name=model, parameters_update=model_parameters, info=info)
    validate_models(model_parameters, field_components)
    model_used = md.Models(info=info, **model_parameters)

    config = resolve_configuration(
        simulation_parameters_update=simulation_parameters_update,
        evolution_config=evolution_config,
        salva_data_update=salva_data_update,
        output_config=output_config,
        comp_conserv_update=comp_conserv_update,
        diagnostics_config=diagnostics_config,
    )
    # Equivalencias con los nombres usados por los consumidores existentes.
    simulation_parameters = config.evolution
    salva_data = config.output
    comp_conserv = config.diagnostics

    ######################### Saving the parameters
    if any(name != "gaussian_function" for name in model_parameters):
        if simulation_parameters["Boverlap"] and simulation_parameters["Plim"] >= simulation_parameters["rmax"]:
            raise ValueError("Plim must be less than rmax when Boverlap is enabled")
    time_plan = prepare_time_plan(config.evolution, config.output)


    # Preparar el calendario valida reglas, pero no crea archivos.
    output = prepare_output(config)
    output_schedule = output.schedule

    profile_bytes = sum(np.asarray(profile).nbytes for configs in model_parameters.values()
                        for model in configs for profile in model.get("profiles", []))
    preflight(simulation_parameters, salva_data, comp_conserv,
                                  field_components, profile_bytes)

    ######################### Check if pyFFTW is available
    if not pyfftwOpt:
        print("WARNING: pyFFTW not available, using NumPy instead.")

    ######################### Set the number of threads for NumExpr parallelization
    num_threads = simulation_parameters.get('num_threads')
    ne.set_num_threads(num_threads)

    ######################### Generating the save objects asociated to data_save
    address = salva_data.get("address")


    initial = prepare_initial_conditions(model_used, field_components, config.evolution)
    # Equivalencias para los consumidores actuales, conservando referencias.
    psi = initial.psi
    xarray, yarray, zarray = initial.x, initial.y, initial.z
    grids = initial.grids
    distarray = grids.radius
    karray2 = grids.k_squared
    kvec = initial.fourier_coordinates
    gridlength = simulation_parameters["gridlength"]
    resol = simulation_parameters["resol"]

    absorption = prepare_absorption(initial, config.evolution, config.output, time_plan)
    absorber = absorption.absorber
    initial_masses = absorption.initial_masses
    # Contexto preparado y validado, todavia sin abrir archivos.
    balance_context = absorption.history_context

    gravity = prepare_gravity(initial, config.evolution)
    # Equivalencias: obj es el solver reutilizable; phisp es el potencial total.
    obj = gravity.solver
    state = gravity.state
    phisp, rho = state.phi, state.rho
    cmass = simulation_parameters["cmass"]
    # Persist effective choices, including resolution of the 'auto' defaults.
    simulation_parameters["potential_solver"] = obj.method
    simulation_parameters["potential_backend"] = obj.backend

    # Optional: Plot initial density and potential
    plott0 = simulation_parameters.get("plott0")
    if plott0:
        pl.ShowPlaneProf(rho, xarray[:, 0, 0], yarray[0, :, 0], Z=None, indX=None, indY=None, indZ=None)
        pl.ShowPlaneProf(phisp, xarray[:, 0, 0], yarray[0, :, 0], Z=None, indX=None, indY=None, indZ=None)
    ################################################################################################################

    ########################## Conserved
    if comp_conserv.get("Frequency"):  # Sample each component at its density maximum.
        max_index = [np.argmax(np.abs(psi_i)**2) for psi_i in psi]
        max_pos = [np.unravel_index(max_index_i, psi[0].shape) for max_index_i in max_index]
        if info:
            print("Index of the maximum density per component: ", max_pos)
    else:
        max_pos = None

    # El diagnostico inicial conserva la ruta NumPy original, sin planes de onda.
    initial_diagnostics = compute_sample_diagnostics(
        psi=psi, rho=rho, phi=phisp, grids=grids, kvec=kvec,
        simulation_parameters=simulation_parameters, comp_conserv=comp_conserv,
        fft=None, ifft=None, sample_positions=max_pos,
    )
    cData = initial_diagnostics.values
    if info:
        print("Initial conserved quantities:", cData)
    ################################################################################################################

    if not all(np.isfinite(value).all() for value in (psi, rho, phisp)):
        raise ValueError("Initial fields and potential must be finite")
    if comp_conserv["Energ"] and not np.isfinite(float(cData[list(key for key, enabled in comp_conserv.items() if enabled).index("Energ")])):
        raise ValueError("Initial energy must be finite; check grid and central potential")
    with reserve_output(address), balance_context as absorption_balance:
        to.save_parameters(model_parameters, simulation_parameters, salva_data, comp_conserv, save_name="parameters")
        write_run_metadata(address, model_parameters, simulation_parameters, salva_data,
                           comp_conserv, field_components, "pyfftw" if pyfftwOpt else "numpy",
                           time_plan.dt, time_plan.num_steps,
                           absorption_metadata=None if absorber is None else {
                               "schema_version": 1, "profile_version": 1,
                               "history": "absorption_history.csv",
                               "initial_masses": initial_masses,
                               "width_in_cells": simulation_parameters["absorber_width"]/(gridlength/resol),
                               "width_convention": "L/Nb transition scale" if simulation_parameters["absorber_profile"] == "wavedm_tanh" else "compact layer width",
                               "rate_min": float(absorber.rate.min()),
                               "rate_max": float(absorber.rate.max()),
                               "gravity_boundary": obj.boundary,
                               "mass_units": "field norm in code units",
                           })
        # Crear escritores solo tras reservar la salida y guardar metadatos.
        data_save_obj = output.initialize_writers(initial)

        save_sample(
            sample_index=0, physical_time=0.0, psi=psi, rho=rho, phi=phisp,
            diagnostics=initial_diagnostics, data_save_obj=data_save_obj, resol=resol,
            output_schedule=output_schedule,
            selected=output_schedule.outputs_at(0, 0.0) if output_schedule else None,
            coordinates=[xarray, yarray, zarray],
        )

        ######################### Initialize simulation fields and parameters
        lambda_value = simulation_parameters.get("lambda_value")
        # Ajustes con nombres; los tiempos viajan por separado en TimePlan.
        params = IntegratorParameters(
            opening_half_kick=True, num_threads=num_threads, cmass=cmass,
            resol=resol, lambda_value=lambda_value, sample_positions=max_pos,
        )

        # Evolve the system
        rho, phisp = ev.run_evolution(field_components, state, params, grids,
                            obj, kvec, simulation_parameters,
                            comp_conserv, data_save_obj=data_save_obj,
                            info=info, output_schedule=output_schedule, time_plan=time_plan,
                            absorber=absorber, absorption_balance=absorption_balance)
        ################################################################################################################
    return None
