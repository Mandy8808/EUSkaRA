"""Spectral discretisation, operator, and eigenvalue methods."""
from .chebyshev import cheb, cheb2, chevQuant
from .operators import backgroundOper
from .blocks import linBlock, circBlock, radBlock, MultMii, MultMij, multBlock
from .eigensolver import spectrum, LamJval
from .proca import ProcaBackground
from .multifrequency import MultifrequencyBackground
from .analysis import Organize, Reference_row, Organize_row, sep, classify_modes, match_eigenvalues
from .ell_boson import EllBosonSpectrum, ell_boson_channels, ell_boson_spectrum
from .modes import mode_report, extract_mode, compare_mode_reports

__all__ = [
    "cheb", "cheb2", "chevQuant", "backgroundOper",
    "linBlock", "circBlock", "radBlock", "MultMii", "MultMij", "multBlock",
    "spectrum", "LamJval", "ProcaBackground", "MultifrequencyBackground", "Organize", "Reference_row", "Organize_row", "sep",
    "classify_modes", "match_eigenvalues", "mode_report", "extract_mode",
    "compare_mode_reports", "EllBosonSpectrum", "ell_boson_channels", "ell_boson_spectrum",
]
