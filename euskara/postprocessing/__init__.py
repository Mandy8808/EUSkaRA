"""Reduce saved EUSkaRA evolutions using the physical sampling times."""
from ..observables.radial import angular_average, temporal_average
from .core import core_history
from .frequencies import mode_sidebands, probe_spectra, signal_spectrum
from .matching import match_profiles
from .modes import fit_growth
from .profiles import radial_history, radial_profiles
from .potential import potential_offset
from .remnants import identify_remnant, remnant_candidates
from .stability import stability_report
from .workflow import characterize_remnant

__all__ = [
    "angular_average", "temporal_average", "radial_history", "radial_profiles",
    "core_history", "signal_spectrum", "probe_spectra", "mode_sidebands",
    "fit_growth", "match_profiles", "potential_offset", "identify_remnant",
    "stability_report", "characterize_remnant", "remnant_candidates",
]
