"""Execute each selected notebook collection in a fresh kernel and temporary workspace."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

if __package__:
    from .fetch_data import pointer_size
else:
    from fetch_data import pointer_size

COLLECTIONS = ('workflows', 'didactics', 'backgrounds', 'spectral', 'angular_momentum_study')


def main():
    from nbclient import NotebookClient
    import nbformat
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, help='Retain executed notebooks and generated data here')
    parser.add_argument('--collection', choices=(*COLLECTIONS, 'all'),
                        default='workflows', help='Notebook collection to execute')
    parser.add_argument('--include-manual', action='store_true',
                        help='Explicitly include notebooks marked for manual execution')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='euskara-notebooks-') as temporary:
        work = args.output_dir.resolve() if args.output_dir else Path(temporary)/'results'
        work.mkdir(parents=True, exist_ok=True)
        kernels = Path(temporary)/'kernels'
        spec = kernels/'euskara'
        spec.mkdir(parents=True)
        (spec/'kernel.json').write_text(json.dumps({
            'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
            'display_name':'EUSkaRA smoke', 'language':'python'}))
        collections = COLLECTIONS if args.collection == 'all' else [args.collection]
        # Share the reference collision between 04 and 05 only within this run.
        if 'angular_momentum_study' in collections:
            angular_runs = tempfile.mkdtemp(prefix='angular-momentum-', dir=work)
        paths = [path for collection in collections
                 for path in sorted((root/'notebooks'/collection).glob('*.ipynb'))
                 if collection != 'spectral' or path.match('0[12]_ell_boson_*.ipynb')
                 or path.match('proca*.ipynb')
                 if collection != 'backgrounds' or path.name != 'profile.ipynb']
        for path in paths:
            if pointer_size(path) is not None:
                parser.error(f"{path.relative_to(root)} is a Git LFS pointer. "
                             "Run python scripts/fetch_data.py notebooks first.")
        for path in paths:
            notebook = nbformat.read(path, as_version=4)
            if notebook.metadata.get('euskara', {}).get('execution') == 'manual' and not args.include_manual:
                print(f'SKIP manual notebook {path.name}', flush=True)
                continue
            destination = work/path.stem
            destination.mkdir(exist_ok=True)
            environment = dict(os.environ, EUSKARA_SMOKE_TEST='1', EUSKARA_PROJECT_ROOT=str(root),
                EUSKARA_EXAMPLE_OUTPUT=str(destination), MPLBACKEND='Agg',
                MPLCONFIGDIR=str(Path(temporary)/'matplotlib'),
                IPYTHONDIR=str(Path(temporary)/'ipython'),
                PYTHONPATH=str(root)+os.pathsep+os.environ.get('PYTHONPATH',''))
            timeout = 120
            if path.parent.name == 'spectral':
                timeout = 300
                environment.update(OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1',
                                   OMP_NUM_THREADS='1')
            if path.parent.name == 'angular_momentum_study':
                environment['EUSKARA_ANGULAR_STUDY'] = angular_runs
                if path.name.startswith(('04_', '05_')):
                    timeout = 900  # Full 3D evolutions, up to 96³, on shared CI runners.
            manager = KernelManager(kernel_name='euskara',
                kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels)]),
                connection_file=str(Path(temporary)/(path.stem+'.json')))
            client = NotebookClient(notebook, km=manager, timeout=timeout, allow_errors=False,
                                    resources={'metadata':{'path':str(destination)}})
            try:
                client.execute(env=environment)
            finally:
                if manager.has_kernel:
                    manager.shutdown_kernel(now=True)
            nbformat.write(notebook, destination/path.name)
            print(f'PASS {path.name}', flush=True)


if __name__ == '__main__':
    main()
