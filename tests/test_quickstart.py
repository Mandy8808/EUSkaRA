"""Check the documented installed example at the file and physics levels."""
import subprocess
import sys

import numpy as np
from matplotlib.image import imread

from euskara.io import read_output


def test_installed_example(tmp_path):
    run = tmp_path / "example"
    subprocess.run([sys.executable, "-m", "euskara.quickstart", str(run)], check=True)
    pixels = imread(run / "density.png")
    assert pixels.shape[:2] == (540, 900) and pixels.std() > 0.01
    line = read_output(run, "line_x_rho")
    np.testing.assert_allclose(line["time"], np.linspace(0, .5, 17))
    assert line["data"].shape == (17, 25)
    assert not np.allclose(line["data"][0], line["data"][-1])
    mass = read_output(run, "save_energies_Numb_Part")["data"]["mass_total"]
    np.testing.assert_allclose(mass, np.pi**1.5, rtol=1e-10)
    for name in ("Frequency", "Pi", "Energ"):
        data = read_output(run, "save_energies_" + name)["data"]
        assert all(len(values) == 17 and np.all(np.isfinite(values)) for values in data.values())
