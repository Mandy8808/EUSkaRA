"""Typed configuration for simulation output."""

import re
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Mapping

from .schedule import SaveRule
from .consolidation import validate_cleanup

__all__ = ["OutputConfig"]


_DEFAULT_DATA_SAVE = {"grid": True, "save_rho": False, "save_psi": False, "save_phi": False,
                      "save_plane_rho": False, "save_plane_psi": False, "save_plane_phi": False,
                      "save_line_rho": True, "save_line_psi": True, "save_line_phi": True,
                      "save_energies": True,}


def _validate_campaign(value):
    """Keep campaign labels portable and node counts explicit."""
    if not isinstance(value, Mapping) or set(value) - {"experiment", "case", "variant", "nodes"}:
        raise ValueError("campaign accepts experiment, case, variant and nodes")
    campaign = dict(value)
    for key in ("experiment", "case", "variant"):
        label = campaign.get(key)
        if key == "variant" and label is None:
            continue
        if not isinstance(label, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", label):
            raise ValueError(f"campaign.{key} must be a nonempty portable label")
    nodes = campaign.get("nodes")
    if nodes is not None:
        if (not isinstance(nodes, (tuple, list)) or not nodes or
                any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in nodes)):
            raise ValueError("campaign.nodes must be a sequence of nonnegative integers or None")
        campaign["nodes"] = list(nodes)
    return campaign


@dataclass
class OutputConfig:
    """Validated output settings; construction does not create files.

    Parameters
    ----------
    format : str
        Archive format, ``npz`` or ``hdf5`` (case insensitive).
    address : str
        Run directory. Evolution protects existing results during preflight.
    save_number : int
        Positive number of intervals in the common output calendar.
    data_save : dict[str, bool]
        Classic output switches. A fresh default mapping is made per instance.
        Explicit selective rules use their own geometry and variable selection.
    copy_profiles : bool
        Copy input radial profiles into the run for provenance.
    rules : list[SaveRule] or None
        Selective output rules; None selects the classic output path.
    cleanup_policy : str
        Snapshot cleanup policy used during archive consolidation.
    consolidation_batch_size : int
        Positive maximum number of snapshots processed in a consolidation batch.
    max_output_bytes : int or None
        Positive estimated output budget in bytes; None disables this budget.
    max_memory_bytes : int or None
        Positive estimated working-memory budget in bytes; None disables it.
    campaign : dict or None
        Optional experiment and case labels, with optional variant and ordered
        radial node counts. These describe the input and never change address.

    Notes
    -----
    Budgets use approximate resource estimates, not hard process-memory limits.
    Selective rules are validated again before evolution creates output.
    """
    format: str = "npz"
    address: str = "Data"
    save_number: int = 10
    data_save: dict[str, bool] = field(default_factory=lambda: dict(_DEFAULT_DATA_SAVE))
    copy_profiles: bool = False
    rules: list[SaveRule] | None = None
    cleanup_policy: str = "after_success"
    consolidation_batch_size: int = 16
    max_output_bytes: int | None = 2 * 1024**3
    max_memory_bytes: int | None = None
    campaign: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        validate_cleanup(self.cleanup_policy, self.consolidation_batch_size)
        if self.campaign is not None:
            self.campaign = _validate_campaign(self.campaign)

        for name in ("max_output_bytes", "max_memory_bytes"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value <= 0):
                raise ValueError(f"{name} must be a positive integer or None")
        
        if self.rules is not None:
            if not isinstance(self.rules, (list, tuple)):
                raise TypeError("rules must be a sequence of SaveRule objects")
            self.rules = [SaveRule(**rule) if isinstance(rule, Mapping) else rule for rule in self.rules]
            if any(not isinstance(rule, SaveRule) for rule in self.rules):
                raise TypeError("rules must contain SaveRule objects")
            for rule in self.rules:
                rule.__post_init__()
        
        if not isinstance(self.format, str) or not self.format:
            raise ValueError("format must be a non-empty string")
        if not isinstance(self.address, str) or not self.address:
            raise ValueError("address must be a non-empty string")
        if isinstance(self.save_number, bool) or not isinstance(self.save_number, int) or self.save_number <= 0:
            raise ValueError("save_number must be a positive integer")
        if not isinstance(self.data_save, Mapping):
            raise TypeError("data_save must be a mapping")
        if any(not isinstance(key, str) or not isinstance(value, bool) for key, value in self.data_save.items()):
            raise TypeError("data_save keys must be strings and values booleans")
        self.format = self.format.lower()
        if self.format not in ("npz", "hdf5"):
            raise ValueError("format must be npz or hdf5")
        if not isinstance(self.copy_profiles, bool):
            raise TypeError("copy_profiles must be boolean")
        if set(self.data_save) - set(_DEFAULT_DATA_SAVE):
            raise ValueError("Unknown data_save keys")
        
        merged_data_save = dict(_DEFAULT_DATA_SAVE)
        merged_data_save.update(self.data_save)
        self.data_save = merged_data_save

    def to_dict(self) -> dict[str, Any]:
        """Return a new dictionary, recursively converting dataclass rules."""
        return asdict(self)

    @classmethod
    def from_legacy(cls, values: Mapping[str, Any] | None = None) -> "OutputConfig":
        """Build a validated configuration from a mapping; reject unknown keys."""
        values = {} if values is None else dict(values)
        allowed = {field.name for field in fields(cls)}
        unknown = set(values) - allowed
        if unknown:
            raise ValueError(f"Unknown output configuration keys: {sorted(unknown)}")
        return cls(**values)
