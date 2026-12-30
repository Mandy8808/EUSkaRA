"""Portable run metadata and optional copies of input radial profiles."""
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import platform
import subprocess
from uuid import uuid4
import numpy as np


def _source_git_state():
    """Identify the checkout containing the imported source, if verifiable."""
    state = {'revision': None, 'dirty': None}
    module = Path(__file__).resolve()
    root = module.parents[2]
    # A linked worktree has a .git file. Installed packages usually live in
    # site-packages, where walking up to a parent repository would be wrong.
    if not (root / '.git').exists() or not (root / 'pyproject.toml').is_file():
        return state

    env = os.environ.copy()
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE'):
        env.pop(key, None)

    def git(*args):
        return subprocess.check_output(
            ['git', '--no-optional-locks', '--git-dir=.git', '--work-tree=.', *args],
            cwd=root, env=env, stderr=subprocess.DEVNULL, timeout=5, text=True,
        ).strip()

    try:
        revision = git('rev-parse', '--verify', 'HEAD')
        paths = ('pyproject.toml', module.relative_to(root).as_posix())
        tracked = git('ls-tree', '--name-only', revision, '--', *paths)
        if set(tracked.splitlines()) == set(paths):
            state['revision'] = revision
            state['dirty'] = bool(git('status', '--porcelain'))
    except (OSError, subprocess.SubprocessError):
        # A failed status check leaves dirty unknown even with a verified HEAD.
        pass
    return state


def write_run_metadata(address, models, evolution, output, diagnostics, components,
                       backend, timestep, steps, *, absorption_metadata=None):
    """Record effective settings; replace profile arrays by content descriptors."""
    from euskara import __version__

    versions = {'euskara': __version__}
    for package in ('numpy', 'scipy', 'numba', 'numexpr', 'h5py', 'pyfftw'):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None

    copies, descriptions = {}, {}
    for name, configs in models.items():
        descriptions[name] = []
        for i, config in enumerate(configs):
            item = dict(config)
            if 'profiles' in item:
                profiles = []
                for j, values in enumerate(item['profiles']):
                    array = np.ascontiguousarray(values)
                    digest = sha256(array.dtype.str.encode() + str(array.shape).encode() + array.tobytes()).hexdigest()
                    key = f'{name}_{i}_{j}'
                    profiles.append({'sha256': digest, 'dtype': array.dtype.str,
                                     'shape': list(array.shape),
                                     'copy_key': key if output['copy_profiles'] else None})
                    if output['copy_profiles']:
                        copies[key] = array
                item['profiles'] = profiles
            # Model builders enforce alpha=1 when self-interaction is enabled.
            if evolution['lambda_value'] != 0 and 'alphas' in item:
                item['alphas'] = [1.0]
            descriptions[name].append(item)
    path = Path(address)
    if copies:
        np.savez(path / 'input_profiles.npz', **copies)

    metadata = {
        'schema_version': 1, 'run_id': str(uuid4()),
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'python': platform.python_version(), 'versions': versions, 'git': _source_git_state(),
        'fft_backend': backend, 'field_components': components,
        'evolution': evolution, 'output': output, 'diagnostics': diagnostics,
        'models': descriptions, 'timestep': timestep, 'steps': steps,
        'time_convention': 't0=0; tmax is duration; time is measured in simulation code units',
    }
    if absorption_metadata is not None:
        metadata["absorption"] = absorption_metadata
    
    def convert(value):
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, np.ndarray):
            return value.tolist()
        raise TypeError(f'Cannot serialize {type(value)}')
    
    # Serialize the metadata to JSON and write it to a file.
    (path / 'run_metadata.json').write_text(json.dumps(metadata, indent=2, default=convert, allow_nan=False)+'\n')
