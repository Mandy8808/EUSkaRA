"""Recognize Git LFS placeholders without invoking Git or loading arrays."""
from pathlib import Path
import re


_LFS_HEADER = b"version https://git-lfs.github.com/spec/v1"


def _is_pointer(path):
    path = Path(path)
    try:
        if path.stat().st_size > 1024:
            return False
        with path.open("rb") as stream:
            return stream.read(len(_LFS_HEADER)) == _LFS_HEADER
    except FileNotFoundError:
        # Leave missing files to the normal reader and its format-specific errors.
        return False


def _pointer_message(path):
    path = Path(path)
    directory = path.parent
    if directory.name == "profiles":
        command = "python scripts/fetch_data.py profiles"
    elif (directory.parent.name == "runs" and (directory.parent / "catalog.csv").is_file()
          and re.fullmatch(r"[a-zA-Z0-9_-]+", directory.name)):
        command = f"python scripts/fetch_data.py --campaign {directory.name}"
    else:
        return f"Git LFS pointer: {path}. Fetch the actual file with Git LFS before reading it."
    return f"Git LFS pointer: {path.name}. From the EUSkaRA checkout run: {command}"


def _require_content(path):
    if _is_pointer(path):
        raise ValueError(_pointer_message(path))
