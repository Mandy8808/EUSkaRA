"""Restore a single versioned campaign from a verified ZIP without extracting arbitrary paths."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def inventory(root, name):
    """Use the release manifest as the trust anchor, never the downloaded archive."""
    runs = root / "runs"
    table = json.loads((runs / "archives.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name) or name not in table["campaigns"]:
        raise ValueError(f"Unknown campaign {name!r}. Choose a directory from runs/catalog.csv")
    if runs.is_symlink() or (runs / name).is_symlink():
        raise ValueError("Refusing to restore through a symbolic link")
    expected = {}
    prefix = f"runs/{name}/"
    for line in (runs / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        sha, path = line.split("  ", 1)
        if path.startswith(prefix):
            if (not re.fullmatch(r"(?:end_[a-zA-Z0-9_]+\.npz|parameters\.txt)", path[len(prefix):])
                    or not re.fullmatch("[0-9a-f]{64}", sha) or path in expected):
                raise ValueError(f"Invalid campaign manifest entry {path}")
            expected[path] = sha
    if prefix + "parameters.txt" not in expected or len(expected) < 2:
        raise ValueError("Missing campaign checksums")
    return table["campaigns"][name], expected, table.get("record")


def pending_files(root, expected):
    missing = []
    for path, sha in expected.items():
        dest = root / path
        if dest.is_symlink():
            raise ValueError(f"Refusing a symbolic link at {path}")
        if not dest.exists():
            missing.append(path)
        elif dest.stat().st_size < 1024 and re.fullmatch(
                rb"version https://git-lfs\.github\.com/spec/v1\r?\noid sha256:" + sha.encode()
                + rb"\r?\nsize [0-9]+\s*", dest.read_bytes()):
            missing.append(path)
        elif digest(dest) != sha:
            raise ValueError(f"Local file differs from the archive. Keep your copy safe: {path}")
    return missing


def _download(record, name, size, archive):
    if not re.fullmatch(r"[1-9][0-9]*", str(record)):
        raise ValueError("No published Zenodo version configured. Use --from-dir or Git LFS.")
    url = f"https://zenodo.org/records/{record}/files/{name}.zip?download=1"
    with urlopen(url, timeout=90) as response, archive.open("xb") as dest:
        total = 0
        for block in iter(lambda: response.read(1024 * 1024), b""):
            total += len(block)
            if total > size:
                raise ValueError("Download exceeds the pinned ZIP size")
            dest.write(block)


def restore(root, name, *, directory=None, check=False, record=None):
    """Stage verified files in runs/ and only install missing files or exact LFS pointers."""
    entry, expected, version = inventory(root, name)
    missing = pending_files(root, expected)
    print(f"{name}: {len(expected)-len(missing)}/{len(expected)} verified files")
    if not missing:
        return 0
    if check:
        return 1
    with tempfile.TemporaryDirectory(prefix=".restore-", dir=root / "runs") as temp:
        staging = Path(temp)
        archive = staging / f"{name}.zip"
        if directory is None:
            _download(record or version, name, entry["bytes"], archive)
        else:
            archive = Path(directory) / archive.name
        if archive.stat().st_size != entry["bytes"] or digest(archive) != entry["sha256"]:
            raise ValueError("ZIP size or SHA-256 mismatch")
        with ZipFile(archive) as source:
            names = source.namelist()
            if len(names) != len(expected) or set(names) != set(expected):
                raise ValueError("Unexpected ZIP contents")
            for path in missing:
                target = staging / Path(path).name
                with source.open(path) as src, target.open("xb") as dest:
                    shutil.copyfileobj(src, dest, length=1024 * 1024)
                if digest(target) != expected[path]:
                    raise ValueError(f"SHA-256 mismatch for {path}")
        if pending_files(root, expected) != missing:
            raise ValueError("Local files changed during restoration")
        (root / "runs" / name).mkdir(exist_ok=True)
        for path in missing:
            os.replace(staging / Path(path).name, root / path)
    print(f"Restored {len(missing)} verified files to runs/{name}")
    return 0
