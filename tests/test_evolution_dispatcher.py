from euskera.evolution import dispatcher


def test_dispatcher_selects_only_requested_integrator(monkeypatch):
    calls=[]
    def old(*args,**kwargs):
        calls.append(('old',kwargs));return 'old-result'
    def new(*args,**kwargs):
        calls.append(('new',kwargs));return 'new-result'
    monkeypatch.setattr(dispatcher.evolut_routines,'PKP',old)
    monkeypatch.setattr(dispatcher.absorbing_evolution,'evolve',new)
    def run(enabled):
        return dispatcher.run_evolution(1,None,None,None,1,None,None,
            {'absorber_enabled':enabled},{},{},absorber='mask',absorption_balance='history')
    assert run(False)=='old-result'
    assert 'absorber' not in calls[-1][1]
    assert run(True)=='new-result'
    assert calls[-1][1]['absorption_balance']=='history'
    assert [c[0] for c in calls]==['old','new']
