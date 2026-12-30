"""Verify offline selection, strict CI behavior and partially downloaded runs."""
import json
import shutil
import subprocess

import numpy as np
import pytest

from euskara.backgrounds import load_profile
from euskara.io import available_outputs, read_grid, read_output
from euskara.io.analysis import discover_runs, select_run
from euskara.visualization import Visualization
from scripts import fetch_data


POINTER = b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"a"*64 + b"\nsize 10000000\n"


def test_only_valid_unfetched_inputs_are_optional(lfs_input, monkeypatch, tmp_path):
    path = tmp_path / "example.ipynb"
    monkeypatch.delenv("EUSKARA_REQUIRE_LFS", raising=False)
    with pytest.raises(FileNotFoundError):
        lfs_input(path)
    path.write_bytes(POINTER.split(b"oid")[0])
    with pytest.raises(ValueError, match="Malformed"):
        lfs_input(path)
    path.write_bytes(POINTER)
    with pytest.raises(pytest.skip.Exception, match="fetch_data.py tests"):
        lfs_input(path)
    monkeypatch.setenv("EUSKARA_REQUIRE_LFS", "1")
    with pytest.raises(pytest.fail.Exception, match="Git LFS"):
        lfs_input(path)
    path.write_bytes(b"{}")
    assert lfs_input(path) == path


@pytest.mark.parametrize("trusted", [True, False])
def test_unfetched_run_keeps_labels_and_never_uses_pickle(tmp_path, monkeypatch, trusted):
    root = tmp_path / "runs"
    run = root / "example"
    run.mkdir(parents=True)
    (root / "catalog.csv").write_text("directory\nexample\n")
    (run / "parameters.txt").write_text("resol >>> 32\nNumb_Part >>> True\n")
    for stem in ("end_grid", "end_save_line_rho", "end_save_energies"):
        (run / f"{stem}.npz").write_bytes(POINTER)
    monkeypatch.setattr(np, "load", lambda *a, **k: pytest.fail("Opened a pointer as an archive"))
    inventory = discover_runs(root)
    row, = inventory
    assert row["resolution"] == 32 and row["streams"] == ""
    assert "fetch_data.py --campaign example" in row["status"]
    assert available_outputs(run) == {}
    with pytest.raises(ValueError, match="Git LFS"):
        select_run(tmp_path, inventory, index=0)
    for stream in ("line_x_rho", "save_energies_Numb_Part"):
        with pytest.raises(ValueError, match="Git LFS"):
            read_output(run, stream, trusted=trusted)
    with pytest.raises(ValueError, match="Git LFS"):
        read_grid(run)
    with pytest.raises(ValueError, match="Git LFS"):
        Visualization(run / "end_grid.npz").loadData(trusted=trusted)
    profile = tmp_path / "profiles" / "input.npz"
    profile.parent.mkdir()
    profile.write_bytes(POINTER)
    with pytest.raises(ValueError, match="fetch_data.py profiles"):
        load_profile(profile, trusted=trusted)


@pytest.mark.parametrize("selective", [False, True])
def test_partial_download_keeps_valid_streams(tmp_path, selective):
    run = tmp_path / "partial"
    run.mkdir()
    (run / "parameters.txt").write_text("resol >>> 3\n")
    if selective:
        (run / "output_manifest.json").write_text(json.dumps({"streams": {
            f"line_x_{var}": dict(geometry="line", variable=var, axes=["x"], format="npz")
            for var in ["rho", "psi"]
        }}))
    prefix = "line_x_" if selective else "save_line_"
    (run / f"end_{prefix}psi.npz").write_bytes(POINTER)
    np.savez(run / f"end_{prefix}rho.npz", snapshot_index=[0], time=[0.],
             **{prefix+"rho0": np.arange(3)})
    (run / "end_grid.npz").write_bytes(POINTER)
    assert not available_outputs(run)
    with pytest.raises(ValueError, match="Git LFS"):
        read_output(run, "line_x_rho")
    np.savez(run / "end_grid.npz", **{axis: np.arange(3) for axis in "xyz"})
    inventory = discover_runs(tmp_path)
    assert "Partial download" in inventory[0]["status"]
    path, _, streams = select_run(tmp_path, inventory, index=0)
    assert list(streams) == ["line_x_rho"]
    np.testing.assert_array_equal(read_output(path, "line_x_rho")["data"], [[0, 1, 2]])
    with pytest.raises(ValueError, match="Git LFS"):
        read_output(path, "line_x_psi")


def test_download_groups_exclude_campaigns_and_untracked_files(tmp_path, monkeypatch):
    if not shutil.which("git"):
        pytest.skip("This test needs a local Git executable")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(fetch_data, "ROOT", tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "runs/one").mkdir(parents=True)
    (tmp_path / "runs/catalog.csv").write_text("directory\none\n")
    (tmp_path / "profiles").mkdir()
    profile = tmp_path / "profiles/reference.npz"
    campaign = tmp_path / "runs/one/end_grid.npz"
    for path in (profile, campaign):
        path.write_bytes(POINTER)
    workflow = tmp_path / "notebooks/workflows/00_complete_scientific_workflow.ipynb"
    workflow.parent.mkdir(parents=True)
    workflow.write_bytes(POINTER)
    workflow.with_name("another.ipynb").write_bytes(POINTER)
    subprocess.run(["git", "add", "profiles", "runs", "notebooks"], cwd=tmp_path, check=True)
    assert fetch_data.inputs(tmp_path, ["workflow"]) == [workflow]
    assert fetch_data.main(["workflow", "--check"]) == 1
    (tmp_path / "profiles/personal.npz").write_bytes(POINTER)
    assert fetch_data.inputs(tmp_path, ["tests", "profiles"]) == [profile]
    assert fetch_data.inputs(tmp_path, [], "one") == [campaign]
    with pytest.raises(ValueError, match="catalog.csv"):
        fetch_data.inputs(tmp_path, [], "../profiles")
    assert fetch_data.main(["profiles", "--check"]) == 1
    assert profile.read_bytes() == POINTER
    calls = []
    real_run = subprocess.run

    def fake_pull(cmd, **kwargs):
        if cmd[:3] != ["git", "lfs", "pull"]:
            return real_run(cmd, **kwargs)
        calls.append(cmd)
        if len(calls) == 2:
            profile.write_bytes(b"data")

    monkeypatch.setattr(subprocess, "run", fake_pull)
    assert fetch_data.main(["tests"]) == 2  # A successful command left a pointer.
    assert fetch_data.main(["tests"]) == 0
    assert fetch_data.main(["tests", "--check"]) == 0
    assert fetch_data.main(["tests"]) == 0
    assert calls == [["git", "lfs", "pull", "--include=profiles/reference.npz", "--exclude="]] * 2
    assert campaign.read_bytes() == POINTER
