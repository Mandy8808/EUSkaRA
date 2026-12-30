"""A run identifies the imported EUSkaRA source, even inside another repository."""
import json
import os
import shutil
import subprocess

import pytest

import euskara
from euskara.io import provenance


def _record(path):
    path.mkdir()
    provenance.write_run_metadata(path, {}, {}, {}, {}, 1, "numpy", .1, 2)
    return json.loads((path / "run_metadata.json").read_text())


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    if not shutil.which("git"):
        pytest.skip("This test needs a local Git executable")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "source"
    module = root / "euskara/io/provenance.py"
    module.parent.mkdir(parents=True)
    module.write_text("# tracked module\n")
    (root / "pyproject.toml").write_text('[project]\nname = "EUSkaRA"\n')

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    git("init", "-q")
    git("add", "pyproject.toml", "euskara/io/provenance.py")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "-qm", "Fixture")
    return root, git


def test_installed_package_ignores_enclosing_repository(checkout, monkeypatch, tmp_path):
    root, _ = checkout
    installed = root / ".venv/lib/site-packages/euskara/io/provenance.py"
    installed.parent.mkdir(parents=True)
    installed.touch()
    monkeypatch.setattr(provenance, "__file__", str(installed))
    metadata = _record(tmp_path / "run")
    assert metadata["git"] == {"revision": None, "dirty": None}
    assert metadata["versions"]["euskara"] == euskara.__version__


@pytest.mark.parametrize("linked", [False, True])
def test_checkout_tracks_clean_and_modified_source(checkout, monkeypatch, tmp_path, linked):
    root, git = checkout
    if linked:
        root = tmp_path / "linked"
        git("worktree", "add", "--detach", "-q", str(root), "HEAD")
    module = root / "euskara/io/provenance.py"
    monkeypatch.setattr(provenance, "__file__", str(module))
    revision = git("rev-parse", "HEAD")
    # Repository overrides from a caller (e.g. a Git hook) belong to that caller.
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "other.git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "other.index"))
    assert _record(tmp_path / "clean")["git"] == {"revision": revision, "dirty": False}
    module.write_text("# local edit\n")
    assert _record(tmp_path / "edited")["git"] == {"revision": revision, "dirty": True}


def test_untracked_package_in_project_root_is_not_its_source(checkout, monkeypatch, tmp_path):
    root, git = checkout
    git("rm", "--cached", "-q", "euskara/io/provenance.py")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "-qm", "Only the host project is tracked")
    monkeypatch.setattr(provenance, "__file__", str(root / "euskara/io/provenance.py"))
    assert _record(tmp_path / "run")["git"] == {"revision": None, "dirty": None}


def test_missing_git_preserves_runtime_version(checkout, monkeypatch, tmp_path):
    root, _ = checkout
    monkeypatch.setattr(provenance, "__file__", str(root / "euskara/io/provenance.py"))
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(euskara, "__version__", "2.0.0+local")
    metadata = _record(tmp_path / "run")
    assert metadata["git"] == {"revision": None, "dirty": None}
    assert metadata["versions"]["euskara"] == "2.0.0+local"


def test_status_timeout_keeps_verified_revision(checkout, monkeypatch, tmp_path):
    root, git = checkout
    revision = git("rev-parse", "HEAD")
    monkeypatch.setattr(provenance, "__file__", str(root / "euskara/io/provenance.py"))
    check_output = subprocess.check_output

    def timeout_on_status(command, **kwargs):
        if "status" in command:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return check_output(command, **kwargs)

    monkeypatch.setattr(subprocess, "check_output", timeout_on_status)
    assert _record(tmp_path / "run")["git"] == {"revision": revision, "dirty": None}
