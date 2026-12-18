"""Static absorbing rates and exact dissipative substeps in code units."""
from dataclasses import dataclass
import warnings
import numpy as np


def wavedm_tanh_rate(x, y, z, length, width, strength):
    """WaveDM equation 22, with width = L/Nb, evaluated without cancellation."""
    def side(u):
        left = np.exp(-2 * (u + length / 2) / width)
        right = np.exp(-2 * (length / 2 - u) / width)
        return 2 * left / (1 + left) + 2 * right / (1 + right)
    return strength * (side(x) + side(y) + side(z))


def polynomial_rate(x, y, z, length, width, strength):
    """C2 quintic ramp with an exactly unabsorbed interior cube."""
    def side(u):
        q = np.clip((np.abs(u) - (length / 2 - width)) / width, 0, 1)
        return q**3 * (10 - 15*q + 6*q*q)
    return strength * (side(x) + side(y) + side(z))


@dataclass(frozen=True)
class Absorber:
    rate: np.ndarray
    factor: np.ndarray
    loss_weight: np.ndarray
    scheme: str
    dt: float


def build_absorber(x, y, z, config, dt):
    """Prepare a single half/full damping factor; allocate nothing if disabled."""
    from .config import EvolutionConfig
    config = EvolutionConfig.from_legacy(
        config.to_dict() if isinstance(config, EvolutionConfig) else config)
    if not config.absorber_enabled:
        return None
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError('absorber timestep must be positive and finite')
    if (config.absorber_min_width_cells is not None and
            config.absorber_width / (config.gridlength / config.resol) < config.absorber_min_width_cells):
        warnings.warn(f'Absorbing transition spans fewer than {config.absorber_min_width_cells:g} cells; '
                      'validate reflection and resolution.', UserWarning)
    profile = {'wavedm_tanh': wavedm_tanh_rate, 'polynomial': polynomial_rate}[config.absorber_profile]
    rate = profile(x, y, z, config.gridlength, config.absorber_width, config.absorber_strength)
    tau = dt / 2 if config.absorber_scheme == 'symmetric' else dt
    return Absorber(rate, np.exp(-rate*tau), -np.expm1(-2*rate*tau), config.absorber_scheme, dt)


def component_masses(psi, cell_volume):
    return np.array([cell_volume * np.sum(np.abs(p)**2) for p in psi])


def apply_absorber(psi, factor, loss_weight, cell_volume):
    """Modify amplitudes in place, returning removed mass for every component."""
    removed = np.empty(psi.shape[0])
    for a, field in enumerate(psi):
        density = np.abs(field)**2
        density *= loss_weight
        removed[a] = cell_volume * np.sum(density)
        field *= factor
    return removed
