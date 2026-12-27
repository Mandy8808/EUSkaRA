"""Coordinate validated preparation, initial output and time integration."""

import numexpr as ne
import numpy as np

# Check if pyFFTW is available
try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftw = None
    pyfftwOpt = False

from euskara.evolution.diagnostics import compute_sample_diagnostics
from euskara.evolution.output import save_sample
from euskara.evolution.integrators import dispatcher as ev, IntegratorParameters
from euskara.models import models as md
from euskara.visualization import simulation_plots as pl
from euskara.tools import tools as to
from euskara.models.validation import validate_models, validate_model_evolution, _resolve_representation
from euskara.io.provenance import write_run_metadata
from euskara.evolution.preparation import (
    resolve_configuration, prepare_time_plan, prepare_initial_conditions, prepare_gravity,
    prepare_absorption, prepare_output,
)
from euskara.io.planning import preflight, reserve_output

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
    """Prepare, evolve and save a three-dimensional multicomponent field.

    Parameters
    ----------
    model_parameters : dict[str, list[dict]]
        Model names mapped to contributions, applied in insertion order.
        Models builds complex128 psi with shape (field_components, N, N, N)
        and real component densities; gravity uses their sum, shape (N, N, N).
    field_components : int, optional
        Positive number of independent field components; defaults to one.
    salva_data_update, simulation_parameters_update, comp_conserv_update : dict, optional
        Compatibility updates for output, evolution and diagnostics.
    evolution_config, output_config, diagnostics_config : config object or mapping, optional
        Canonical settings, taking precedence over the corresponding compatibility
        updates. See EvolutionConfig, OutputConfig and DiagnosticsConfig.
        Time starts at zero; tmax is a duration in code units.
    info : bool, optional
        Print model and integration information.

    Returns
    -------
    None
        Read saved results with euskara.io.read_output. The coordinator does not
        return the final wavefunction or a synchronized EvolutionState.

    Notes
    -----
    Creates parameters, provenance and selected output under OutputConfig.address.
    Existing run output is protected by reserve_output. Writers consolidate on
    success; a failed run may leave recoverable snapshots. Initial plotting is
    optional. Model builders can update supplied wave arrays in place; preparation
    containers retain array references. NumExpr/Numba thread settings may change.
    Gravity boundary selection is independent of absorption. potential_backend
    selects gravity FFTs; wave FFTs use pyFFTW when available, otherwise NumPy.
    See docs/code-guide/evolution.md for shapes, time sampling and source flow.
    """

    # Validate the requested models before resolving the run configuration.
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
    # Map named configuration fields to the existing consumer names.
    simulation_parameters = config.evolution
    salva_data = config.output
    comp_conserv = config.diagnostics

    # Validate model-dependent constraints and prepare the temporal plan.
    # Keep the model's rotation law in the archive even without angular diagnostics.
    simulation_parameters["field_representation"] = _resolve_representation(
        model_parameters, field_components, simulation_parameters["field_representation"],
        infer_triplet=comp_conserv["Ji"])
    validate_model_evolution(model_parameters, simulation_parameters)
    time_plan = prepare_time_plan(config.evolution, config.output)


    # Preparing the schedule validates rules without creating files.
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

    # Output location; writers are created later, inside reserve_output.
    address = salva_data.get("address")


    initial = prepare_initial_conditions(model_used, field_components, config.evolution)
    # Keep existing consumer names and preserve array references.
    psi = initial.psi
    xarray, yarray, zarray = initial.x, initial.y, initial.z
    grids = initial.grids
    kvec = initial.fourier_coordinates
    gridlength = simulation_parameters["gridlength"]
    resol = simulation_parameters["resol"]

    absorption = prepare_absorption(initial, config.evolution, config.output, time_plan)
    absorber = absorption.absorber
    initial_masses = absorption.initial_masses
    # Prepared and validated context; no files have been opened yet.
    balance_context = absorption.history_context

    gravity = prepare_gravity(initial, config.evolution)
    # Aliases: obj is the reusable solver; phisp is the total potential.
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

    # Initial diagnostics retain the original NumPy path without wave plans.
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
        # Create writers only after reserving output and saving metadata.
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
        # Named settings; temporal values are supplied separately in TimePlan.
        params = IntegratorParameters(
            opening_half_kick=True, num_threads=num_threads, cmass=cmass,
            resol=resol, lambda_value=lambda_value, sample_positions=max_pos,
        )

        # Evolve the system
        ev.run_evolution(field_components, state, params, grids,
                            obj, kvec, simulation_parameters,
                            comp_conserv, data_save_obj=data_save_obj,
                            info=info, output_schedule=output_schedule, time_plan=time_plan,
                            absorber=absorber, absorption_balance=absorption_balance)
        ################################################################################################################
    return None
