"""Reject publication metadata drift before building a candidate."""
import importlib.util
from pathlib import Path
import shutil

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release_check", ROOT / "scripts/check_release.py")
release_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_check)


@pytest.mark.parametrize("filename", ["euskara/__init__.py", "CITATION.cff", "CHANGELOG.md"])
def test_rejects_stale_release_metadata(tmp_path, filename):
    for name in ("pyproject.toml", "euskara/__init__.py", "CITATION.cff", "CHANGELOG.md"):
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    version = release_check.check_release(tmp_path)
    stale = tmp_path / filename
    stale.write_text(stale.read_text().replace(version, "0.0.0"))
    with pytest.raises(ValueError):
        release_check.check_release(tmp_path)


@pytest.mark.parametrize("old,new", [
    ("Diaz-Andrade", "_"), ("Medina-Garcia", "Medina"), ("BSD-3-Clause", "MIT"),
])
def test_citation_must_match_package(tmp_path, old, new):
    for name in ("pyproject.toml", "euskara/__init__.py", "CITATION.cff", "CHANGELOG.md"):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    citation = tmp_path / "CITATION.cff"
    citation.write_text(citation.read_text().replace(old, new))
    with pytest.raises(ValueError):
        release_check.check_release(tmp_path)
