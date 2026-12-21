"""Execute each selected notebook collection in a fresh kernel and temporary workspace."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile


def main():
    from nbclient import NotebookClient
    import nbformat
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, help='Retain executed notebooks and generated data here')
    parser.add_argument('--collection', choices=['workflows', 'didactics', 'backgrounds', 'all'],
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
        collections = ['workflows', 'didactics', 'backgrounds'] if args.collection == 'all' else [args.collection]
        paths = [path for collection in collections
                 for path in sorted((root/'notebooks'/collection).glob('*.ipynb'))
                 if collection != 'backgrounds' or path.name != 'profile.ipynb']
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
            manager = KernelManager(kernel_name='euskara',
                kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels)]),
                connection_file=str(Path(temporary)/(path.stem+'.json')))
            client = NotebookClient(notebook, km=manager, timeout=120, allow_errors=False,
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
