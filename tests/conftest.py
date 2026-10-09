"""Shared expectations for warnings from intentional storage-policy exercises."""

from contextlib import contextmanager
import warnings

import pytest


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
