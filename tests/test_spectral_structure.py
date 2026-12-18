"""Checks for the standalone spectral package layout."""

import importlib.util

from euskara.spectral import backgroundOper, cheb, spectrum
from euskara.visualization.spectral_plot import plotImag


def test_spectral_namespace_exports_core_functions():
    assert callable(cheb)
    assert callable(backgroundOper)
    assert callable(spectrum)
    assert callable(plotImag)
    assert importlib.util.find_spec("euskara.numerics") is None
