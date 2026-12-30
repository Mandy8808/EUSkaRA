"""Read-only discovery and bounded-memory input for analysis notebooks."""
import csv
from hashlib import sha256
import os
from pathlib import Path
import numpy as np
from euskara._lfs import _pointer_message
from .reading import _run_metadata, _output_inventory, read_run_parameters
from .selected_output import read_output


def _catalog_entry(path):
    """Match only a named legacy entry whose parameter file has the archived digest."""
    catalog = path.parent / "catalog.csv"
    manifest = path.parent / "SHA256SUMS"
    params = path / "parameters.txt"
    if not (catalog.is_file() and manifest.is_file() and params.is_file()):
        return {}
    with catalog.open(encoding="utf-8", newline="") as stream:
        row = next((r for r in csv.DictReader(stream) if r.get("directory") == path.name), None)
    if row is None:
        return {}
    digest = sha256(params.read_bytes()).hexdigest()
    if f"{digest}  runs/{path.name}/parameters.txt" not in manifest.read_text().splitlines():
        return {}
    row["nodes"] = [int(n) for n in row["nodes"].split()] or None
    row["ell"] = int(row["ell"]) if row["ell"] else None
    return row


def _model_values(models, key):
    """Unwrap single-element constructor arguments in contribution order."""
    values = []
    for configs in models.values():
        if not isinstance(configs, list) or not all(isinstance(item, dict) for item in configs):
            raise ValueError("Invalid model configuration in run metadata")
        for config in configs:
            if key in config:
                value = config[key]
                values.extend(value if isinstance(value, (tuple, list)) else [value])
    return list(dict.fromkeys(values))


def _identity(path, settings, metadata):
    catalog = {}
    if "models" in metadata:
        models = metadata["models"]
        campaign = metadata["campaign"] if metadata["campaign"] is not None else {}
    else:
        from euskara.models import MODEL_DEFINITIONS

        models = {k: v for k, v in settings.items() if k in MODEL_DEFINITIONS}
        if "campaign" not in metadata:
            catalog = _catalog_entry(path)
        campaign = metadata.get("campaign", catalog)
    if not isinstance(models, dict) or not isinstance(campaign, dict):
        raise ValueError("Invalid models or campaign metadata")
    polarizations = _model_values(models, "polarization")
    ell = _model_values(models, "ell")
    return dict(
        experiment=campaign.get("experiment"), case=campaign.get("case"),
        variant=campaign.get("variant"), nodes=campaign.get("nodes"),
        model=" + ".join(models) or catalog.get("model"),
        polarization=" + ".join(polarizations) or catalog.get("polarization") or None,
        ell=(ell[0] if len(ell) == 1 else ell or catalog.get("ell")),
        field_components=settings.get("field_components"),
        field_representation=settings.get("field_representation"),
        run_id=metadata.get("run_id"), historical=bool(catalog),
    )


def _archive_hint(path):
    return f"Historical data missing. Run python scripts/fetch_data.py --campaign {path.name}"


def discover_runs(root):
    """Find saved runs without loading field arrays or unpickling diagnostics.

    Each row retains the absolute path and selection order. Experiment, case,
    variant and ordered node counts come from explicit campaign labels or a
    matched historical catalogue entry. Model parameters supply polarization
    and ell. Missing physical labels remain None even for a suggestive path.
    """
    root = Path(root).resolve()
    markers = {"run_metadata.json", "parameters.txt", "output_manifest.json"}
    paths = sorted(Path(folder) for folder, _, names in os.walk(root)
                   if not markers.isdisjoint(names))
    records = []
    for path in paths:
        try:
            settings, metadata = _run_metadata(path)
            streams, pending = _output_inventory(path)
            status = "readable metadata"
            if pending:
                status = ("Partial download. " if streams else "") + _pointer_message(next(iter(pending.values())))
            identity = _identity(path, settings, metadata)
            if identity["historical"] and not streams and not pending:
                status = _archive_hint(path)
            records.append(dict(path=str(path), **identity,
                resolution=settings.get('resol'), gridlength=settings.get('gridlength'),
                duration=settings.get('tmax'), absorption=settings.get('absorber_enabled'),
                streams=', '.join(streams), status=status))
        except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
            records.append(dict(path=str(path), status=str(exc)))
    return records


def select_run(root, inventory, *, index=None, path=None):
    """Return the resolved run directory, settings and streams without loading fields.

    Pass the list from discover_runs in the displayed order. A zero-based
    index or an explicit path takes precedence over EUSKARA_ANALYSIS_OUTPUT.
    Relative paths start at the project root, even for an external kernel.
    """
    if index is not None:
        if path not in (None, ""):
            raise ValueError("Choose either RUN_INDEX or RUN_PATH, not both")
        if isinstance(index, bool) or not isinstance(index, (int, np.integer)):
            raise ValueError("RUN_INDEX must be a nonnegative integer")
        if not inventory:
            raise ValueError("Empty inventory. Set RUN_PATH or refresh the inventory")
        if not 0 <= index < len(inventory):
            raise ValueError(f"RUN_INDEX must be between 0 and {len(inventory) - 1}")
        path = inventory[index]["path"]
    elif path in (None, ""):
        path = os.environ.get("EUSKARA_ANALYSIS_OUTPUT", "")

    if not path or not str(path).strip():
        raise ValueError("Set RUN_INDEX, RUN_PATH or EUSKARA_ANALYSIS_OUTPUT to select a run")
    run = (Path(root) / Path(path).expanduser()).resolve()
    streams, pending = _output_inventory(run)
    if pending and not streams:
        raise ValueError(_pointer_message(next(iter(pending.values()))))
    if not streams:
        if _catalog_entry(run) and not (run / "run_metadata.json").exists():
            raise ValueError(_archive_hint(run))
        raise ValueError(f"No saved outputs found in {run}. Check the selected run")
    return run, read_run_parameters(run), streams


def validate_times(times, minimum=1):
    """Reject unknown, repeated or nonfinite times rather than invent a calendar."""
    t = np.asarray(times, dtype=float)
    if t.ndim != 1 or len(t) < minimum or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError('Need finite, strictly increasing physical times and enough samples')
    return t


def iter_output(run, stream, *, start=0, stop=None, stride=1, trusted=False):
    """Yield one saved field sample at a time, selecting before loading payloads."""
    if start < 0 or stride <= 0 or (stop is not None and stop < start):
        raise ValueError('Invalid saved-sample selection')

    i = start
    previous = None
    while stop is None or i < stop:
        saved = read_output(run, stream, samples=slice(i, i+1), trusted=trusted)
        if len(saved['snapshot_index']) == 0:
            break
        t = validate_times(saved['time'])[0]
        if previous is not None and t <= previous:
            raise ValueError('Nonincreasing sample times')
        previous = t
        yield saved
        i += stride


def mass_history(run, *, trusted=False):
    """Return mass and, where available, the actual absorption ledger.

    Missing absorption bookkeeping is represented by None, never by zero loss.
    """
    run = Path(run)
    saved = read_output(run, 'save_energies_Numb_Part', trusted=trusted)
    t = validate_times(saved['time'])
    mass = np.asarray(saved['data']['mass_total'])
    if len(mass) != len(t) or not np.isfinite(mass).all() or mass[0] <= 0:
        raise ValueError('Invalid mass history')
    ledger_path = run/'absorption_history.csv'
    enabled = read_run_parameters(run).get('absorber_enabled', False)
    lost = None
    if ledger_path.exists():
        ledger = np.genfromtxt(ledger_path, delimiter=',', names=True, ndmin=1)
        lt = validate_times(ledger['time'])
        if lt[0] > t[0] or lt[-1] < t[-1]-1e-10:
            raise ValueError('Absorption ledger does not cover the diagnostic interval')
        loss = ledger['mass_absorbed_total']
        if not np.isfinite(loss).all():
            raise ValueError('Nonfinite absorbed mass')
        lost = np.interp(t, lt, loss)
    elif not enabled:
        lost = np.zeros_like(mass)
    return dict(time=t, mass=mass, absorbed=lost,
                balance=None if lost is None else (mass+lost-mass[0]-lost[0])/mass[0],
                reference_time=float(t[0]))
