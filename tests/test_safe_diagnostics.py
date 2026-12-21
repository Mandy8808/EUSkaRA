"""Only an explicit trust decision can deserialize historical NumPy objects."""
import json

import numpy as np
import pytest

from euskara.io import read_output
from euskara.io.analysis import iter_output, mass_history
from euskara.visualization.video_make import Visualization


@pytest.mark.parametrize("selective", [False, True])
def test_legacy_diagnostic_requires_explicit_trust(tmp_path, selective):
    name = "save_energies_Numb_Part"
    stem = name if selective else "save_energies"
    if selective:
        meta = dict(geometry="diagnostics", variable="Numb_Part", axes=[], format="npz")
        (tmp_path / "output_manifest.json").write_text(json.dumps({"streams": {name: meta}}))
    else:
        (tmp_path / "parameters.txt").write_text("Numb_Part >>> True\n")
    item = np.empty(1, dtype=object)
    item[0] = [3., [1., 2.]]
    np.savez(tmp_path / f"end_{stem}.npz", snapshot_index=[0], time=[0.], **{stem + "0": item})
    for flag in (False, 1, "true"):
        with pytest.raises(ValueError, match="trusted=True"):
            read_output(tmp_path, name, trusted=flag)
    with pytest.raises(ValueError, match="trusted=True"):
        mass_history(tmp_path)
    assert mass_history(tmp_path, trusted=True)["mass"].tolist() == [3.]
    row, = iter_output(tmp_path, name, trusted=True)
    np.testing.assert_array_equal(row["data"]["mass_components"], [[1., 2.]])


@pytest.mark.parametrize("trusted", [True, False])
def test_spatial_data_never_unpickled(tmp_path, trusted):
    np.savez(tmp_path / "end_save_line_rho.npz", save_line_rho0=np.array([1.], dtype=object))
    with pytest.raises(ValueError, match="Object arrays"):
        read_output(tmp_path, "line_x_rho", trusted=trusted)


def test_visualization_explicit_trust_only(tmp_path):
    np.save(tmp_path / "objects.npy", np.array(["old"], dtype=object))
    view = Visualization(tmp_path / "objects.npy", (None, None))
    for options in ({}, {"trusted": "false"}, {"trusted": 1}):
        with pytest.raises(ValueError, match="Object arrays"):
            view.loadData(**options)
    assert view.loadData(trusted=True).tolist() == ["old"]
    np.savez(tmp_path / "mixed.npz", numeric=[2], objects=np.array([3], dtype=object))
    with view.loadData(tmp_path / "mixed.npz") as archive:
        assert archive["numeric"].tolist() == [2]
        with pytest.raises(ValueError, match="Object arrays"):
            archive["objects"]
