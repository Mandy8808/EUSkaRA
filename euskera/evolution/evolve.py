"""MAIN FILE FOR EVOLUTION ROUTINES"""

from contextlib import nullcontext
import numexpr as ne
import numpy as np

# Check if pyFFTW is available
try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftw = None
    pyfftwOpt = False

from euskera.observables import simulation_conserv_quant as cq
from euskera.evolution import dispatcher as ev
from euskera.evolution.absorber import build_absorber, component_masses
from euskera.io.absorption import AbsorptionHistory
from euskera.core import grids as gd
from euskera.evolution import potential as pt
from euskera.models import models as md
from euskera.visualization import simulation_plots as pl
from euskera.io import save_data as sv
from euskera.tools import tools as to
from euskera.models.validation import validate_models
from euskera.io.provenance import write_run_metadata
from euskera.evolution.config import EvolutionConfig
from euskera.io.config import OutputConfig
from euskera.io.selected_output import OutputSchedule
from euskera.observables.config import DiagnosticsConfig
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

    ######### DEFAULT CONFIGURATIONS
    # Default simulation parameters
    simulation_parameters = {
                            "absorber_min_width_cells": 8.0,
                            "absorber_balance_tolerance": 1e-8,
                            "absorber_enabled": False,
                            "absorber_profile": "wavedm_tanh",
                            "absorber_scheme": "symmetric",
                            "absorber_width": None,
                            "absorber_strength": 0.0,
                            "lambda_value": 0,
                            "num_threads": 1,
                            "gridlength": 10,
                            "resol": 128,
                            "step_factor": 1.,
                            "t0": 0,
                            "tmax": 1,
                            "rmax": 7.6,
                            "Plim": 5.6,
                            "cmass": 0,
                            "plott0": False,
                            "Boverlap": True,
                            "methodEnerg": 1,
                            "info" : False
                                  }
    # añadir check the las componentes y el numero de componentes

    if simulation_parameters_update:  # updating the default simulation parameters
        simulation_parameters = to.update_simulation_parameters(simulation_parameters_update,
                                     simulation_parameters)
    # Default save_data parameters
    salva_data = {
        "format": "npz",
        "address": "Data",
        "save_number": 10,
        "cleanup_policy": "after_success",
        "consolidation_batch_size": 16,
        "data_save" : {
            "grid": True,
            #
            "save_rho": False,
            "save_psi": False,
            "save_phi": False,
            #
            "save_plane_rho": False,
            "save_plane_psi": False,
            "save_plane_phi": False,
            #
            "save_line_rho": True,
            "save_line_psi": True,
            "save_line_phi": True,
            #
            "save_energies": True}
        }
    if salva_data_update:
        salva_data = to.update_simulation_parameters(salva_data_update, salva_data)

    comp_conserv = {
        "Numb_Part": True,
        "Energ": True,
        "Pi": False,
        "Ji": False,
        "Frequency": False
    }
    if comp_conserv_update:
        comp_conserv = to.update_simulation_parameters(comp_conserv_update, comp_conserv)

    # Legacy mappings are applied first for compatibility.  A canonical
    # dataclass is an explicit, newer choice and therefore wins on conflicts.
    if evolution_config is not None:
        if isinstance(evolution_config, dict):
            evolution_config = EvolutionConfig.from_legacy(evolution_config)
        if not isinstance(evolution_config, EvolutionConfig):
            raise TypeError("evolution_config must be an EvolutionConfig")
        simulation_parameters.update(evolution_config.to_dict())
    if output_config is not None:
        if isinstance(output_config, dict):
            output_config = OutputConfig.from_legacy(output_config)
        if not isinstance(output_config, OutputConfig):
            raise TypeError("output_config must be an OutputConfig")
        output_values = output_config.to_dict()
        output_values["data_save"] = dict(output_config.data_save)
        salva_data.update(output_values)
    if diagnostics_config is not None:
        if isinstance(diagnostics_config, dict):
            diagnostics_config = DiagnosticsConfig.from_legacy(diagnostics_config)
        if not isinstance(diagnostics_config, DiagnosticsConfig):
            raise TypeError("diagnostics_config must be a DiagnosticsConfig")
        comp_conserv.update(diagnostics_config.to_dict())

    ######################### Saving the parameters
    simulation_parameters = EvolutionConfig.from_legacy(simulation_parameters).to_dict()
    # Revalidate merged mappings and dataclass instances before any output.
    output_validated = OutputConfig.from_legacy(salva_data)
    # Legacy partial data_save mappings retain their original selection.
    requested_data_save = salva_data["data_save"]
    salva_data = output_validated.to_dict()
    salva_data["data_save"] = requested_data_save
    comp_conserv = DiagnosticsConfig.from_legacy(comp_conserv).to_dict()
    if any(name != "gaussian_function" for name in model_parameters):
        if simulation_parameters["Boverlap"] and simulation_parameters["Plim"] >= simulation_parameters["rmax"]:
            raise ValueError("Plim must be less than rmax when Boverlap is enabled")
    ht, its_per_save, num_steps = to.dtime(
        simulation_parameters["tmax"], simulation_parameters["gridlength"],
        simulation_parameters["resol"], simulation_parameters["step_factor"], salva_data["save_number"])


    output_schedule = (OutputSchedule(output_validated, simulation_parameters["tmax"], comp_conserv)
                       if output_validated.rules is not None else None)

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
    data_save = salva_data.get("data_save")
    address = salva_data.get("address")
    formt = salva_data.get("format")


    ######################### Initialize wavefunction and density
    (xarray, yarray, zarray, distarray), (psi, rho_i) = model_used.call_model(field_components=field_components,
                                                                            parameters_simulation=simulation_parameters)
    ######################### POTENTIAL at t=0
    # Compute real/complex Fourier-space grids
    gridlength = simulation_parameters.get("gridlength")
    resol = simulation_parameters.get("resol")
    _, rkarray2 = gd.KGrid(gridlength=gridlength, resol=resol, realspace=True)
    kvec, karray2 = gd.KGrid(gridlength=gridlength, resol=resol)

    absorber = build_absorber(xarray, yarray, zarray, simulation_parameters, ht)
    initial_masses = (component_masses(psi, (gridlength/resol)**3)
                      if absorber is not None else None)
    # Validate before creating any output files.
    balance_context = (AbsorptionHistory(address, initial_masses,
                       balance_tolerance=simulation_parameters["absorber_balance_tolerance"])
                       if absorber is not None else nullcontext(None))

    # Compute initial potential field
    cmass = simulation_parameters.get("cmass")
    (phisp, rho, obj) = pt.Upotential(field_components, rho_i, distarray, rkarray2, num_threads,
                                    cmass=cmass, resol=resol)
    # obj -> [rfft_rho, irfft_phi]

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

    methodEnerg = simulation_parameters.get("methodEnerg")
    data = [psi, rho, phisp, distarray, karray2, kvec]
    cData = cq.Conserv(data, comp_conserv, simulation_parameters, obj2=None, methodEnerg=methodEnerg, max_pos=max_pos)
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
                           comp_conserv, field_components, "pyfftw" if pyfftwOpt else "numpy", ht, num_steps,
                           absorption_metadata=None if absorber is None else {
                               "schema_version": 1, "profile_version": 1,
                               "history": "absorption_history.csv",
                               "initial_masses": initial_masses,
                               "width_in_cells": simulation_parameters["absorber_width"]/(gridlength/resol),
                               "width_convention": "L/Nb transition scale" if simulation_parameters["absorber_profile"] == "wavedm_tanh" else "compact layer width",
                               "rate_min": float(absorber.rate.min()),
                               "rate_max": float(absorber.rate.max()),
                               "gravity_boundary": "periodic",
                               "mass_units": "field norm in code units",
                           })
        data_save_obj = (sv.data_Objgenerator(data_save, address, formt, comp_conserv=comp_conserv,
                             cleanup_policy=salva_data["cleanup_policy"],
                             consolidation_batch_size=salva_data["consolidation_batch_size"])
                         if output_schedule is None else {})

        ########################## Saving
        data = ([xarray, yarray, zarray], rho, psi, phisp, cData)
        if output_schedule is None:
            sv.fdata_save(ti=0, data=data, data_save_obj=data_save_obj, resol=resol, end=False, physical_time=0.0)
        else:
            output_schedule.prepare([xarray[:, 0, 0], yarray[0, :, 0], zarray[0, 0, :]])
            names = [name for name, enabled in comp_conserv.items() if enabled]
            output_schedule.save(output_schedule.outputs_at(0, 0.0), 0, 0.0,
                                 rho, psi, phisp, dict(zip(names, cData)))
        ################################################################################################################

        ######################### Initialize simulation fields and parameters
        lambda_value = simulation_parameters.get("lambda_value")
        halfstepornot = True  # True for a half step False for a full step
        fields = [phisp, psi, rho]
        param = [num_steps, ht, halfstepornot, its_per_save, num_threads, cmass, resol, lambda_value, max_pos]
        distDat = [distarray, karray2, rkarray2]

        # Evolve the system
        rho, phisp = ev.run_evolution(field_components, fields, param, distDat,
                            num_steps, obj, kvec, simulation_parameters,
                            comp_conserv, data_save_obj=data_save_obj,
                            info=info, output_schedule=output_schedule,
                            absorber=absorber, absorption_balance=absorption_balance)
        ################################################################################################################
    return None
