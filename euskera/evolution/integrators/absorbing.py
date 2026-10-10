"""Synchronized split-step evolution with optional symmetric/post-step damping."""
from .parameters import IntegratorParameters
from .state import EvolutionState
from .grids import EvolutionGrids
import numpy as np
from ..fft_backend import ComplexFFT
from .. import potential as pt
from ..absorber import apply_absorber
from ..diagnostics import compute_sample_diagnostics
from ..output import save_sample, finalize_output
from euskera.tools import tools as to

try:
    import pyfftw
except ImportError:
    pyfftw = None


def absorbing_step(psi, rho, phi, *, dt, absorber, fft, ifft, exp_k,
                   update_potential, lambda_value, cell_volume):
    """Return synchronized psi/rho/phi and component losses after one full step.

    update_potential accepts psi and returns (rho, phi). With post_step the
    input density/potential must already correspond to the input field.

    psi is a complex array of shape (C, N, N, N); rho and phi are real arrays
    of shape (N, N, N), all in evolution code units. fft/ifft operate on the
    three spatial axes; exp_k is exp(-i*dt*k_squared/2). lambda_value enters
    the potential as phi + lambda_value*rho/2. cell_volume is (L/N)**3.
    absorber supplies prepared factors, loss weights, dt and scheme.

    Returns (psi, rho, phi, loss), where loss has shape (C,) and contains
    removed component masses for this step. Input psi may be modified in place;
    always use the returned arrays. No samples are written. Mismatched dt or
    unsupported scheme raises ValueError. Second-order symmetric damping and
    post-step damping have distinct splitting errors; convergence is not checked.
    """
    if dt != absorber.dt:
        raise ValueError('Absorber factors were prepared for a different timestep')
    loss = np.zeros(psi.shape[0])
    if absorber.scheme == 'symmetric':
        loss += apply_absorber(psi, absorber.factor, absorber.loss_weight, cell_volume)
        rho, phi = update_potential(psi)
    elif absorber.scheme != 'post_step':
        raise ValueError('Unknown absorption scheme')
    psi *= np.exp(-0.5j * dt * (phi + 0.5 * lambda_value * rho))
    psi = ifft(exp_k * fft(psi))
    rho, phi = update_potential(psi)
    # Own the synchronized field: pyFFTW's inverse output buffer is reused
    # by energy/momentum diagnostics and must not also hold the live state.
    psi = psi * np.exp(-0.5j * dt * (phi + 0.5 * lambda_value * rho))
    loss += apply_absorber(psi, absorber.factor, absorber.loss_weight, cell_volume)
    rho, phi = update_potential(psi)
    return psi, rho, phi, loss


def evolve(field_components, state: EvolutionState, params: IntegratorParameters, grids: EvolutionGrids, obj, kvec,
           simulation_parameters, comp_conserv, data_save_obj, info=False,
           output_schedule=None, *, time_plan, absorber, absorption_balance):
    """Evolve synchronized states using the timestep and cadence in time_plan.

    params supplies named non-temporal settings and sampling positions.
    The opening-kick flag is unused by this synchronized integrator.

    The shared argument contract is documented by PKP and run_evolution:
    state.psi has shape (field_components, N, N, N), rho/phi (N, N, N),
    grids matches those arrays, obj supplies self-gravity, and kvec supplies
    Fourier coordinates. Configuration/diagnostic mappings and output writers
    must already be prepared. All values use evolution code units.

    absorber must match time_plan.dt; absorption_balance receives per-component
    losses and samples on the base calendar. output_schedule can restrict
    field/diagnostic samples without changing that calendar or the timestep.
    Returns final (rho, phi), not psi. Shared initial arrays may be modified;
    EvolutionState is not synchronized as a final-state container. Scheduled
    output is written and finalized on successful completion; exceptions
    propagate without consolidating an incomplete run. No convergence check
    or physical-unit conversion is performed.
    """
    threads = params.num_threads
    cmass = params.cmass
    resol = params.resol
    lam = params.lambda_value
    phi, psi, rho = state.phi, state.psi, state.rho
    # Aliases preserve numerical expressions and existing consumers.
    distarray = grids.radius
    karray2 = grids.k_squared
    rkarray2 = grids.real_fft_k_squared
    cell_volume = (simulation_parameters['gridlength']/resol)**3
    wave_fft = ComplexFFT(psi, backend="auto" if pyfftw is not None else "numpy",
                          threads=threads)
    fft, ifft = wave_fft.forward, wave_fft.inverse
    exp_k = np.exp(-0.5j * time_plan.dt * karray2)

    def update_potential(field):
        phi, density = pt.Upotential(field_components, np.abs(field)**2,
            distarray, rkarray2, threads, cmass=cmass, resol=resol, obj=obj, check=False)
        return density, phi

    # Snapshot writers open/close each individual file. On error we keep their
    # recoverable source snapshots and do not consolidate incomplete output.
    for i in range(int(time_plan.num_steps)):
        psi, rho, phi, loss = absorbing_step(psi, rho, phi, dt=time_plan.dt, absorber=absorber,
            fft=fft, ifft=ifft, exp_k=exp_k, update_potential=update_potential,
            lambda_value=lam, cell_volume=cell_volume)
        absorption_balance.add(loss)
        step = i + 1
        time = step * time_plan.dt
        if step % time_plan.save_every == 0:
            absorption_balance.sample(step, time, psi, cell_volume)
            index = step // time_plan.save_every
            selected = output_schedule.outputs_at(index, time) if output_schedule is not None else None
            if output_schedule is None or selected:
                diagnostics = compute_sample_diagnostics(
                    psi=psi, rho=rho, phi=phi, grids=grids, kvec=kvec,
                    simulation_parameters=simulation_parameters, comp_conserv=comp_conserv,
                    fft=fft, ifft=ifft, sample_positions=params.sample_positions,
                    output_schedule=output_schedule, selected=selected,
                )
                save_sample(
                    sample_index=index, physical_time=time, psi=psi, rho=rho,
                    phi=phi, diagnostics=diagnostics, data_save_obj=data_save_obj,
                    resol=resol, output_schedule=output_schedule, selected=selected,
                )
        if info:
            print(f'Absorbing evolution: step {step}/{time_plan.num_steps}, t={time:g}')
        # Display progress with info=False too, as in the PKP route.
        to.progressbar(step, time_plan.num_steps)
    absorption_balance.sample(time_plan.num_steps, time_plan.num_steps*time_plan.dt, psi, cell_volume)
    finalize_output(data_save_obj=data_save_obj, output_schedule=output_schedule)
    print()  # End the progress line before returning control.
    return rho, phi
