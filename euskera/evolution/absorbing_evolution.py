"""Synchronized split-step evolution with optional symmetric/post-step damping."""
import numpy as np
from . import potential as pt
from .absorber import apply_absorber
from ..observables import simulation_conserv_quant as cq
from ..io import save_data as sv

try:
    import pyfftw
except ImportError:
    pyfftw = None


def absorbing_step(psi, rho, phi, *, dt, absorber, fft, ifft, exp_k,
                   update_potential, lambda_value, cell_volume):
    """Return synchronized psi/rho/phi and component losses after one full step.

    update_potential accepts psi and returns (rho, phi). With post_step the
    input density/potential must already correspond to the input field.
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


def evolve(field_components, fields, param, distDat, num_steps, obj, kvec,
           simulation_parameters, comp_conserv, data_save_obj, info=False,
           output_schedule=None, *, absorber, absorption_balance):
    """Evolve and save fully synchronized states, with no pending kicks."""
    num_steps, ht, _, its_per_save, threads, cmass, resol, lam, max_pos = param
    phi, psi, rho = fields
    distarray, karray2, rkarray2 = distDat
    cell_volume = (simulation_parameters['gridlength']/resol)**3
    if pyfftw is not None:
        fft = pyfftw.builders.fftn(psi, axes=(1, 2, 3), threads=threads)
        ifft = pyfftw.builders.ifftn(psi, axes=(1, 2, 3), threads=threads)
    else:
        fft = lambda a: np.fft.fftn(a, axes=(1, 2, 3))
        ifft = lambda a: np.fft.ifftn(a, axes=(1, 2, 3))
    exp_k = np.exp(-0.5j * ht * karray2)

    def update_potential(field):
        phi, density = pt.Upotential(field_components, np.abs(field)**2,
            distarray, rkarray2, threads, cmass=cmass, resol=resol, obj=obj, check=False)
        return density, phi

    # Snapshot writers open/close each individual file. On error we keep their
    # recoverable source snapshots and do not consolidate incomplete output.
    for i in range(int(num_steps)):
        psi, rho, phi, loss = absorbing_step(psi, rho, phi, dt=ht, absorber=absorber,
            fft=fft, ifft=ifft, exp_k=exp_k, update_potential=update_potential,
            lambda_value=lam, cell_volume=cell_volume)
        absorption_balance.add(loss)
        step = i + 1
        time = step * ht
        if step % its_per_save == 0:
            absorption_balance.sample(step, time, psi, cell_volume)
            index = step // its_per_save
            selected = output_schedule.outputs_at(index, time) if output_schedule is not None else None
            if output_schedule is None or selected:
                flags = output_schedule.diagnostic_flags(selected) if output_schedule is not None else comp_conserv
                diagnostics = None
                if any(flags.values()):
                    diagnostics = cq.Conserv([psi, rho, phi, distarray, karray2, kvec], flags,
                        simulation_parameters, obj2=[fft, ifft],
                        methodEnerg=simulation_parameters['methodEnerg'], max_pos=max_pos)
                if output_schedule is None:
                    sv.fdata_save(index, ([None]*3, rho, psi, phi, diagnostics),
                                  data_save_obj, resol, physical_time=time)
                else:
                    names = [name for name, enabled in flags.items() if enabled]
                    output_schedule.save(selected, index, time, rho, psi, phi,
                                         dict(zip(names, diagnostics)) if diagnostics is not None else {})
        if info:
            print(f'Absorbing evolution: step {step}/{num_steps}, t={time:g}')
    absorption_balance.sample(num_steps, num_steps*ht, psi, cell_volume)
    if output_schedule is None:
        sv.fdata_save(None, ([None]*3, None, None, None, None), data_save_obj, None, end=True)
    else:
        output_schedule.close()
    return rho, phi
