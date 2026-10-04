"""Compatibility alias for evolution.integrators.dispatcher."""
import sys
from .integrators import dispatcher as _implementation

sys.modules[__name__] = _implementation
