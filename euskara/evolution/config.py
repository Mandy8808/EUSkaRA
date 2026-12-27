"""Typed configuration for time evolution.

The dataclasses deliberately serialize to the dictionaries consumed by the
legacy numerical kernels.  This keeps the kernels stable while providing a
validated, discoverable public API.
"""

import math

from dataclasses import asdict, dataclass, fields
from typing import Any, Mapping

__all__ = ["EvolutionConfig"]


@dataclass
class EvolutionConfig:
    """Validated settings for a three-dimensional time evolution.

    Parameters
    ----------
    lambda_value : float
        Self-interaction coupling in the dimensionless evolution equation.
    num_threads : int
        Positive thread count requested by the numerical backend.
    gridlength : float
        Physical side length of the cubic, cell-centered computational box.
    resol : int
        Number of cells along each spatial axis.
    step_factor : float
        Positive factor used by the time-step planner.
    t0 : float
        Initial time; must be zero. Restart evolution is not implemented here.
    tmax : float
        Positive simulation duration in dimensionless physical time.
    rmax : float
        Positive radius used for the initial-profile overlap check.
    Plim : float
        Positive cutoff in the scaled radial profile coordinate. With overlap
        checks enabled it must be smaller than rmax.
    radial_interpolation : str
        Interpolate signed amplitudes with "linear" (default) or select the
        lower radial sample with "left" to reproduce earlier calculations.
    radial_extrapolation : str
        Reject tables ending before Plim ("error") or explicitly truncate
        each component at its last sample ("zero").
    cmass : float
        Central point-mass parameter used in the external potential.
    potential_boundary : str
        Gravitational boundary, ``periodic`` or ``isolated``. This does not
        change the FFT wave-field boundary condition.
    potential_solver : str
        Gravitational solver selection; ``auto`` chooses the boundary default.
    potential_backend : str
        Gravitational transform backend, validated against the chosen solver.
    plott0 : bool
        Plot the prepared initial density before evolution.
    Boverlap : bool
        Enable the initial-profile overlap check.
    methodEnerg : int
        Energy diagnostic method, either 1 or 2.
    info : bool
        Print evolution information.
    field_representation : str
        Rotation law for Ji and remnant analysis. Auto uses the model
        declaration. For undeclared triplets Ji assumes a vector when enabled,
        otherwise the archive retains auto. Specify scalar for three scalar
        fields or vector for three Cartesian amplitudes.
    absorber_enabled : bool
        Enable wave-field damping near the box edges.
    absorber_profile : str
        Damping profile: ``wavedm_tanh`` or ``polynomial``.
    absorber_scheme : str
        Damping placement: ``symmetric`` or ``post_step``.
    absorber_width : float or None
        Layer width in physical length units; required when damping is enabled
        and strictly between zero and half the box length.
    absorber_strength : float
        Nonnegative damping-rate scale in inverse time units.
    absorber_min_width_cells : float or None
        Advisory minimum layer width in cells; None disables this check.
    absorber_balance_tolerance : float or None
        Positive advisory mass-balance tolerance; None disables this check.

    Notes
    -----
    Construction validates these settings without allocating the wave field or
    creating output files. Further model and resource checks run in ``evolve``.
    """
    lambda_value: float = 0
    num_threads: int = 1
    gridlength: float = 10
    resol: int = 128
    step_factor: float = 1.0
    t0: float = 0
    tmax: float = 1
    rmax: float = 7.6
    Plim: float = 5.6
    cmass: float = 0
    potential_boundary: str = "periodic"
    potential_solver: str = "auto"
    potential_backend: str = "auto"
    plott0: bool = False
    Boverlap: bool = True
    methodEnerg: int = 1
    info: bool = False
    absorber_enabled: bool = False
    absorber_profile: str = "wavedm_tanh"
    absorber_scheme: str = "symmetric"
    absorber_width: float | None = None
    absorber_strength: float = 0.0

    absorber_min_width_cells: float | None = 8.0
    absorber_balance_tolerance: float | None = 1e-8
    field_representation: str = "auto"
    radial_interpolation: str = "linear"
    radial_extrapolation: str = "error"

    def __post_init__(self) -> None:
        from ..models._radial import validate_sampling
        validate_sampling(self.radial_interpolation, self.radial_extrapolation)
        if self.field_representation not in ("auto", "scalar", "vector"):
            raise ValueError("field_representation must be auto, scalar or vector")
        from .gravity.factory import validate_selection
        validate_selection(self.potential_boundary, self.potential_solver, self.potential_backend)
        for name in ("absorber_min_width_cells", "absorber_balance_tolerance"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or
                    not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0):
                raise ValueError(f"{name} must be positive and finite, or None")
        if not isinstance(self.absorber_enabled, bool):
            raise TypeError("absorber_enabled must be a boolean")
        if self.absorber_profile not in ("wavedm_tanh", "polynomial"):
            raise ValueError("Unknown absorber_profile")
        if self.absorber_scheme not in ("symmetric", "post_step"):
            raise ValueError("Unknown absorber_scheme")
        strength = self.absorber_strength
        if isinstance(strength, bool) or not isinstance(strength, (int, float)):
            raise TypeError("absorber_strength must be numeric")
        if not math.isfinite(strength) or strength < 0:
            raise ValueError("absorber_strength must be finite and nonnegative")
        if isinstance(self.resol, bool) or not isinstance(self.resol, int) or self.resol <= 0:
            raise ValueError("resol must be a positive integer")
        if isinstance(self.num_threads, bool) or not isinstance(self.num_threads, int) or self.num_threads <= 0:
            raise ValueError("num_threads must be a positive integer")
        for name in ("gridlength", "step_factor", "tmax"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{name} must be a positive number")
        for name in ("lambda_value", "t0", "rmax", "Plim", "cmass"):
            if isinstance(getattr(self, name), bool) or not isinstance(getattr(self, name), (int, float)):
                raise TypeError(f"{name} must be numeric")
        for name in ("lambda_value", "t0", "rmax", "Plim", "cmass", "gridlength", "step_factor", "tmax"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} must be finite")
        if self.absorber_width is None:
            if self.absorber_enabled:
                raise ValueError("absorber_width is required when absorption is enabled")
        else:
            width = self.absorber_width
            if isinstance(width, bool) or not isinstance(width, (int, float)):
                raise TypeError("absorber_width must be numeric")
            if not math.isfinite(width) or not 0 < width < self.gridlength / 2:
                raise ValueError("absorber_width must be finite and between 0 and gridlength/2")
        if self.t0 != 0:
            raise ValueError("t0 must be zero; tmax is the simulation duration")
        if self.rmax <= 0 or self.Plim <= 0:
            raise ValueError("rmax and Plim must be positive")
        if self.methodEnerg not in (1, 2):
            raise ValueError("methodEnerg must be 1 or 2")
        if isinstance(self.methodEnerg, bool) or not isinstance(self.methodEnerg, int):
            raise TypeError("methodEnerg must be an integer")
        for name in ("plott0", "Boverlap", "info"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be a boolean")

    def to_dict(self) -> dict[str, Any]:
        """Return a new dictionary of all configuration fields."""
        return asdict(self)

    @classmethod
    def from_legacy(cls, values: Mapping[str, Any] | None = None) -> "EvolutionConfig":
        """Build a validated configuration from a mapping; reject unknown keys."""
        values = {} if values is None else dict(values)
        allowed = {field.name for field in fields(cls)}
        unknown = set(values) - allowed
        if unknown:
            raise ValueError(f"Unknown evolution configuration keys: {sorted(unknown)}")
        return cls(**values)
