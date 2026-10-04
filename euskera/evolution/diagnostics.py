"""Shared diagnostic selection and evaluation for synchronized samples."""

from dataclasses import dataclass
import numpy as np

from euskera.observables import simulation_conserv_quant as cq


@dataclass
class SampleDiagnostics:
    """Equivalent results for legacy writers and selective output.

    values equivale a cData, en el orden de las banderas habilitadas.
    by_name asocia cada resultado con su nombre para OutputSchedule.
    Sin diagnosticos solicitados se devuelve None y un diccionario vacio.
    """

    values: np.ndarray | None
    by_name: dict


def compute_sample_diagnostics(*, psi, rho, phi, grids, kvec,
                               simulation_parameters, comp_conserv, fft, ifft,
                               sample_positions, output_schedule=None,
                               selected=None) -> SampleDiagnostics:
    """Evaluate requested diagnostics using the integrator's existing FFT plans.

    Recibe los arrays locales actuales, no el contenedor del estado inicial.
    El integrador debe sincronizar el estado antes de llamar: PKP completa su
    medio paso pendiente; la ruta absorbente entrega un paso completo.
    No selecciona tiempos, escribe archivos ni crea planes FFT.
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
