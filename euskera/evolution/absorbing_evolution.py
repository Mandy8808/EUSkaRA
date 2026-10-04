"""Compatibility alias for evolution.integrators.absorbing."""
import sys
from .integrators import absorbing as _implementation

sys.modules[__name__] = _implementation
