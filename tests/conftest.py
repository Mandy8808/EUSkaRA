"""Shared test inputs and expectations for storage-policy warnings."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import warnings

import pytest


@pytest.fixture
def lfs_input(request):
    """Only optional archive entries and exact legacy pointers may be skipped."""
    from scripts.fetch_data import pointer_size

    def require(path):
        if not path.exists() and request.node.get_closest_marker("lfs_archive"):
            root = Path(__file__).resolve().parents[1]
            known = json.loads((root / "notebooks/legacy-archive.json").read_text())["files"]
            if path.is_relative_to(root) and path.relative_to(root).as_posix() in known:
                message = f"Missing archived notebook {path.name}. Run python scripts/fetch_data.py archive"
                if os.environ.get("EUSKARA_REQUIRE_LFS") == "1":
                    pytest.fail(message)
                pytest.skip(message)
        if pointer_size(path) is not None:
            group = "archive" if request.node.get_closest_marker("lfs_archive") else "tests"
            message = f"Git LFS pointer: {path.name}. Run python scripts/fetch_data.py {group}"
            if os.environ.get("EUSKARA_REQUIRE_LFS") == "1":
                pytest.fail(message)
            pytest.skip(message)
        return path
    return require


@pytest.fixture
def read_notebook(lfs_input):
    def read(path):
        return json.loads(lfs_input(path).read_text(encoding="utf-8"))
    return read


@pytest.fixture
def ground_profile(lfs_input):
    return lfs_input(Path(__file__).resolve().parents[1] / "profiles/profiles_const_lam_0_n_0_1.npz")


@pytest.fixture
def expect_cleanup_warnings():
    """Check the exact incremental risk notice, or silence of after_success.

    Capture every warning locally so additional categories/messages fail rather
    than being hidden by a broad filter. Force repeated warnings to be visible.
    """
    @contextmanager
    def check(policy, count=1):
        expected = [(RuntimeWarning,
                     'Incremental cleanup deletes snapshots before final publication; '
                     'archive corruption can lose already deleted data.')] * (
                         count if policy == 'incremental' else 0)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            yield
        assert [(item.category, str(item.message)) for item in caught] == expected
    return check
