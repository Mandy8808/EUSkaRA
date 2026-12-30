"""Small offline records cover the same digest and extraction checks as the real campaigns."""
from hashlib import sha256
import io
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts import campaign_archive as archive, fetch_data


@pytest.fixture
def record(tmp_path, monkeypatch):
    root = tmp_path / "source"
    runs = root / "runs"
    runs.mkdir(parents=True)
    data = {"runs/one/parameters.txt": b"tmax >>> 5", "runs/one/end_grid.npz": b"grid"}
    (runs / "SHA256SUMS").write_text("".join(
        f"{sha256(b).hexdigest()}  {p}\n" for p, b in data.items()))
    desc = {"record": "1234", "campaigns": {"one": {}}}
    zip_path = tmp_path / "one.zip"

    def create(files):
        with ZipFile(zip_path, "w") as out:
            for path, content in files.items():
                out.writestr(path, content)
        desc["campaigns"]["one"] = {"bytes": zip_path.stat().st_size, "sha256": archive.digest(zip_path)}
        (runs / "archives.json").write_text(json.dumps(desc))

    create(data)
    monkeypatch.setattr(fetch_data, "ROOT", root)
    return root, zip_path, data, create


def test_restore_one_without_git_or_network(record, monkeypatch):
    root, zip_path, data, _ = record
    monkeypatch.setattr(archive, "urlopen", lambda *a, **k: pytest.fail("unexpected request"))
    args = ["--campaign", "one"]
    assert fetch_data.main(args + ["--check"]) == 1
    assert not (root / "runs/one").exists()
    grid = root / "runs/one/end_grid.npz"
    grid.parent.mkdir()
    grid.write_bytes(b"version https://git-lfs.github.com/spec/v1\noid sha256:"
                     + sha256(b"grid").hexdigest().encode() + b"\nsize 4\n")
    assert fetch_data.main(args + ["--from-dir", str(zip_path.parent)]) == 0
    assert all((root / p).read_bytes() == b for p, b in data.items())
    assert fetch_data.main(args + ["--check"]) == fetch_data.main(args) == 0


def test_zenodo_pinned_url_and_recovery(record, monkeypatch):
    root, zip_path, data, _ = record
    urls = []

    def request(url, timeout):
        urls.append(url)
        return io.BytesIO(zip_path.read_bytes())

    monkeypatch.setattr(archive, "urlopen", request)
    assert fetch_data.main(["--campaign", "one", "--zenodo"]) == 0
    assert urls == ["https://zenodo.org/records/1234/files/one.zip?download=1"]
    assert (root / "runs/one/end_grid.npz").read_bytes() == b"grid"


@pytest.mark.parametrize("kind", ["changed", "truncated", "traversal", "wrong_hash", "symlink"])
def test_failed_restore_cannot_replace_user_data(record, tmp_path, kind):
    root, zip_path, data, create = record
    dest = root / "runs/one"
    dest.mkdir()
    if kind == "changed":
        (dest / "end_grid.npz").write_bytes(b"research")
    elif kind == "truncated":
        zip_path.write_bytes(b"cut")
    elif kind == "traversal":
        create({**data, "../escaped": b"no"})
    elif kind == "wrong_hash":
        create({**data, "runs/one/end_grid.npz": b"wrong"})
    else:
        (dest / "end_grid.npz").symlink_to(tmp_path / "escaped")
    assert fetch_data.main(["--campaign", "one", "--from-dir", str(zip_path.parent)]) == 2
    assert not (dest / "parameters.txt").exists()
    assert not (tmp_path / "escaped").exists()
    assert not list((root / "runs").glob(".restore-*"))
    if kind == "changed":
        assert (dest / "end_grid.npz").read_bytes() == b"research"


def test_invalid_campaign_or_untrusted_record(record):
    assert fetch_data.main(["--campaign", "../one", "--check"]) == 2
    assert fetch_data.main(["--campaign", "one", "--record", "not-a-number"]) == 2


def test_manifest_covers_all_historical_runs():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "runs/archives.json").read_text())
    assert len(manifest["campaigns"]) == 10
    files = set()
    for name in manifest["campaigns"]:
        item, expected, _ = archive.inventory(root, name)
        assert item["bytes"] > 0 and len(item["sha256"]) == 64
        files.update(expected)
    assert files == {line.split("  ")[1] for line in (root / "runs/SHA256SUMS").read_text().splitlines()
                     if "  runs/" in line}
