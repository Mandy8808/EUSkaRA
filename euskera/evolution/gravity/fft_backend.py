"""Compatibility alias for the shared evolution FFT utilities."""
import sys
from .. import fft_backend as _implementation
sys.modules[__name__] = _implementation
