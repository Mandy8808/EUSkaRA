"""Period measurements must come from completed, uncontaminated density turns."""
import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location(
    "didactic_simulation", Path(__file__).parents[1] / "notebooks/didactics/_simulation.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def orbit_samples(turns=1.2):
    t = np.linspace(0, 7.0 * turns, 73)
    angle = 2*np.pi*t/7.0
    return dict(t=t, center=np.column_stack((3*np.cos(angle), 3*np.sin(angle), 0*t)),
                edge=np.zeros_like(t))


def test_period_uses_observed_full_turn_and_actual_times():
    result = orbit_samples()
    assert np.isclose(helper.first_period(result), 7.0)
    result['t'] *= 1.37
    assert np.isclose(helper.first_period(result), 7.0*1.37)


def test_no_period_for_incomplete_or_boundary_contaminated_turn():
    assert np.isnan(helper.first_period(orbit_samples(0.9)))
    result = orbit_samples()
    result['edge'][20] = 0.02
    assert np.isnan(helper.first_period(result))


def test_contamination_after_first_turn_does_not_erase_valid_measurement():
    result = orbit_samples()
    result['edge'][-1] = 0.02
    assert np.isclose(helper.first_period(result), 7.0)
