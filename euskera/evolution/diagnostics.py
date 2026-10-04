"""Shared diagnostic selection and evaluation for synchronized samples."""

from dataclasses import dataclass
import numpy as np

from euskera.observables import simulation_conserv_quant as cq


@dataclass
class SampleDiagnostics:
    """Equivalent results for legacy writers and selective output.

    values corresponds to cData, in enabled-flag order.
    by_name maps each result to its name for OutputSchedule.
    With no requested diagnostics, return None and an empty dictionary.
    """

    values: np.ndarray | None
    by_name: dict


def compute_sample_diagnostics(*, psi, rho, phi, grids, kvec,
                               simulation_parameters, comp_conserv, fft, ifft,
                               sample_positions, output_schedule=None,
                               selected=None) -> SampleDiagnostics:
    """Evaluate requested diagnostics using the integrator's existing FFT plans.

    Receives current local arrays, not the initial-state container.
    The integrator must synchronize the state first: PKP completes its pending
    half-kick; the absorbing route supplies a full completed step.
    This function does not select times, write files or create FFT plans.
    """
    flags = (output_schedule.diagnostic_flags(selected)
             if output_schedule is not None else comp_conserv)
    if not any(flags.values()):
        return SampleDiagnostics(values=None, by_name={})
    values = cq.Conserv(
        [psi, rho, phi, grids.radius, grids.k_squared, kvec],
        flags, simulation_parameters, obj2=None if fft is None else [fft, ifft],
        methodEnerg=simulation_parameters["methodEnerg"], max_pos=sample_positions,
    )
    names = [name for name, enabled in flags.items() if enabled]
    return SampleDiagnostics(values=values, by_name=dict(zip(names, values)))
