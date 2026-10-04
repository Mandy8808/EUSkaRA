"""Conservative PKP split-step integration with combined potential half-kicks."""
from .parameters import IntegratorParameters
from .state import EvolutionState
from .grids import EvolutionGrids

import time
from ..fft_backend import ComplexFFT
import numexpr as ne

# Check if pyFFTW is available
try:
    import pyfftw
    pyfftwOpt = True
except ImportError:
    pyfftw = None
    pyfftwOpt = False

from euskera.evolution.diagnostics import compute_sample_diagnostics
from euskera.evolution import potential as pt
from euskera.evolution.output import save_sample, finalize_output
from euskera.tools import tools as to

###################################################################################################

########### Time-evolution function
#############################################################################

def PKP(field_components, state: EvolutionState, params: IntegratorParameters,
        grids: EvolutionGrids, obj, kvec, simulation_parameters, comp_conserv,
        data_save_obj, info=False, output_schedule=None, *, time_plan):
    """Advance the conservative Schrödinger–Poisson system and save samples.

    A full step is P(h/2) K(h) P(h/2), with potential operator
    V = phisp + lambda_value*rho/2 and kinetic multiplier exp(-i*h*k²/2).
    Adjacent potential half-kicks are combined between unsampled steps. Any
    pending half-kick is completed before diagnostics/output and at termination.

    Parameters:
        field_components (int): Number of complex field components.
        state (EvolutionState): Initial array references. psi has shape
            (field_components, resol, resol, resol); rho is total density and
            phi is the total gravitational potential, each with shape
            (resol, resol, resol).
        params (IntegratorParameters): Named non-temporal settings, including
            the opening half-kick flag and frequency sampling positions.
        time_plan (TimePlan): Timestep, total steps and base output cadence.
        grids (EvolutionGrids): References to radial distances, the full
            Fourier k² grid and the real-FFT k² grid.
        obj: Prepared self-gravity solver exposing solve(rho), or the legacy
            FFT plan pair accepted by Upotential. These are potential-solver
            plans; the wavefunction's complex FFT plans are prepared here.
        kvec (sequence): Fourier coordinate arrays used by diagnostics.
        simulation_parameters (dict): Validated evolution and physics settings.
        comp_conserv (dict): Enabled diagnostic quantities.
        data_save_obj (dict): Legacy output writers, used when output_schedule
            is None.
        info (bool): Print per-step timing information when True.
        output_schedule: Optional selective-output schedule; otherwise the
            legacy sample calendar and writers are used.

    Returns:
        tuple: Final (rho, phisp), in that order. The evolved wavefunction is
            saved only at requested output samples; it is not returned.

    Notes:
        Both periodic and isolated self-gravity can be supplied through obj.
        This route does not apply absorption. It prepares the wave FFT pair
        once, reuses it for evolution/diagnostics, and finalizes output writers
        on normal completion.
    """
    tinit = time.time()

    # Alias locales para conservar las expresiones NumExpr y el estado PKP.
    halfstepornot = params.opening_half_kick
    num_threads = params.num_threads
    cmass = params.cmass
    resol = params.resol
    lambda_value = params.lambda_value
    # NumExpr resuelve el nombre local ht en las expresiones originales.
    # Es un alias del plan, no un parametro temporal independiente.
    ht = time_plan.dt
    phisp, psi, rho = state.phi, state.psi, state.rho
    # Alias para conservar las expresiones numericas y los consumidores actuales.
    distarray = grids.radius
    karray2 = grids.k_squared
    rkarray2 = grids.real_fft_k_squared

    wave_fft = ComplexFFT(psi, backend="auto" if pyfftwOpt else "numpy",
                          threads=num_threads)
    fft_psi, ifft_funct = wave_fft.forward, wave_fft.inverse

    # Precompute exponential term for k-space evolution
    exp_k = ne.evaluate("exp(-1j * 0.5 * ht * karray2)",
                        local_dict={"ht": ht, "karray2": karray2})

    # Time evolution loop
    systema0 = "exp(-1j * 0.5 * ht * (0.5 * lambda_value * rho + phisp)) * psi" if lambda_value else "exp(-1j * 0.5 * ht * phisp) * psi"
    systema = "exp(-1j * ht * (0.5 * lambda_value * rho + phisp)) * psi" if lambda_value else "exp(-1j * ht * phisp) * psi"

    ttot, count = 0, 1
    for i in range(int(time_plan.num_steps)):
        psi, halfstepornot = (ne.evaluate(systema0), False) if halfstepornot else (ne.evaluate(systema), False)

        funct = fft_psi(psi)
        funct = ne.evaluate("funct * exp_k",
                            local_dict={"funct": funct, "exp_k": exp_k})
        psi = ifft_funct(funct)
        rho_i = ne.evaluate("real(abs(psi)**2)")

        # computing the potential
        (phisp, rho) = pt.Upotential(field_components, rho_i, distarray, rkarray2, num_threads, cmass=cmass, resol=resol, obj=obj,
                              check=False)

        # A common sampling calendar; selection never changes the integration step.
        if ((i + 1) % time_plan.save_every) == 0:
            sample_index = (i + 1) // time_plan.save_every
            physical_time = (i + 1) * time_plan.dt
            selected = (output_schedule.outputs_at(sample_index, physical_time)
                        if output_schedule is not None else None)
            if output_schedule is None or selected:
                # Close the pending kick exactly once for all requested outputs.
                psi = ne.evaluate(systema0)
                halfstepornot = True
                diagnostics = compute_sample_diagnostics(
                    psi=psi, rho=rho, phi=phisp, grids=grids, kvec=kvec,
                    simulation_parameters=simulation_parameters, comp_conserv=comp_conserv,
                    fft=fft_psi, ifft=ifft_funct, sample_positions=params.sample_positions,
                    output_schedule=output_schedule, selected=selected,
                )
                save_sample(
                    sample_index=sample_index, physical_time=physical_time, psi=psi, rho=rho,
                    phi=phisp, diagnostics=diagnostics, data_save_obj=data_save_obj,
                    resol=resol, output_schedule=output_schedule, selected=selected,
                )
                count += 1

        # Time tracking
        tint = time.time() - tinit
        if info:
            print('cpu time:', tint, '\n')
        ttot += tint
        tinit = time.time()

        # Update progress bar
        to.progressbar(i + 1, time_plan.num_steps, bar_length=20, progress_char='#')

    # Intervals can exclude the endpoint; always finish with a synchronized field.
    if not halfstepornot:
        psi = ne.evaluate(systema0)
    finalize_output(data_save_obj=data_save_obj, output_schedule=output_schedule)

    print ('\n')
    print("Complete. Total time -> ", ttot)
    if output_schedule is None:
        print('save_frames', count, '\n')
    else:
        print('saved samples:', {name: len(stream['writer'].time)
                                for name, stream in output_schedule.streams.items()})

    return rho, phisp
