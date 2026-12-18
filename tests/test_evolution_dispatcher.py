import numpy as np
from euskara.evolution.integrators import dispatcher, IntegratorParameters, EvolutionState, EvolutionGrids
from euskara.evolution.preparation import TimePlan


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


def test_public_pkp_exports_remain_the_canonical_function():
    import euskara
    from euskara.evolution import PKP
    from euskara.evolution.integrators import pkp
    assert euskara.PKP is PKP is pkp.PKP
