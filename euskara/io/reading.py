"""Discover and read classic and selective simulation output without guessing runs."""

import ast
from contextlib import contextmanager
import json
from pathlib import Path
import re

import h5py
import numpy as np

from euskara._lfs import _is_pointer, _require_content
from .save_data import _diagnostic_datasets

__all__ = ["available_outputs", "read_run_parameters", "read_grid"]

_DIAGNOSTICS = {"Numb_Part": ("mass_total", "mass_components"), "Energ": ("energy",),
                "Pi": ("momentum",), "Ji": ("orbital_momentum", "spin", "angular_momentum"),
                "Frequency": ("frequency_samples",)}
_LEGACY = {}
for variable in ("rho", "psi", "phi"):
    for geometry, orientation, prefix in (("volume", None, "save"), ("plane", "xy", "save_plane"),
                                          ("line", "x", "save_line")):
        name = "_".join(s for s in (geometry, orientation, variable) if s)
        _LEGACY[name] = (f"{prefix}_{variable}", geometry, orientation, variable)


def canonical_name(name):
    """Accept old stream names as aliases for x lines and xy planes."""
    aliases = {v[0]: k for k, v in _LEGACY.items()}
    return aliases.get(name, name)


def read_run_parameters(address):
    """Return flat effective settings from provenance JSON or legacy text.

    Text values are parsed as literals, never executed. An absent metadata file
    returns an empty mapping; file names, not saving flags, determine availability.
    """
    return _run_settings(address)[0]


def _run_settings(address):
    """Read settings and model names together without exposing model payloads."""
    settings, metadata = _run_metadata(address)
    return settings, tuple(metadata.get("models", {}))


def _run_metadata(address):
    """Read settings and provenance together, preserving the legacy text fallback."""
    path = Path(address)
    provenance = path / "run_metadata.json"
    if provenance.is_file():
        data = json.loads(provenance.read_text())
        if not isinstance(data, dict):
            raise ValueError("Expected an object in run_metadata.json")
        result = {**data.get("evolution", {}), **data.get("output", {}), **data.get("diagnostics", {})}
        result.update(result.pop("data_save", {}))
        if "field_components" in data:
            result["field_components"] = data["field_components"]
        # Campaign labels belong to the inventory. Keep the physics settings flat.
        campaign = result.pop("campaign", None)
        return result, dict(models=data.get("models", {}), campaign=campaign,
                            run_id=data.get("run_id"))
    result = {}
    parameters = path / "parameters.txt"
    if parameters.is_file():
        for line in parameters.read_text().splitlines():
            if ">>>" not in line:
                continue
            key, value = (part.strip() for part in line.split(">>>", 1))
            try:
                result[key] = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                result[key] = value
    campaign = result.pop("campaign", None)
    return result, {"campaign": campaign} if isinstance(campaign, dict) else {}


def _format(path, stem):
    formats = [fmt for fmt in ("npz", "hdf5") if (path / f"{stem}.{fmt}").is_file()]
    if len(formats) > 1:
        raise ValueError(f"Ambiguous output: both NPZ and HDF5 exist for {stem} in {path}")
    return formats[0] if formats else None


def available_outputs(address):
    """Return canonical stream metadata without loading field payloads.

    A selective manifest is authoritative: stale classic files are never used as
    a fallback for a missing selective stream. Diagnostics use save_energies_NAME.
    Streams needing an unfetched Git LFS file or grid are excluded.
    """
    return _output_inventory(address)[0]


def _stream_stem(name, metadata, classic):
    if not classic:
        return name
    return "save_energies" if metadata["geometry"] == "diagnostics" else _LEGACY[name][0]


def _output_inventory(address):
    """Keep independently readable streams when a run is only partly fetched."""
    path = Path(address)
    classic = not (path / "output_manifest.json").is_file()
    available, pending = {}, {}
    checked = {}
    for name, metadata in _declared_outputs(path).items():
        fmt = metadata["format"]
        stems = [_stream_stem(name, metadata, classic)]
        if metadata["geometry"] != "diagnostics":
            stems.append("grid")
        for stem in stems:
            file = path / f"end_{stem}.{fmt}"
            if file not in checked:
                checked[file] = _is_pointer(file)
            if checked[file]:
                pending[name] = file
                break
        else:
            available[name] = metadata
    return available, pending


def _declared_outputs(address):
    path = Path(address)
    if not path.is_dir():
        raise FileNotFoundError(f"Simulation directory does not exist: {path}")
    manifest = path / "output_manifest.json"
    if manifest.exists():
        return json.loads(manifest.read_text())["streams"]
    streams = {}
    for name, (stem, geometry, orientation, variable) in _LEGACY.items():
        fmt = _format(path, "end_" + stem)
        if fmt:
            streams[name] = dict(geometry=geometry, variable=variable, orientation=orientation,
                                 axes=list(orientation or "xyz"), format=fmt)
    fmt = _format(path, "end_save_energies")
    if fmt:
        parameters = read_run_parameters(path)
        for name in _DIAGNOSTICS:
            if parameters.get(name) is True:
                streams["save_energies_" + name] = dict(geometry="diagnostics", variable=name,
                                                       axes=[], orientation=None, format=fmt)
        # Named HDF5 diagnostics can be discovered even without parameters.txt.
        if fmt == "hdf5" and not _is_pointer(path / "end_save_energies.hdf5"):
            with h5py.File(path / "end_save_energies.hdf5") as f:
                group = next((v for k, v in f.items() if k.startswith("save_energies_")
                              and isinstance(v, h5py.Group)), None)
                if group is not None:
                    for name, keys in _DIAGNOSTICS.items():
                        if all(k in group for k in keys):
                            streams["save_energies_" + name] = dict(geometry="diagnostics", variable=name,
                                                                   axes=[], orientation=None, format=fmt)
    return streams


def read_grid(address, *, format=None):
    """Read only the three coordinate vectors, from NPZ or HDF5."""
    path = Path(address)
    fmt = format or _format(path, "end_grid")
    if fmt not in ("npz", "hdf5"):
        raise FileNotFoundError(f"No saved grid in {path}; enable grid output for spatial analysis")
    filename = path / f"end_grid.{fmt}"
    _require_content(filename)
    with (np.load(filename) if fmt == "npz" else h5py.File(filename, "r")) as grid:
        return {axis: np.asarray(grid[axis][()]).reshape(-1) for axis in "xyz"}


def _npz_diagnostics(archive, key, names):
    """Unpack named numeric records or historical positional diagnostics."""
    try:
        item = archive[key]
    except ValueError as exc:
        if "Object arrays cannot be loaded" in str(exc):
            raise ValueError(
                "Legacy NPZ diagnostics require trusted=True. Pickle can execute "
                "code. Only opt in after verifying the file's origin."
            ) from exc
        raise
    if item.dtype.names is not None:
        return {field: item[field] for field in item.dtype.names}
    if not names:
        raise ValueError("Legacy NPZ diagnostics require enabled diagnostic names in parameters.txt")
    return _diagnostic_datasets(item, names)


@contextmanager
def _open_stream(path, name, metadata, *, trusted=False):
    """Share one archive and its calendar across reads. The callback takes an original ID."""
    classic = not (path / "output_manifest.json").is_file()
    diag = metadata["geometry"] == "diagnostics"
    fmt = metadata["format"]
    if fmt not in ("hdf5", "npz"):
        raise ValueError(f"Unknown format for {name}")
    stem = _stream_stem(name, metadata, classic)
    filename = path / f"end_{stem}.{fmt}"
    _require_content(filename)
    if not diag:
        _require_content(path / f"end_grid.{fmt}")
    parameters = read_run_parameters(path) if classic else {}
    names = ([k for k, v in parameters.items() if k in _DIAGNOSTICS and v is True]
             if classic else [metadata["variable"]])
    with (np.load(filename, allow_pickle=diag and trusted is True) if fmt == "npz"
          else h5py.File(filename, "r")) as archive:
        sep = "" if fmt == "npz" else "_"
        if classic:
            pattern = re.compile(re.escape(stem + sep) + r"(\d+)$")
            keys = {int(m[1]): key for key in archive.keys() if (m := pattern.fullmatch(key))}
        indices = (np.array(sorted(keys), dtype=int) if classic and "snapshot_index" not in archive
                   else np.asarray(archive["snapshot_index"][()], dtype=int))
        times, source = np.empty(0), "unavailable"
        if "time" in archive:
            times = np.asarray(archive["time"][()], dtype=float)
            source = "stored"
        elif classic and "tmax" in parameters and parameters.get("save_number", 0) > 0:
            # Only the classic calendar is uniform. Never infer selective times.
            times = indices * float(parameters["tmax"]) / int(parameters["save_number"])
            source = "reconstructed_legacy"
        if times.size and times.shape != indices.shape:
            raise ValueError(f"Time/index metadata length mismatch in {filename}")

        def read(index):
            key = keys[int(index)] if classic else f"{stem}{sep}{index}"
            if not diag:
                return np.asarray(archive[key][()])
            if fmt == "npz":
                row = _npz_diagnostics(archive, key, names)
            else:
                item = archive[key]
                if classic and (not isinstance(item, h5py.Group) or item.attrs.get("schema_version") != 1):
                    raise ValueError("Unsupported legacy HDF5 diagnostic schema")
                row = {k: v[()] for k, v in item.items()}
            return {k: row[k] for k in _DIAGNOSTICS[metadata["variable"]]} if classic else row

        yield indices, times, source, read


def align_outputs(*outputs):
    """Align already-read streams by snapshot ID; never interpolate or invent time.

    Returns copies of the result mappings with only common samples. At least one
    common sample and consistent known physical times are required. Empty inputs
    return an empty list. Source mappings and arrays are not modified.
    """
    if not outputs:
        return []
    common = np.asarray(outputs[0]["snapshot_index"], dtype=int)
    for stream in outputs[1:]:
        common = np.intersect1d(common, stream["snapshot_index"])
    if not len(common):
        raise ValueError("Requested outputs have no common saved snapshots; choose compatible sampling rules")
    aligned = []
    reference = None
    for stream in outputs:
        positions = {int(index): pos for pos, index in enumerate(stream["snapshot_index"])}
        selected = np.array([positions[int(index)] for index in common])
        times = stream["time"][selected] if len(stream["time"]) else np.empty(0)
        if len(times):
            if reference is not None and not np.allclose(times, reference, rtol=1e-12, atol=1e-12):
                raise ValueError("Outputs have inconsistent physical times for the same snapshots")
            reference = times
        if np.array_equal(selected, np.arange(len(stream["snapshot_index"]))):
            selected = slice(None)  # Keep views when no sample reduction is needed.
        data = stream["data"]
        data = ({k: v[selected] for k, v in data.items()} if isinstance(data, dict) else data[selected])
        aligned.append({**stream, "snapshot_index": common.copy(), "time": times, "data": data})
    return aligned


__all__ += ["align_outputs"]
