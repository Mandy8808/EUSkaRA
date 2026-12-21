"""Cross-method regression tests with synthetic and physical boundaries."""
import numpy as np
import pytest
from scipy.integrate import solve_ivp

from euskara.backgrounds import solvers, fitting, systemMultifrequency, MatrizDXDu
from euskara.backgrounds.diagnostics import audit_nodes


def test_partial_integration_cannot_satisfy_boundary():
    def rhs(r, y, arg):
        return [y[0]**2, 2*y[0]*y[1]]

    partial = solve_ivp(rhs, [0., 1.], [2., 1.], args=(None,),
                        t_eval=np.linspace(0, 1, 100), rtol=1e-7, atol=1e-8)
    assert not partial.success and partial.t[-1] < .5
    with pytest.raises(RuntimeError, match="Invalid integration"):
        fitting(rhs, [2., 1.], [True, False], [True, False],
                [partial.y[0, -1]], [False, True], [0., 1.])


def test_iteration_limit_never_returns_untested_newton_update():
    history = []
    with pytest.raises(RuntimeError, match="iteration limit"):
        fitting(lambda r, y, arg: np.zeros(2), [2., 1.], [True, False],
                [True, False], [0.], [False, True], [0., 1.], klim=0, history=history)
    assert history[0]['residual'] == 2.


@pytest.mark.parametrize("n,gamma", [(1, 1), (2, 0), (3, 0), (4, 0)])
@pytest.mark.parametrize("r", [0., .4])
def test_sensitivity_matrix_is_the_derivative_of_the_ode(n, gamma, r):
    y = np.linspace(.1, .9, 4*n)
    arg = [n, .7, gamma]
    delta = 1e-6
    numerical = np.column_stack([
        (systemMultifrequency(r, y+delta*d, arg) -
         systemMultifrequency(r, y-delta*d, arg))/(2*delta)
        for d in np.eye(4*n)])
    np.testing.assert_allclose(MatrizDXDu(r, y, arg), numerical, atol=1e-9)


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_shooting_uses_a_matching_event_pair_per_field(n):
    ini = [v for i in range(n) for v in (.1*(i+1), 0.)] + [0.]*n
    u, r, roots = solvers.MultFreq_solveG2(ini, n, [[.1, .5]]*n, .05, klim=1)
    assert len(roots) == len(u) == n
    assert r == .05 and all(len(row) == 0 for row in roots)

    # Proportional ground-state components have a shared gravitational potential.
    # This exercises actual bracket updates and all C sensitivity columns.
    amps = np.arange(1., n+1)
    amps /= np.linalg.norm(amps)
    seed = solvers.shooting(amps, [0]*n, [[.8, 1.]]*n, r_max=7.)
    assert seed.converged and seed.iterations > 1
    fitted = solvers.fitting(seed)
    global_fit = solvers.collocation(seed, nodes=[0]*n, amplitudes=amps, r_max=7.)
    np.testing.assert_allclose(fitted.fractions, amps**2, atol=1e-8)
    np.testing.assert_allclose(fitted.profiles, global_fit.profiles[:, ::2], atol=2e-7)


def test_inactive_middle_field_retains_its_index():
    seed = solvers.shooting([.6, 0., .8], [0, 0, 0], [[.8, 1.], [0., 0.], [.8, 1.]],
                            r_max=5.)
    fit = solvers.fitting(seed, r_max=5.)
    assert fit.nodes == (0, 0, 0)
    np.testing.assert_allclose(fit.profiles[0]*4, fit.profiles[2]*3, atol=1e-9)
    np.testing.assert_array_equal(fit.profiles[1], 0.)
    assert fit.particle_numbers[1] == 0.


def test_shooting_exhaustion_is_only_a_seed():
    trial = solvers.shooting([1.], [0], [[2., 4.]], r_max=20., max_iter=1)
    assert not trial.converged and trial.r[-1] < 20.
    with pytest.raises(RuntimeError, match="seed"):
        trial.validate()


@pytest.mark.parametrize('gamma,coupling', [(0, 1.), (1, 0.)])
def test_radial_factor_and_interaction_match_between_solvers(gamma, coupling):
    seed = solvers.shooting([1.], [0], [[.001, 2.]], r_max=10., gamma=gamma, Lambda=coupling)
    a = solvers.fitting(seed)
    b = solvers.collocation(seed, nodes=[0], amplitudes=[1.], r_max=10., points=len(a.r))
    np.testing.assert_allclose(a.profiles, b.profiles, atol=2e-7)
    np.testing.assert_allclose(a.energies, b.energies, atol=2e-7)
    np.testing.assert_allclose(a.total_particles, b.total_particles, rtol=2e-7)


@pytest.fixture(scope="module")
def multifrequency():
    # Initial amplitudes deliberately differ from the final prescribed-N solution.
    seed = solvers.shooting([.28, .25], [0, 1], [[.001, 2.]]*2, r_max=20.)
    assert seed.converged
    return solvers.fitting(seed)


def test_mixed_and_amplitude_constraints_recover_same_branch(multifrequency):
    a = multifrequency
    for constraints in (dict(amplitudes=a.central_amplitudes),
                        dict(amplitudes=[.28, None], particle_numbers=[None, a.particle_numbers[1]]),
                        dict(particle_numbers=a.particle_numbers)):
        b = solvers.collocation(a, nodes=[0, 1], r_max=20., points=len(a.r), **constraints)
        assert b.validate()
        np.testing.assert_allclose(b.profiles, a.profiles, atol=2e-7)
        np.testing.assert_allclose(b.energies, a.energies, atol=2e-7)
        assert abs(b.potential[-1]+20*b.potential_derivative[-1]) < 1e-9
    assert a.residuals['boundary'] <= 1e-10


def test_particle_continuation_and_pickle_free_round_trip(multifrequency, tmp_path):
    sol = solvers.collocation(multifrequency, nodes=[0, 1], r_max=60.,
                              total_particles=43.5, fractions=[.4, .6],
                              continuation=[[.2, .8], [.3, .7]])
    assert len(sol.history) == 3 and sol.nodes == (0, 1)
    np.testing.assert_allclose(sol.particle_numbers, [17.4, 26.1], rtol=2e-7)
    np.testing.assert_allclose(sol.energies, [-.4573027264, -.2640578400], atol=2e-7)
    np.testing.assert_allclose(sol.central_amplitudes, [.2841005102, .2560013255], atol=2e-7)
    assert sol.summary()['converged']
    target = tmp_path / 'profile.npz'
    sol.save(target)
    reread = solvers.BackgroundResult.load(target)
    np.testing.assert_array_equal(reread.profiles, sol.profiles)
    assert reread.history == sol.history
    assert reread.residuals == sol.residuals
    np.testing.assert_allclose(reread.particle_numbers, sol.particle_numbers, rtol=1e-13)


@pytest.mark.parametrize("invalid", [
    {}, dict(amplitudes=[.28, .25], particle_numbers=[None, 2.]),
    dict(amplitudes=[.28, None]), dict(total_particles=1., fractions=[.1, .8]),
    dict(particle_numbers=[1., -1.]), dict(total_particles=43.5, fractions=[0., 1.]),
])
def test_independent_constraint_per_active_field(multifrequency, invalid):
    with pytest.raises(ValueError):
        solvers.collocation(multifrequency, nodes=[0, 1], r_max=20., **invalid)


def test_node_validation_excludes_outer_zero_and_detects_wrong_branch(multifrequency):
    a = multifrequency
    audit_nodes(a.r, a.profiles, (0, 1))
    with pytest.raises(RuntimeError, match="nodes"):
        solvers.collocation(a, nodes=[0, 0], r_max=20., amplitudes=a.central_amplitudes)
