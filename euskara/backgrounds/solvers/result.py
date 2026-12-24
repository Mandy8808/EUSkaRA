"""Common sampled output for all three background solvers."""
from dataclasses import dataclass
import json

import numpy as np

from euskara.observables.background_conserv_quant import _exponent
from ..diagnostics import particle_numbers, node_radii, audit_nodes


@dataclass
class BackgroundResult:
    """Radial profiles in background units, with field index first.

    The potential is shared, with V(R)+R*V'(R)=0. Profiles store the
    regularized field f_i, so the physical amplitude is r**gamma*f_i.
    A shooting seed and a converged boundary fit have different criteria.
    The message and residuals specify the criterion used.
    """
    method: str
    r: np.ndarray
    profiles: np.ndarray
    derivatives: np.ndarray
    potential: np.ndarray
    potential_derivative: np.ndarray
    energies: np.ndarray
    expected_nodes: tuple
    Lambda: float
    gamma: int
    converged: bool
    message: str
    residuals: dict
    history: list
    ell: int | None = None
    normalization: str | None = None

    @property
    def central_amplitudes(self):
        return self.profiles[:, 0]

    @property
    def central_potentials(self):
        return self.energies - self.potential[0]

    @property
    def particle_numbers(self):
        return particle_numbers(self.r, self.profiles, self.gamma)

    @property
    def total_particles(self):
        return float(self.particle_numbers.sum())

    @property
    def ags_energy(self):
        """Return the AGS article eigenvalue at N_B=4*pi*(2*ell+1), or None."""
        if self.ell is None:
            return None
        scale = 4*np.pi*(2*self.ell+1)/self.total_particles
        return float(2*self.energies[0]*scale**2)

    @property
    def fractions(self):
        values = self.particle_numbers
        return values / values.sum()

    @property
    def node_radii(self):
        return node_radii(self.r, self._node_profiles())

    def _node_profiles(self):
        # A reduced high-ell field can be tiny at a well-resolved physical node.
        return self.profiles if self.ell is None else self.profiles*self.r**self.ell

    @property
    def nodes(self):
        return tuple(map(len, self.node_radii))

    @property
    def iterations(self):
        if self.method == "fitting":
            return sum("damping" in row for row in self.history)
        return sum(row.get("iterations", 1) for row in self.history)

    def validate(self):
        """Raise on unsuccessful status, invalid data or wrong node branch."""
        if not self.converged:
            raise RuntimeError(self.message)
        r, n = self.r, len(self.expected_nodes)
        if self.ell is not None and (
                isinstance(self.ell, (bool, np.bool_)) or not isinstance(self.ell, (int, np.integer))
                or self.ell < 0 or self.gamma != self.ell or n != 1 or self.Lambda != 0
                or self.normalization not in ("natural", "ags", "particles")):
            raise ValueError("Invalid free ell-boson background")
        if (r.ndim != 1 or len(r) < 5 or r[0] != 0 or np.any(np.diff(r) <= 0)
                or self.profiles.shape != (n, len(r)) or self.derivatives.shape != self.profiles.shape
                or self.energies.shape != (n,) or self.potential.shape != r.shape
                or self.potential_derivative.shape != r.shape):
            raise ValueError("Inconsistent radial grid or field dimensions")
        if not all(np.isfinite(v).all() for v in (r, self.profiles, self.derivatives,
                   self.potential, self.potential_derivative, self.energies,
                   self.particle_numbers, *self.residuals.values())) or self.total_particles <= 0:
            raise ValueError("Nonfinite background or zero total particle number")
        audit_nodes(r, self._node_profiles(), self.expected_nodes)
        return True

    def summary(self):
        """Return a printable summary with component observables and status."""
        return dict(method=self.method, converged=self.converged, message=self.message,
                    ell=self.ell, normalization=self.normalization,
                    iterations=self.iterations, radius=float(self.r[-1]), nodes=self.nodes,
                    amplitudes=self.central_amplitudes.tolist(), energies=self.energies.tolist(),
                    particle_numbers=self.particle_numbers.tolist(), total=self.total_particles,
                    fractions=self.fractions.tolist(), residuals=self.residuals)

    def plot(self, axes=None):
        """Plot physical fields and common potential, returning the axes."""
        import matplotlib.pyplot as plt
        if axes is None:
            _, axes = plt.subplots(1, 2, figsize=(9, 3.2), layout='constrained')
        for index, field in enumerate(self.profiles):
            axes[0].plot(self.r, field*self.r**self.gamma, label=f"Field {index}")
        axes[0].set(xlabel="r", ylabel="Amplitude")
        axes[0].legend()
        axes[1].plot(self.r, self.potential)
        axes[1].set(xlabel="r", ylabel="V")
        return axes

    def to_profile(self, *, units="evolution", components=None, outer_radius=None,
                   match_radius=None, tail_points=1000, mass_rtol=1e-6):
        """Return physical amplitudes, optionally extending the bound-state tail.

        Radii supplied here are always in background units. By default keep
        the sampled domain. For an extension set outer_radius beyond the
        numerical boundary. Match at 72% of that boundary unless specified.
        components can append inactive fields to ordinary profiles. A free
        multiplet keeps one profile until RadialProfile.to_ell_boson().
        """
        from ..initial_data import _from_result
        return _from_result(self, units=units, components=components, outer_radius=outer_radius,
                            match_radius=match_radius, tail_points=tail_points, mass_rtol=mass_rtol)

    def export_profile(self, path, *, units="evolution", overwrite=False,
                       include_background=False, **options):
        """Write and return a numeric initial condition with the options of to_profile."""
        profile = self.to_profile(units=units, **options)
        profile.save(path, overwrite=overwrite, include_background=include_background)
        return profile

    def save(self, path):
        """Write numeric arrays and JSON metadata, readable without pickle."""
        self.validate()
        metadata = dict(method=self.method, expected_nodes=self.expected_nodes,
                        ell=self.ell, normalization=self.normalization,
                        Lambda=self.Lambda, gamma=self.gamma, converged=self.converged,
                        message=self.message, residuals=self.residuals, history=self.history)
        np.savez_compressed(path, r=self.r, profiles=self.profiles, derivatives=self.derivatives,
                            potential=self.potential, potential_derivative=self.potential_derivative,
                            energies=self.energies, particle_numbers=self.particle_numbers,
                            metadata=json.dumps(metadata, allow_nan=False, default=lambda x: x.item()))

    @classmethod
    def load(cls, path):
        """Load a numeric result saved by this class and recheck the branch."""
        with np.load(path, allow_pickle=False) as data:
            meta = json.loads(str(data['metadata']))
            meta['expected_nodes'] = tuple(meta['expected_nodes'])
            result = cls(**meta, **{key: data[key] for key in
                         ('r', 'profiles', 'derivatives', 'potential', 'potential_derivative', 'energies')})
        result.validate()
        return result


def _settings(nodes, n, r_max, points, tol, gamma, coupling):
    values = np.asarray(nodes)
    if (n < 1 or values.shape != (n,) or not np.issubdtype(values.dtype, np.integer)
            or np.any(values < 0)):
        raise ValueError("Provide one nonnegative integer node count per field")
    gamma = _exponent(gamma)
    if n != 1 and gamma != 0:
        raise ValueError("A positive integer gamma requires a single field")
    if gamma > 1 and coupling != 0:
        raise ValueError("Higher multiplets require zero self-interaction")
    if (not np.isfinite([r_max, tol, coupling]).all() or r_max <= 0 or tol <= 0
            or not isinstance(points, (int, np.integer)) or points < 5):
        raise ValueError("Invalid radius, coupling, tolerance or point count")
    return tuple(map(int, values))


def _from_ivp(method, r, state, nodes, coupling, gamma, residuals, history, message, converged=True):
    n = len(nodes)
    f, df = state[:2*n:2], state[1:2*n:2]
    u, du = state[2*n::2], state[2*n+1::2]
    energies = u[:, -1] + r[-1]*du[:, -1]
    result = BackgroundResult(method, r, f, df, energies[0]-u[0], -du[0], energies, nodes,
                              coupling, gamma, converged, message, residuals, history)
    if converged:
        result.validate()
    return result


__all__ = ["BackgroundResult"]
