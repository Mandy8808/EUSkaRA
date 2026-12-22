"""Tests for shared simulation utilities."""

import pytest

from euskara.observables.config import DiagnosticsConfig
from euskara.tools.tools import dtime, update_simulation_parameters


def test_ji_diagnostics_are_opt_in_for_typed_and_legacy_configuration():
    assert not DiagnosticsConfig().Ji
    assert DiagnosticsConfig(Ji=True).Ji
    assert update_simulation_parameters({"Ji": True}, {"Ji": False})["Ji"]
    with pytest.raises(ValueError, match="Ji"):
        update_simulation_parameters({"Ji": 1}, {"Ji": False})


def test_dtime_does_not_add_a_save_interval_when_already_divisible():
    _, iterations_per_save, actual_steps = dtime(
        tmax=3.0,
        gridlength=1.0,
        resol=1,
        step_factor=1.0,
        save_number=5,
    )

    assert actual_steps == 10
    assert iterations_per_save == 2


def test_dtime_rounds_up_to_the_next_save_interval_when_needed():
    _, iterations_per_save, actual_steps = dtime(
        tmax=2.0,
        gridlength=1.0,
        resol=1,
        step_factor=1.0,
        save_number=5,
    )

    assert actual_steps == 10
    assert iterations_per_save == 2
