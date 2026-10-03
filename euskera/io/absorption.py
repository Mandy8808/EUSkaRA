"""Incremental mass accounting, independent of field output selections."""
import csv
import warnings
from pathlib import Path
import numpy as np
from ..evolution.absorber import component_masses


class AbsorptionHistory:
    schema_version = 1

    def __init__(self, address, initial_masses, *, balance_tolerance=1e-8):
        if balance_tolerance is not None and (isinstance(balance_tolerance, bool) or
                not np.isfinite(balance_tolerance) or balance_tolerance <= 0):
            raise ValueError('balance_tolerance must be positive and finite, or None')
        self.balance_tolerance = balance_tolerance
        self.balance_warned = False
        self.path = Path(address) / 'absorption_history.csv'
        self.initial = np.asarray(initial_masses, dtype=float).copy()
        if not np.isfinite(self.initial).all() or np.any(self.initial < 0) or self.initial.sum() <= 0:
            raise ValueError('Absorption requires positive finite initial total mass')
        self.absorbed = np.zeros_like(self.initial)
        self.last_step = None
        self.file = None

    def __enter__(self):
        self.file = self.path.open('x', newline='')
        self.writer = csv.writer(self.file)
        columns = ['step', 'time', 'mass_remaining_total', 'mass_absorbed_total', 'mass_balance_error']
        for a in range(len(self.initial)):
            columns += [f'mass_remaining_{a}', f'mass_absorbed_{a}', f'mass_balance_error_abs_{a}']
        self.writer.writerow(columns)
        self.write(0, 0., self.initial)
        return self

    def add(self, removed):
        self.absorbed += removed

    def write(self, step, time, remaining):
        if step == self.last_step:
            return
        remaining = np.asarray(remaining)
        error = remaining + self.absorbed - self.initial
        row = [step, time, remaining.sum(), self.absorbed.sum(), error.sum()/self.initial.sum()]
        for a in range(len(self.initial)):
            row.extend([remaining[a], self.absorbed[a], error[a]])
        self.writer.writerow(row)
        self.file.flush()
        self.last_step = step
        relative_error = row[4]
        if (not self.balance_warned and self.balance_tolerance is not None and
                (not np.isfinite(relative_error) or abs(relative_error) > self.balance_tolerance)):
            self.balance_warned = True
            warnings.warn(f'Absorption mass balance at step {step}: {relative_error:g}; '
                          f'advisory limit {self.balance_tolerance:g}. Output continues.',
                          UserWarning, stacklevel=2)

    def sample(self, step, time, psi, cell_volume):
        self.write(step, time, component_masses(psi, cell_volume))

    def __exit__(self, *exc):
        if self.file is not None:
            self.file.close()
