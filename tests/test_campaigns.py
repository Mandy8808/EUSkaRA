"""Campaign labels, archive identity and metadata-only notebook selection."""
import csv
import json
from pathlib import Path
import shutil
import warnings

import numpy as np
import pytest

from euskara import evolve
from euskara.io import OutputConfig
from euskara.io.analysis import discover_runs, select_run

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "runs"


def test_catalogue_matches_reference_parameters_without_loading_arrays(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("The inventory must not open NumPy archives")

    monkeypatch.setattr(np, "load", forbidden)
    with (ARCHIVE / "catalog.csv").open(newline="") as stream:
        entries = list(csv.DictReader(stream))
    reference = {line.split("/")[1] for line in (ARCHIVE / "SHA256SUMS").read_text().splitlines()
                 if line.endswith("/parameters.txt")}
    assert len(entries) == len(reference) == 10
    assert {row["directory"] for row in entries} == reference
    for name in ("SHA256SUMS", "catalog.csv"):
        shutil.copyfile(ARCHIVE / name, tmp_path / name)
    for name in reference:
        folder = tmp_path / name
        folder.mkdir()
        shutil.copyfile(ARCHIVE / name / "parameters.txt", folder / "parameters.txt")
        (folder / "end_save_line_rho.npz").touch()
    rows = {Path(row["path"]).name: row for row in discover_runs(tmp_path)}
    for entry in entries:
        row = rows[entry["directory"]]
        assert row["historical"]
        for field in ("case", "experiment", "model", "polarization"):
            assert row[field] == (entry[field] or None)
        for field in ("gridlength", "resolution", "duration"):
            assert row[field] == float(entry[field])
    assert rows["profile_ell_n_1"]["ell"] == 1
    assert rows["profile_collition_radial_linear_n_0"]["nodes"] == [0, 0]
    assert rows["profile_multifrequency_0"]["nodes"] is None
    assert rows["profile_proca_radial_n_1"]["nodes"] == [1]

    # Reusing a path does not turn a different run into a catalogue reference.
    path = tmp_path / "profile_proca_radial_n_1"
    (path / "parameters.txt").write_text("resol >>> 42\n")
    row, = discover_runs(path)
    assert not row["historical"] and row["case"] is row["nodes"] is None
    assert row["resolution"] == 42


@pytest.mark.parametrize("legacy", [False, True])
def test_campaign_round_trip_respects_custom_address_and_text_reader(tmp_path, legacy):
    labels = dict(experiment="gaussian", case="central_mass", variant="L4_R4")
    destination = tmp_path / "user-defined"
    output = OutputConfig(address=str(destination), save_number=1, campaign=labels)
    model = {"gaussian_function": [
        dict(positions_gaussiana=[0., 0., 0.], sigma=[1., 1., 1.], amplitude=1.)]}
    options = dict(salva_data_update=output.to_dict()) if legacy else dict(output_config=output)
    evolve(model, evolution_config=dict(resol=4, gridlength=4., tmax=.02, cmass=1.), **options)
    metadata = destination / "run_metadata.json"
    data = json.loads(metadata.read_text())
    assert data["output"]["campaign"] == labels
    assert output.campaign == labels
    for source in ("json", "text"):
        if source == "text":
            metadata.unlink()
        inventory = discover_runs(tmp_path)
        row, = inventory
        assert {k: row[k] for k in labels} == labels
        assert row["model"] == "gaussian_function"
        assert row["polarization"] is row["nodes"] is None
        assert select_run(tmp_path, inventory, index=0)[0] == destination


def test_metadata_precedence_and_no_inference_from_a_path(tmp_path):
    run = tmp_path / "proca_circular" / "n0"
    run.mkdir(parents=True)
    (run / "parameters.txt").write_text("resol >>> 32\n")
    meta = dict(field_components=3, models={"soliton": [{}]},
                evolution=dict(field_representation="vector", resol=48))
    path = run / "run_metadata.json"
    path.write_text(json.dumps(meta))
    row, = discover_runs(tmp_path)
    assert row["nodes"] is row["case"] is row["polarization"] is None
    assert row["model"] == "soliton" and row["resolution"] == 48
    assert row["field_components"] == 3 and row["field_representation"] == "vector"
    meta["output"] = dict(campaign=dict(experiment="multifrequency", case="nx0_ny1_nz2", nodes=[0, 1, 2]))
    path.write_text(json.dumps(meta))
    row, = discover_runs(tmp_path)
    assert row["nodes"] == [0, 1, 2] and not row["historical"]


@pytest.mark.parametrize("bad", [
    {"experiment": ""}, {"case": "../n1"}, {"variant": "L80/R180"},
    {"nodes": []}, {"nodes": [True]}, {"nodes": [-1]}, {"nodes": [0.2]},
    {"unknown": "test"},
])
def test_bad_campaign_is_rejected_before_output(tmp_path, bad):
    labels = dict(experiment="proca_linear", case="n0")
    labels.update(bad)
    with pytest.raises(ValueError, match="campaign"):
        OutputConfig(address=str(tmp_path / "new"), campaign=labels)
    assert not (tmp_path / "new").exists()


@pytest.mark.parametrize("number", range(1, 7))
def test_inventory_cell_preserves_row_numbers_and_missing_values(tmp_path, number, read_notebook):
    import pandas as pd

    nb, = (ROOT / "notebooks/analysis").glob(f"{number:02d}_*.ipynb")
    cell, = ("".join(c["source"]) for c in read_notebook(nb)["cells"]
             if "inventory = discover_runs(" in "".join(c["source"]))
    for label, payload in [("a", "{"), ("b", '{"evolution":{"resol":32}}')]:
        run = tmp_path / "runs" / label
        run.mkdir(parents=True)
        (run / "run_metadata.json").write_text(payload)
    displayed = []
    scope = dict(pd=pd, ROOT=tmp_path, discover_runs=discover_runs, display=displayed.append)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        exec(cell, scope)
    assert pd.api.types.is_numeric_dtype(scope["table"]["resolution"])
    assert pd.isna(scope["table"].loc[0, "resolution"])
    frame, = displayed
    assert list(frame.index) == [0, 1]
    assert frame.loc[1, "nodes"] == "—"
    assert frame.loc[1, "resolution"] == 32
    assert frame.loc[1, "path"] == scope["inventory"][1]["path"]


def test_catalogue_only_run_explains_how_to_restore_it(tmp_path):
    name = "profile_soliton_n_1"
    for filename in ("catalog.csv", "SHA256SUMS"):
        shutil.copyfile(ARCHIVE / filename, tmp_path / filename)
    profile = tmp_path / name
    profile.mkdir()
    shutil.copyfile(ARCHIVE / name / "parameters.txt", profile / "parameters.txt")
    rows = discover_runs(tmp_path)
    assert rows[0]["historical"] and not rows[0]["streams"]
    command = "python scripts/fetch_data.py --campaign " + name
    assert command in rows[0]["status"]
    with pytest.raises(ValueError, match="fetch_data.py --campaign profile_soliton_n_1"):
        select_run(tmp_path, rows, index=0)
