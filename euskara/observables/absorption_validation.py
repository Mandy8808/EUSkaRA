"""Advisory thresholds for absorption studies; never alter an evolved field."""
from dataclasses import asdict, dataclass
import math
import warnings


class AbsorptionValidationWarning(UserWarning):
    """An absorption study exceeds a user-selected advisory threshold."""


@dataclass(frozen=True)
class AbsorptionTolerances:
    """Exploratory defaults, not universal physical accuracy requirements.

    All metrics are nonnegative maxima/fractions. None disables a criterion.
    A missing measurement is reported as not_measured, never as a pass.
    """
    mass_balance_error: float | None = 1e-8
    backscatter_fraction: float | None = 1e-3
    interior_field_error: float | None = 1e-2
    core_mass_change: float | None = 1e-2
    central_density_change: float | None = 1e-2
    core_phase_error_rad: float | None = 0.1

    def __post_init__(self):
        for name, value in asdict(self).items():
            if value is not None and (isinstance(value, bool) or
                    not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0):
                raise ValueError(f'{name} must be positive and finite, or None')


def assess_absorption(metrics, tolerances=None, *, emit_warnings=True):
    """Return JSON/CSV-ready records and optionally emit advisory warnings.

    Fractions/errors must use the definitions in the absorption guide. Crossing
    a limit or supplying a nonfinite measurement warns but does not raise.
    Invalid metric names/negative values are input errors, not physical failures.
    """
    limits = asdict(tolerances or AbsorptionTolerances())
    unknown = set(metrics) - set(limits)
    if unknown:
        raise ValueError(f'Unknown absorption metrics: {sorted(unknown)}')
    records = []
    for name, limit in limits.items():
        value = metrics.get(name)
        if value is not None:
            value = float(value)
            if value < 0:
                raise ValueError(f'{name} must be a nonnegative magnitude')
        status = ('disabled' if limit is None else 'not_measured' if value is None
                  else 'nonfinite' if not math.isfinite(value)
                  else 'warning' if value > limit else 'within_limit')
        records.append(dict(metric=name, value=value, limit=limit, status=status))
        if emit_warnings and status in ('warning', 'nonfinite'):
            warnings.warn(f'Absorption check {name}: {value:g}; advisory limit {limit:g}. '
                          'Review calibration; no automatic stop or parameter change.',
                          AbsorptionValidationWarning, stacklevel=2)
    return records
