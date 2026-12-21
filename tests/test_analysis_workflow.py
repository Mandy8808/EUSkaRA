"""Analytical and stored-stream checks for generic analysis (no evolution)."""
import json
from pathlib import Path

import numpy as np
import pytest
from euskara.io.analysis import discover_runs, select_run, mass_history, iter_output
from euskara.postprocessing import signal_spectrum, radial_history
from euskara.io import OutputConfig, SaveRule
from euskara.io.selected_output import OutputSchedule


def make_run(path, fmt='hdf5', absorption=False):
    path.mkdir(parents=True)
    config=OutputConfig(address=str(path),format=fmt,save_number=15,
        rules=[SaveRule('volume',['psi']),SaveRule('line',['psi'],['x']),
               SaveRule('plane',['rho','psi'],['xy']),SaveRule('diagnostics',['Numb_Part','Energ','Pi'])])
    axis=-8+(np.arange(16)+.5)
    schedule=OutputSchedule(config,15.,dict(Numb_Part=True,Energ=True,Pi=True))
    schedule.prepare([axis]*3)
    for i in range(16):
        psi=np.ones((1,16,16,16),complex)*np.exp(-1j*.4*i)
        schedule.save(schedule.outputs_at(i,float(i)),i,float(i),abs(psi[0])**2,psi,psi[0].real*0,
                      dict(Numb_Part=[4096.,[4096.]],Energ=-1.,Pi=[0.,0.,0.]))
    schedule.close()
    (path/'run_metadata.json').write_text(json.dumps(dict(evolution=dict(gridlength=16.,resol=16,tmax=15.,absorber_enabled=absorption))))


@pytest.fixture
def run_inventory(tmp_path):
    for i, name in enumerate(("first", "last"), 1):
        run = tmp_path / "runs" / name
        run.mkdir(parents=True)
        (run / "run_metadata.json").write_text(json.dumps({
            "field_components": i, "evolution": {"resol": 16*i, "gridlength": 12, "tmax": 8},
        }))
        # A metadata-only selection must not open the field archive.
        (run / "end_save_line_rho.npz").touch()
    return discover_runs(tmp_path / "runs")


def test_select_run_uses_displayed_order_and_explicit_choice(tmp_path, run_inventory, monkeypatch):
    monkeypatch.setenv("EUSKARA_ANALYSIS_OUTPUT", "runs/first")
    selected = tmp_path / "runs" / "last"
    run, settings, streams = select_run(tmp_path, run_inventory[::-1], index=0)
    assert run == selected
    assert settings == {"resol": 32, "gridlength": 12, "tmax": 8, "field_components": 2}
    assert "line_x_rho" in streams
    assert select_run(tmp_path, [], path="runs/last")[0] == selected
    assert select_run(tmp_path / "other", [], path=selected)[0] == selected
    assert select_run(tmp_path, [])[0] == tmp_path / "runs" / "first"


@pytest.mark.parametrize("index", [-1, 2, 0.5, True, "1"])
def test_select_run_rejects_bad_indices_even_with_env(tmp_path, run_inventory, monkeypatch, index):
    monkeypatch.setenv("EUSKARA_ANALYSIS_OUTPUT", "runs/first")
    with pytest.raises(ValueError, match="RUN_INDEX"):
        select_run(tmp_path, run_inventory, index=index)


def test_select_run_stops_before_writing(tmp_path, run_inventory, monkeypatch):
    monkeypatch.delenv("EUSKARA_ANALYSIS_OUTPUT", raising=False)
    with pytest.raises(ValueError, match="RUN_PATH"):
        select_run(tmp_path, run_inventory)
    with pytest.raises(ValueError, match="not both"):
        select_run(tmp_path, run_inventory, index=0, path="runs/last")
    with pytest.raises(ValueError, match="Empty inventory"):
        select_run(tmp_path, [], index=0)
    with pytest.raises(FileNotFoundError):
        select_run(tmp_path, [], path="missing")
    with pytest.raises(ValueError, match="No saved outputs"):
        select_run(tmp_path, [], path="runs")
    assert not (tmp_path / "runs" / "analysis").exists()


@pytest.mark.parametrize("number", range(1, 7))
def test_analysis_notebook_selects_requested_run(tmp_path, run_inventory, monkeypatch, number):
    folder = Path(__file__).resolve().parents[1] / "notebooks" / "analysis"
    notebook, = folder.glob(f"{number:02d}_*.ipynb")
    cells = json.loads(notebook.read_text())["cells"]
    source, = ("".join(c["source"]) for c in cells
               if c["cell_type"] == "code" and "RUN_PATH =" in "".join(c["source"]))
    scope = dict(ROOT=tmp_path, inventory=run_inventory, select_run=select_run)
    monkeypatch.setenv("EUSKARA_ANALYSIS_OUTPUT", "runs/last")
    exec(source, scope)
    assert scope["RUN"] == tmp_path / "runs" / "last"
    exec(source.replace("RUN_INDEX = None", "RUN_INDEX = 0"), scope)
    assert scope["RUN"] == tmp_path / "runs" / "first"
    exec(source.replace('RUN_PATH = ""', 'RUN_PATH = "runs/first"'), scope)
    assert scope["RUN"] == tmp_path / "runs" / "first"
    monkeypatch.delenv("EUSKARA_ANALYSIS_OUTPUT")
    with pytest.raises(ValueError, match="RUN_PATH"):
        exec(source, scope)
    assert scope["RUN"] is None and scope["OUT"] is None


@pytest.mark.parametrize("energy", [-0.4, 0.4])
def test_signed_complex_frequency(energy):
    # Ten complete cycles avoid rounding the FFT peak to a neighbouring bin.
    t = np.arange(1024) * (2 * np.pi * 10 / (abs(energy) * 1024))
    wave = np.exp(1j * (0.32 - energy * t))
    result = signal_spectrum(t, wave, complex_phase=True)
    assert result["phase_omega"] == pytest.approx(energy)
    assert result["peak_omega"] == pytest.approx(energy)
    assert signal_spectrum(t, abs(wave)**2)["peak_omega"] is None


def test_notebook_resolves_two_carriers_and_their_beat(tmp_path):
    import pandas as pd
    import matplotlib.pyplot as plt

    path = Path(__file__).resolve().parents[1]/"notebooks/analysis/03_frequency_analysis.ipynb"
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(path.read_text())["cells"]}
    t = 20.+np.arange(512)*.25
    step = 2*np.pi/(len(t)*.25)
    psi = np.exp(1j*40*step*t)+.4*np.exp(-1j*24*step*t)
    spectra = dict(phase=signal_spectrum(t, psi, complex_phase=True),
                   density=signal_spectrum(t, abs(psi)**2))
    scope = dict(t=t, psi=psi, spectra=spectra, np=np, pd=pd, plt=plt, OUT=tmp_path,
                 COMPONENT=0, display=lambda frame: None, finish=lambda fig, name: plt.close(fig))
    for cell in ("peak-table", "spectrogram-density"):
        exec(cells[cell], scope)
    peaks = pd.read_csv(tmp_path/"frequency_peaks.csv")
    np.testing.assert_allclose(peaks.loc[peaks.observable == "phase", "omega"], [-40*step, 24*step])
    np.testing.assert_allclose(peaks.loc[peaks.observable == "density", "omega"], [64*step])
    with np.load(tmp_path/"density_spectrogram.npz") as data:
        assert data["time"][0] == pytest.approx(t[0]+32.)
        np.testing.assert_allclose(data["omega"][data["power"].argmax(axis=0)], 64*step)
    assert scope["density_spectrogram"](t[:31], abs(psi[:31])**2) is None
    assert scope["peak_table"]({"density": signal_spectrum(t, np.ones_like(t))}).empty


def test_frequency_sign_and_sampling():
    t=np.arange(128)*.1;omega=2*np.pi*8/(128*.1)
    density=signal_spectrum(t,2+np.cos(omega*t))
    assert density['peak_omega']==pytest.approx(omega)
    assert signal_spectrum(t,np.ones_like(t))['peak_omega'] is None
    with pytest.raises(ValueError,match='uniform'):
        signal_spectrum(t+np.linspace(0,1,len(t))**2,np.ones_like(t))
    y=np.exp(-1j*omega*t);y[12]=0
    assert signal_spectrum(t,y,complex_phase=True)['phase_omega'] is None


@pytest.mark.parametrize("n,dt", [(8, 1.), (64, .125), (100, .3)])
def test_real_nyquist_is_a_single_positive_endpoint(n, dt):
    k = np.arange(n)
    result = signal_spectrum(7. + dt*k, 2. + (-1.)**k)
    assert result["peak_omega"] == pytest.approx(np.pi/dt)
    assert result["omega"][-1] == pytest.approx(result["nyquist"])
    assert np.count_nonzero(np.isclose(result["omega"], np.pi/dt)) == 1
    assert result["power"][-1] == pytest.approx(np.hanning(n).sum()**2)


@pytest.mark.parametrize("n", [63, 64])
@pytest.mark.parametrize("complex_input", [False, True])
def test_density_bins_match_the_full_fft_without_dc_or_power_rescaling(n, complex_input):
    rng = np.random.default_rng(42)
    y = rng.normal(size=n)
    if complex_input:
        y = y + 1j*rng.normal(size=n)
    result = signal_spectrum(np.arange(n)*.25, y)
    expected = np.fft.fft((y - y.mean()) * np.hanning(n))[1:n//2 + 1]
    np.testing.assert_allclose(result["power"], abs(expected)**2, atol=1e-12)
    np.testing.assert_allclose(result["omega"], result["bin_width"] * np.arange(1, n//2 + 1))
    if n % 2:
        assert result["omega"][-1] == pytest.approx(result["nyquist"] - result["bin_width"]/2)


@pytest.mark.parametrize("k", [-31, 31, 32])
def test_complex_spectrum_keeps_signed_bins_near_nyquist(k):
    t = np.arange(64) * .25
    omega = 2*np.pi*k / (64*.25)
    result = signal_spectrum(t, np.exp(-1j*omega*t), complex_phase=True)
    assert result["peak_omega"] == pytest.approx(omega)
    assert len(result["omega"]) == 64
    assert np.all(np.diff(result["omega"]) > 0)
    if abs(k) < 32:  # Exactly at Nyquist the phase increments have ambiguous sign.
        assert result["phase_omega"] == pytest.approx(omega)


@pytest.mark.parametrize('fmt',['npz','hdf5'])
def test_saved_stream_analysis(tmp_path,fmt):
    path=tmp_path/'run';make_run(path,fmt)
    assert len(discover_runs(tmp_path))==1
    assert len(list(iter_output(path,'volume_psi',start=1,stop=8,stride=3)))==3
    radial=radial_history(path,np.arange(0,7,1),stride=3)
    np.testing.assert_allclose(radial['profiles'],1.)
    np.testing.assert_allclose(radial['time'],[0,3,6,9,12,15])
    np.testing.assert_allclose(mass_history(path)['balance'],0)


def test_missing_ledger_is_not_zero_loss(tmp_path):
    path=tmp_path/'run';make_run(path,absorption=True)
    assert mass_history(path)['absorbed'] is None
    assert mass_history(path)['balance'] is None


def test_late_history_uses_first_saved_total(tmp_path,monkeypatch):
    from euskara.io import analysis
    path=tmp_path/'run';make_run(path,absorption=True)
    (path/'absorption_history.csv').write_text('time,mass_absorbed_total\n0,0\n2,10\n3,20\n')
    monkeypatch.setattr(analysis,'read_output',lambda *args,**kwargs:dict(
        time=np.array([2.,3.]),data=dict(mass_total=np.array([90.,80.]))))
    result=mass_history(path)
    np.testing.assert_allclose(result['balance'],0)
    assert result['reference_time']==2.
