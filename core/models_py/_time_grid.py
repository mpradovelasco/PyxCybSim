"""Private float-time matching; inputs are already in canonical time units."""
from __future__ import annotations

import numpy as np


def _matching_time_indices(
    grid: np.ndarray, times: np.ndarray, *, step_error: float = 0.0,
) -> np.ndarray:
    """Nearest matching nodes, or -1 for genuinely off-grid times.

    Allow roundoff from grid arithmetic/conversion, scaled by the grid's time
    magnitude/span (no unit-dependent absolute floor). Bound each node's radius
    by a quarter of its nearest spacing so adjacent reporting nodes cannot
    collapse. This associates outputs only: it never changes event times.
    """
    grid = np.asarray(grid, dtype=float)
    times = np.asarray(times, dtype=float)
    if not grid.size:
        return np.full(times.shape, -1, dtype=int)
    right = np.clip(np.searchsorted(grid, times), 0, grid.size - 1)
    left = np.maximum(right - 1, 0)
    idx = np.where(np.abs(times - grid[left]) <= np.abs(times - grid[right]), left, right)
    scale = max(abs(grid[0]), abs(grid[-1]), grid[-1] - grid[0])
    tolerance = 8 * np.finfo(float).eps * np.maximum(scale, np.abs(times)) + idx * step_error
    spacing = np.full(grid.size, np.inf)
    if grid.size > 1:
        gaps = np.diff(grid)
        spacing[:-1] = gaps
        spacing[1:] = np.minimum(spacing[1:], gaps)
    tolerance = np.minimum(tolerance, 0.25 * spacing[idx])
    return np.where(np.abs(times - grid[idx]) <= tolerance, idx, -1)


def _uniform_output_indices(
    grid: np.ndarray, times: np.ndarray, *, time_scale: float | None = None,
) -> np.ndarray:
    """Match roundoff-equivalent nodes; retain ceiling sampling off the grid."""
    # min(diff(reporting_times)) can inherit subtraction error from the largest
    # reporting magnitude. Repeating that step accumulates this uncertainty.
    # This allowance is for internal-grid arithmetic, never event equivalence.
    scale = max(abs(grid[0]), abs(grid[-1]), 0.0 if time_scale is None else time_scale)
    matched = _matching_time_indices(grid, times, step_error=2 * np.finfo(float).eps * scale)
    ceiling = np.minimum(np.searchsorted(grid, times), grid.size - 1)
    return np.where(matched >= 0, matched, ceiling)


def _segment_output_mask(times: np.ndarray, start: float, end: float) -> np.ndarray:
    """Include actual interior samples and roundoff-equivalent endpoints."""
    mask = (times >= start) & (times <= end)
    endpoints = _matching_time_indices(times, np.array([start, end]))
    mask[endpoints[endpoints >= 0]] = True
    return mask


def _segment_grid(times: np.ndarray, start: float, end: float) -> np.ndarray:
    """Solver grid with physical segment endpoints and strict interior outputs."""
    interior = (times > start) & (times < end)
    endpoints = _matching_time_indices(times, np.array([start, end]))
    interior[endpoints[endpoints >= 0]] = False
    return np.concatenate(([start], times[interior], [end]))
