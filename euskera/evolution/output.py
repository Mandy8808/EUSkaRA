"""Shared sample writing and successful finalization during evolution."""

from euskera.io import save_data as sv
from .diagnostics import SampleDiagnostics


def save_sample(*, sample_index, physical_time, psi, rho, phi,
                diagnostics: SampleDiagnostics, data_save_obj, resol,
                output_schedule=None, selected=None, coordinates=None):
    """Write an already selected, synchronized sample using existing writers.

    El integrador decide cuando muestrear y sincroniza los campos antes de llamar.
    diagnostics.values equivale al cData tradicional; by_name se usa con reglas.
    coordinates se proporciona solo para la muestra inicial; las demas
    muestras pasan tres None para conservar el formato tradicional.
    """
    if output_schedule is None:
        sv.fdata_save(
            ti=sample_index, data=(coordinates if coordinates is not None else [None, None, None],
                                   rho, psi, phi, diagnostics.values),
            data_save_obj=data_save_obj, resol=resol, physical_time=physical_time,
        )
    else:
        output_schedule.save(selected, sample_index, physical_time,
                             rho, psi, phi, diagnostics.by_name)


def finalize_output(*, data_save_obj, output_schedule=None):
    """Consolidate legacy output or close scheduled streams after success.

    Se llama al terminar normalmente, no desde finally: un error debe conservar
    las muestras recuperables sin consolidar una evolucion incompleta.
    El historial de absorcion sigue bajo control de su propio contexto.
    """
    if output_schedule is None:
        sv.fdata_save(
            ti=None, data=([None, None, None], None, None, None, None),
            data_save_obj=data_save_obj, resol=None, end=True,
        )
    else:
        output_schedule.close()
