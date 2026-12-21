"""Read-only discovery and bounded-memory input for analysis notebooks."""
import os
from pathlib import Path
import numpy as np
from .reading import available_outputs, read_run_parameters
from .selected_output import read_output


def discover_runs(root):
    """Find metadata-bearing runs; discovery does not load field payloads."""
    root = Path(root).resolve()
    paths = sorted({p.parent for name in ('run_metadata.json', 'parameters.txt', 'output_manifest.json')
                    for p in root.rglob(name)})
    records = []
    for path in paths:
        try:
            settings = read_run_parameters(path)
            streams = available_outputs(path)
            records.append(dict(path=str(path), resolution=settings.get('resol'),
                duration=settings.get('tmax'), absorption=settings.get('absorber_enabled', False),
                streams=', '.join(streams), status='readable metadata'))
        except (OSError, ValueError, KeyError) as exc:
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
    streams = available_outputs(run)
    if not streams:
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
