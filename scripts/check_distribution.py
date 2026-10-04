"""Check release archive contents without importing the source checkout."""
from pathlib import Path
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
    with tarfile.open(sources[0]) as archive:
        source_names = archive.getnames()
    for names in (wheel_names, source_names):
        for required in ("LICENSE.txt", "THIRD_PARTY_NOTICES.md", "euskera/__init__.py",
                         "euskera/evolution/gravity/vgf.py"):
            if not any(name.endswith("/" + required) or name == required for name in names):
                raise ValueError(f"Missing archive member: {required}")
        if any(name.endswith((".ipynb", ".npz", ".hdf5", ".mp4")) for name in names):
            raise ValueError("Research outputs must not be included in distributions")
    print("Distribution contents and bundled license notices: OK")


if __name__ == "__main__":
    main()
