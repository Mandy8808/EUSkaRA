"""Shared sample writing and successful finalization during evolution."""

from euskera.io import save_data as sv
from .diagnostics import SampleDiagnostics


def save_sample(*, sample_index, physical_time, psi, rho, phi,
                diagnostics: SampleDiagnostics, data_save_obj, resol,
                output_schedule=None, selected=None, coordinates=None):
    """Write an already selected, synchronized sample using existing writers.

    The integrator selects sample times and synchronizes fields before calling.
    diagnostics.values corresponds to legacy cData; rules use by_name.
    Only the initial sample supplies coordinates; subsequent samples pass
    three None values to preserve the legacy format.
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

    Call on normal completion, not from finally: errors must leave recoverable
    snapshots without consolidating an incomplete evolution.
    The absorption history remains managed by its own context.
    """
    if output_schedule is None:
        sv.fdata_save(
            ti=None, data=([None, None, None], None, None, None, None),
            data_save_obj=data_save_obj, resol=None, end=True,
        )
    else:
        output_schedule.close()
