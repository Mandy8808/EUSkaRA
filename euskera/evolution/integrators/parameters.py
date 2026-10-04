"""Named non-temporal settings shared by the evolution integrators."""

from dataclasses import dataclass
from typing import Sequence, SupportsIndex


@dataclass(frozen=True)
class IntegratorParameters:
    """Settings prepared from validated configuration and initial fields.

    Sustituye la lista param, sin introducir nuevos valores predeterminados.
    opening_half_kick equivale a halfstepornot al iniciar PKP; su estado durante
    la evolucion sigue siendo local al integrador. La ruta absorbente no usa
    esta bandera porque siempre aplica pasos sincronizados completos.
    sample_positions equivale a max_pos: un indice (i, j, k) por componente
    para medir la frecuencia, o None si ese diagnostico esta desactivado.
    SupportsIndex admite tanto indices Python como enteros de NumPy.
    Los parametros temporales se reciben por separado mediante TimePlan.
    """

    opening_half_kick: bool
    num_threads: int
    cmass: float
    resol: int
    lambda_value: float
    sample_positions: Sequence[tuple[SupportsIndex, SupportsIndex, SupportsIndex]] | None
