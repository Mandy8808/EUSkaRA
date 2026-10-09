"""Typed configuration for conserved quantities and diagnostics."""

from dataclasses import asdict, dataclass, fields
from typing import Any, Mapping

__all__ = ["DiagnosticsConfig"]


@dataclass
class DiagnosticsConfig:
    """Select diagnostics evaluated at synchronized evolution samples.

    Parameters
    ----------
    Numb_Part : bool
        Record total and component particle numbers (mass in code units).
    Energ : bool
        Record the energy diagnostic.
    Pi : bool
        Record the three momentum components.
    Ji : bool
        Must remain False: angular-momentum diagnostics are not implemented.
    Frequency : bool
        Record complex field probes used for subsequent frequency analysis.

    Notes
    -----
    All switches must be booleans. Construction performs no calculations or I/O.
    Output rules additionally determine which enabled diagnostics are saved.
    """
    Numb_Part: bool = True
    Energ: bool = True
    Pi: bool = False
    Ji: bool = False
    Frequency: bool = False

    def __post_init__(self) -> None:
        for name in ("Numb_Part", "Energ", "Pi", "Ji", "Frequency"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a boolean")
        if self.Ji:
            raise ValueError(
                "Ji diagnostics are not implemented; set Ji=False."
            )

    def to_dict(self) -> dict[str, Any]:
        """Return a new dictionary of diagnostic switches."""
        return asdict(self)

    @classmethod
    def from_legacy(cls, values: Mapping[str, Any] | None = None) -> "DiagnosticsConfig":
        """Build validated switches from a mapping; reject unknown keys."""
        values = {} if values is None else dict(values)
        allowed = {field.name for field in fields(cls)}
        unknown = set(values) - allowed
        if unknown:
            raise ValueError(f"Unknown diagnostics configuration keys: {sorted(unknown)}")
        return cls(**values)
