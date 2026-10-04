import importlib
import pytest
import numpy as np
from euskera.evolution.integrators import dispatcher, IntegratorParameters, EvolutionState, EvolutionGrids
from euskera.evolution.preparation import TimePlan


def test_dispatcher_selects_only_requested_integrator(monkeypatch):
    plan = TimePlan(dt=.1, num_steps=10, save_every=2)
    params = IntegratorParameters(opening_half_kick=True, num_threads=1,
        cmass=0., resol=4, lambda_value=0., sample_positions=None)
    psi = np.zeros((1, 4, 4, 4), dtype=complex)
    rho = np.zeros((4, 4, 4))
    phi = np.zeros_like(rho)
    state = EvolutionState(psi=psi, rho=rho, phi=phi)
    assert state.psi is psi and state.rho is rho and state.phi is phi
    radius = np.zeros((4, 4, 4))
    k_squared = np.ones((4, 4, 4))
    real_k_squared = np.ones((4, 4, 3))
    grids = EvolutionGrids(radius=radius, k_squared=k_squared,
                           real_fft_k_squared=real_k_squared)
    assert grids.radius is radius
    assert grids.k_squared is k_squared
    assert grids.real_fft_k_squared is real_k_squared
    calls=[]
    def old(*args,**kwargs):
        assert args[1] is state
        assert args[2] is params
        assert args[3] is grids
        calls.append(('old',kwargs));return 'old-result'
    def new(*args,**kwargs):
        assert args[1] is state
        assert args[2] is params
        assert args[3] is grids
        calls.append(('new',kwargs));return 'new-result'
    monkeypatch.setattr(dispatcher.pkp,'PKP',old)
    monkeypatch.setattr(dispatcher.absorbing,'evolve',new)
    def run(enabled):
        return dispatcher.run_evolution(1,state,params,grids,None,None,
            {'absorber_enabled':enabled},{},{},time_plan=plan,absorber='mask',absorption_balance='history')
    assert run(False)=='old-result'
    assert 'absorber' not in calls[-1][1]
    assert run(True)=='new-result'
    assert calls[-1][1]['absorption_balance']=='history'
    assert [c[0] for c in calls]==['old','new']
    assert all(options['time_plan'] is plan for _, options in calls)


@pytest.mark.parametrize('legacy,canonical', [
    ('evolut_routines', 'pkp'),
    ('absorbing_evolution', 'absorbing'),
    ('dispatcher', 'dispatcher'),
])
def test_legacy_integrator_imports_share_canonical_modules(legacy, canonical):
    old = importlib.import_module('euskera.evolution.' + legacy)
    new = importlib.import_module('euskera.evolution.integrators.' + canonical)
    assert old is new  # Includes backend flags and cached module state.


def test_public_pkp_exports_remain_the_canonical_function():
    import euskera
    from euskera.evolution import PKP
    from euskera.evolution.integrators import pkp
    assert euskera.PKP is PKP is pkp.PKP
