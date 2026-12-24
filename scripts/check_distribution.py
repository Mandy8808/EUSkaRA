"""Check release archive contents without importing the source checkout."""
from pathlib import Path
import ast
from email.parser import Parser
import re
import sys
import tarfile
import zipfile


def main():
    directory = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    wheels = list(directory.glob("*.whl"))
    sources = list(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError("Expected exactly one wheel and one source distribution")
    with zipfile.ZipFile(wheels[0]) as archive:
        wheel_names = archive.namelist()
        wheel_metadata = Parser().parsestr(archive.read(next(
            name for name in wheel_names if name.endswith('.dist-info/METADATA'))).decode())
        wheel_init = archive.read('euskara/__init__.py').decode()
    with tarfile.open(sources[0]) as archive:
        source_names = archive.getnames()
        source_metadata = Parser().parsestr(archive.extractfile(next(
            name for name in source_names if name.count('/') == 1
            and name.endswith('/PKG-INFO'))).read().decode())
        source_citation = archive.extractfile(next(
            name for name in source_names if name.endswith('/CITATION.cff'))).read().decode()
    runtime_version = next(ast.literal_eval(node.value)
                           for node in ast.parse(wheel_init).body
                           if isinstance(node, ast.Assign)
                           and any(isinstance(target, ast.Name) and target.id == '__version__'
                                   for target in node.targets))
    citation_version = re.search(r'^version: "([^"]+)"$', source_citation, re.MULTILINE).group(1)
    if len({wheel_metadata['Version'], source_metadata['Version'], runtime_version,
            citation_version}) != 1:
        raise ValueError('Archive, runtime and citation versions disagree')
    for metadata in (wheel_metadata, source_metadata):
        if metadata["License-Expression"] != "MIT AND BSD-3-Clause":
            raise ValueError("Unexpected distribution license expression")
    for key in ('Requires-Python', 'Requires-Dist'):
        if sorted(wheel_metadata.get_all(key, [])) != sorted(source_metadata.get_all(key, [])):
            raise ValueError(f'Wheel and source metadata disagree: {key}')
    for names in (wheel_names, source_names):
        for required in ("LICENSE.txt", "THIRD_PARTY_NOTICES.md", "euskara/__init__.py",
                         "euskara/quickstart.py", "euskara/observables/radial.py",
                         "euskara/postprocessing/_windows.py", "euskara/postprocessing/stability.py",
                         "euskara/postprocessing/remnants.py", "euskara/postprocessing/potential.py",
                         "euskara/postprocessing/workflow.py", "euskara/visualization/postprocessing.py",
                         "euskara/postprocessing/__init__.py", "euskara/postprocessing/profiles.py",
                         "euskara/postprocessing/core.py", "euskara/postprocessing/frequencies.py",
                         "euskara/postprocessing/modes.py", "euskara/postprocessing/matching.py",
                         "euskara/spectral/ell_boson.py", "euskara/spectral/modes.py",
                         "euskara/evolution/gravity/vgf.py"):
            if not any(name.endswith("/" + required) or name == required for name in names):
                raise ValueError(f"Missing archive member: {required}")
        for removed in ("euskara/observables/analysis.py", "euskara/observables/postprocessing.py"):
            if any(name.endswith("/" + removed) or name == removed for name in names):
                raise ValueError(f"Obsolete archive member: {removed}")
        if any(name.endswith((".ipynb", ".npz", ".hdf5", ".mp4")) for name in names):
            raise ValueError("Research outputs must not be included in distributions")
    print("Distribution contents and bundled license notices: OK")


if __name__ == "__main__":
    main()
