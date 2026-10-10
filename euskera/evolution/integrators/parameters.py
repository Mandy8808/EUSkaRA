"""Named non-temporal settings shared by the evolution integrators."""

from dataclasses import dataclass
from typing import Sequence, SupportsIndex


@dataclass(frozen=True)
class IntegratorParameters:
    """Settings prepared from validated configuration and initial fields.

    Replaces the param list without introducing additional defaults.
    opening_half_kick corresponds to halfstepornot at PKP startup; its evolving
    state remains local to the integrator. The absorbing route does not use
    this flag because it always applies complete synchronized steps.
    sample_positions corresponds to max_pos: one (i, j, k) index per component
    for frequency sampling, or None when that diagnostic is disabled.
    SupportsIndex accepts both Python indices and NumPy integers.
    Temporal parameters are supplied separately through TimePlan.

    resol is the cubic-grid N, num_threads the FFT/NumExpr thread count,
    cmass the central mass parameter and lambda_value the evolution coupling
    in phi + lambda_value*rho/2. All use evolution code units; no radial
    coupling conversion is applied. Configuration validation occurs upstream,
    not in this dataclass. Construction does not allocate fields or write files.
    """

    opening_half_kick: bool
    num_threads: int
    cmass: float
    resol: int
    lambda_value: float
    sample_positions: Sequence[tuple[SupportsIndex, SupportsIndex, SupportsIndex]] | None
