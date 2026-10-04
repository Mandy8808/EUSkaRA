"""Compatibility alias for evolution.integrators.pkp; implementation lives there."""
import sys
from .integrators import pkp as _implementation

# Keep module state shared, including legacy pyfftwOpt overrides.
sys.modules[__name__] = _implementation
