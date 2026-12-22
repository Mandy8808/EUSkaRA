"""Estimate run resources without allocating grids and reserve fresh output paths."""

from contextlib import contextmanager
from dataclasses import dataclass
import math
import os
from pathlib import Path
import shutil

from .config import OutputConfig
from .selected_output import OutputSchedule
from ..evolution.config import EvolutionConfig
from ..observables.config import DiagnosticsConfig

__all__ = ["ResourceEstimate", "estimate_resources"]


@dataclass(frozen=True)
class ResourceEstimate:
    """Approximate byte counts, not guarantees of process RSS or archive size.

    Disk estimates assume float64/complex128, uncompressed arrays, per-snapshot
    overhead, and enough room for source snapshots plus their consolidated copy.
    RAM includes a working-array allowance but excludes backend-dependent FFT
    plans, Python overhead and arbitrary user/model allocations.
    """
    output_bytes: int
    peak_disk_bytes: int
    working_memory_bytes: int
    streams: dict

    def __str__(self):
        gib = 1024**3
        return (f"Estimated output: {self.output_bytes/gib:.3f} GiB; "
                f"peak disk including consolidation: {self.peak_disk_bytes/gib:.3f} GiB; "
                f"working arrays: ~{self.working_memory_bytes/gib:.3f} GiB "
                "(FFT plans and model/Python overhead are additional).")


def estimate_resources(evolution_config=None, output_config=None,
                       diagnostics_config=None, *, field_components=1, profile_bytes=0):
    """Preview classic or selective output before creating files or field arrays.

    Overlapping rules are counted once per stream and sample, using the same
    physical calendar as evolution. `profile_bytes` is the size of optional input
    profile copies. Configuration mappings and typed objects are both accepted.
    """
    evolution = EvolutionConfig.from_legacy(
        evolution_config.to_dict() if isinstance(evolution_config, EvolutionConfig) else evolution_config)
    output = OutputConfig.from_legacy(
        output_config.to_dict() if isinstance(output_config, OutputConfig) else output_config)
    diagnostics = DiagnosticsConfig.from_legacy(
        diagnostics_config.to_dict() if isinstance(diagnostics_config, DiagnosticsConfig) else diagnostics_config)
    for name, value, minimum in (("field_components", field_components, 1), ("profile_bytes", profile_bytes, 0)):
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")
    n = evolution.resol
    total = output.save_number
    sizes = {"rho": 8, "phi": 8, "psi": 16 * field_components}
    diag_sizes = {"Numb_Part": 8 * (1 + field_components), "Energ": 8,
                  "Pi": 8 * 3, "Ji": 8 * 9, "Frequency": 16 * field_components}
    streams = {}

    def add(name, geometry, variable, count):
        spatial = {"line": n, "plane": n*n, "volume": n**3}
        per_sample = diag_sizes[variable] if geometry == "diagnostics" else spatial[geometry] * sizes[variable]
        # Headers, object encoding and snapshot/time metadata; intentionally rounded up.
        streams[name] = {"samples": count, "bytes_per_sample": per_sample,
                         "payload_bytes": count * per_sample,
                         "estimated_bytes": count * (per_sample + 4096)}

    if output.rules is not None:
        schedule = OutputSchedule(output, evolution.tmax, diagnostics.to_dict())
        for name, stream in schedule.streams.items():
            count = sum(any(rule.matches(i, total, evolution.tmax * i / total, evolution.tmax)
                            for rule in stream["rules"]) for i in range(total + 1))
            add(name, stream["geometry"], stream["variable"], count)
    else:
        # Legacy partial mappings are not merged by evolve's writer.
        flags = (output_config.get("data_save", output.data_save)
                 if isinstance(output_config, dict) else output.data_save)
        for name, enabled in flags.items():
            if not enabled or name == "grid":
                continue
            if name == "save_energies":
                for variable, enabled in diagnostics.to_dict().items():
                    if enabled:
                        add("save_energies_" + variable, "diagnostics", variable, total + 1)
            else:
                parts = name.split("_")
                geometry = "volume" if len(parts) == 2 else parts[1]
                add(name, geometry, parts[-1], total + 1)
                
    if evolution.absorber_enabled:
        per_sample = 32 * (5 + 3 * field_components)
        streams["absorption_history"] = {
            "samples": total + 1, "bytes_per_sample": per_sample,
            "payload_bytes": (total + 1) * per_sample,
            "estimated_bytes": (total + 1) * per_sample + 4096,
        }

    save_grid = output.rules is not None or flags.get("grid", False)
    grid_bytes = (3*n*8 + 4096) if save_grid else 0
    output_bytes = grid_bytes + sum(s["estimated_bytes"] for s in streams.values()) + 16384
    if output.copy_profiles:
        output_bytes += profile_bytes + 4096
    # A conservative scratch allowance also works for incremental cleanup.
    peak_disk = math.ceil(2 * output_bytes * 1.1)
    # Complex fields/work buffers + real density/potential/grids + half Fourier grids.
    memory = n**3 * (64 * field_components + 64) + n*n*(n//2+1)*32 + profile_bytes
    if diagnostics.Ji:
        # Component FFT, conjugate, gradient buffers and a component-summed current.
        memory += n**3 * (64 * field_components + 16)
    if evolution.absorber_enabled:
        memory += 32 * n**3 + 32 * field_components
    if evolution.potential_boundary == "isolated":
        # VGF preparation on 4N: real multiplier, inverse result and FFT scratch.
        # Include 2N kernel/work buffers conservatively; FFT library workspaces
        # remain backend dependent, as with the periodic estimate.
        memory += 32 * (4*n)**3 + 64 * (2*n)**3
    return ResourceEstimate(output_bytes, peak_disk, memory, streams)


def _check_destination(address):
    path = Path(address)
    if path.is_symlink() or (path.exists() and (not path.is_dir() or any(path.iterdir()))):
        raise FileExistsError(f"Output directory is not empty or is a symlink: {path}. "
                              "Choose a new run directory; evolve never overwrites or resumes an existing run.")
    return path


def preflight(evolution, output, diagnostics, components, profile_bytes=0):
    """Check budgets and free disk before allocating a simulation grid."""
    path = _check_destination(output["address"])
    config = OutputConfig.from_legacy(output)
    estimate = estimate_resources(evolution, output, diagnostics,
                                  field_components=components, profile_bytes=profile_bytes)
    if config.max_output_bytes is not None and estimate.output_bytes > config.max_output_bytes:
        raise ValueError(f"Estimated output {estimate.output_bytes} bytes exceeds max_output_bytes="
                         f"{config.max_output_bytes}. Save fewer volumes/variables or explicitly increase the budget.")
    if config.max_memory_bytes is not None and estimate.working_memory_bytes > config.max_memory_bytes:
        raise ValueError(f"Estimated working memory {estimate.working_memory_bytes} bytes exceeds "
                         f"max_memory_bytes={config.max_memory_bytes}. Reduce resolution or components.")
    parent = path
    while not parent.exists():
        parent = parent.parent
    free = shutil.disk_usage(parent).free
    if estimate.peak_disk_bytes > free:
        raise OSError(f"Insufficient free disk: estimated peak {estimate.peak_disk_bytes} bytes, "
                      f"available {free} bytes (includes consolidation scratch space).")
    print(estimate)
    return estimate


@contextmanager
def reserve_output(address):
    """Reserve an empty directory across metadata, snapshots and consolidation.

    The exclusive marker prevents two evolve calls from writing the same path.
    Failed runs retain their partial files for inspection/recovery, never deletion.
    """
    path = _check_destination(address)
    path.mkdir(parents=True, exist_ok=True)
    marker = path / ".euskara-running"
    fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        if any(p != marker for p in path.iterdir()):
            raise FileExistsError(f"Output changed during preparation: {path}; choose a new directory.")
        yield
    finally:
        marker.unlink()
