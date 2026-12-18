"""Advisory limits must report issues without changing or interrupting evolution."""
import csv
import warnings
import numpy as np
import pytest
from euskara import EvolutionConfig
from euskara.evolution.absorber import build_absorber
from euskara.io.absorption import AbsorptionHistory
from euskara.observables.absorption_validation import (
    AbsorptionTolerances, AbsorptionValidationWarning, assess_absorption,
)


def test_assessment_keeps_missing_disabled_and_nonfinite_distinct():
    with pytest.warns(AbsorptionValidationWarning) as caught:
        rows = assess_absorption({'core_mass_change': .02, 'interior_field_error': float('nan')},
            AbsorptionTolerances(backscatter_fraction=None))
    assert len(caught) == 2
    status = {row['metric']: row['status'] for row in rows}
    assert status['core_mass_change'] == 'warning'
    assert status['interior_field_error'] == 'nonfinite'
    assert status['backscatter_fraction'] == 'disabled'
    assert status['mass_balance_error'] == 'not_measured'
    assert assess_absorption({'core_mass_change': .02},
        AbsorptionTolerances(core_mass_change=.03))[3]['status'] == 'within_limit'


def test_balance_warning_once_preserves_subsequent_output(tmp_path):
    with pytest.warns(UserWarning, match='Absorption mass balance') as caught:
        with AbsorptionHistory(tmp_path, [1.], balance_tolerance=.01) as history:
            history.add(np.array([.1]))
            history.write(1, .1, [.8])  # Deliberately inconsistent ledger to test reporting.
            history.write(2, .2, [.7])
    assert len(caught) == 1
    with (tmp_path/'absorption_history.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    assert [int(row['step']) for row in rows] == [0, 1, 2]
    assert float(rows[-1]['mass_balance_error']) == pytest.approx(-.2)


def test_disabled_balance_warning(tmp_path):
    with warnings.catch_warnings(record=True) as caught:
        with AbsorptionHistory(tmp_path, [1.], balance_tolerance=None) as history:
            history.write(1, .1, [.5])
    assert not caught


def test_width_threshold_only_changes_warning():
    axis = np.array([-.5, .5])
    kwargs = dict(gridlength=4., resol=4, absorber_enabled=True, absorber_width=1., absorber_strength=.5)
    with pytest.warns(UserWarning, match='fewer than 8 cells'):
        first = build_absorber(axis[:,None,None],axis[None,:,None],axis[None,None,:],EvolutionConfig(**kwargs),.1)
    with warnings.catch_warnings(record=True) as caught:
        second = build_absorber(axis[:,None,None],axis[None,:,None],axis[None,None,:],
                               EvolutionConfig(**kwargs,absorber_min_width_cells=None),.1)
    assert not caught
    np.testing.assert_array_equal(first.factor,second.factor)


@pytest.mark.parametrize('value', [0, -1, float('nan'), float('inf'), True])
def test_invalid_thresholds_are_configuration_errors(value):
    with pytest.raises(ValueError): AbsorptionTolerances(core_mass_change=value)
    with pytest.raises(ValueError): EvolutionConfig(absorber_balance_tolerance=value)
    with pytest.raises(ValueError): EvolutionConfig(absorber_min_width_cells=value)
