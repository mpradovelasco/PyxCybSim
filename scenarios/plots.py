"""scenarios.plots

Plot helpers used by experiment scripts.

The experiments are free to build their own plots; this module provides
high-level building blocks that keep style consistent.

This module uses matplotlib only.
"""

from __future__ import annotations

from typing import Any, Iterable, Sequence, Tuple

import numpy as np

import matplotlib.pyplot as plt


def heatmap_with_contours(
    *,
    X: np.ndarray,
    Y: np.ndarray,
    Z: np.ndarray,
    mask: np.ndarray | None = None,
    xlabel: str,
    ylabel: str,
    title: str,
    contour_levels: Sequence[float] | None = None,
    show_colorbar: bool = True,
) -> plt.Figure:
    """Heatmap Z(X,Y) with optional contour lines and boolean mask overlay."""
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    Z = np.asarray(Z, dtype=float)
    if Z.shape != (Y.size, X.size):
        raise ValueError("Z must have shape (len(Y), len(X))")

    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(
        Z,
        origin="lower",
        aspect="auto",
        extent=[float(X.min()), float(X.max()), float(Y.min()), float(Y.max())],
    )

    if show_colorbar:
        fig.colorbar(im, ax=ax)

    if contour_levels is not None:
        xx, yy = np.meshgrid(X, Y)
        cs = ax.contour(xx, yy, Z, levels=list(contour_levels))
        ax.clabel(cs, inline=True, fontsize=8)

    if mask is not None:
        mask = np.asarray(mask, dtype=bool)
        if mask.shape != Z.shape:
            raise ValueError("mask must have same shape as Z")
        # overlay: show mask boundary by contour at 0.5
        xx, yy = np.meshgrid(X, Y)
        ax.contour(xx, yy, mask.astype(float), levels=[0.5], linewidths=2.0)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    return fig


def colored_time_profiles(
    *,
    t_h: np.ndarray,
    Y: np.ndarray,
    color_values: np.ndarray,
    xlabel: str,
    ylabel: str,
    title: str,
    cmap: str = "viridis",
) -> plt.Figure:
    """Plot multiple time profiles, colored by a scalar parameter.

    Parameters
    ----------
    t_h:
        1D time array.
    Y:
        2D array (n_curves, n_times).
    color_values:
        1D array length n_curves.
    """
    t_h = np.asarray(t_h, dtype=float)
    Y = np.asarray(Y, dtype=float)
    c = np.asarray(color_values, dtype=float)
    if Y.ndim != 2 or Y.shape[1] != t_h.size:
        raise ValueError("Y must have shape (n_curves, len(t_h))")
    if c.size != Y.shape[0]:
        raise ValueError("color_values must have length n_curves")

    fig, ax = plt.subplots(figsize=(8, 5))
    norm = plt.Normalize(vmin=float(c.min()), vmax=float(c.max()))
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    for i in range(Y.shape[0]):
        ax.plot(t_h, Y[i, :], color=sm.to_rgba(c[i]))
    fig.colorbar(sm, ax=ax, label="parameter")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    return fig


def scatter3d(
    *,
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    c: np.ndarray | None = None,
    xlabel: str,
    ylabel: str,
    zlabel: str,
    title: str,
    cmap: str = "viridis",
) -> plt.Figure:
    """3D scatter plot."""
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    z = np.asarray(z, dtype=float).ravel()
    if c is not None:
        c = np.asarray(c, dtype=float).ravel()
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    sc = ax.scatter(x, y, z, c=c, cmap=cmap)
    if c is not None:
        fig.colorbar(sc, ax=ax, shrink=0.7)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_zlabel(zlabel)
    ax.set_title(title)
    return fig


def surface3d(
    *,
    X: np.ndarray,
    Y: np.ndarray,
    Z: np.ndarray,
    xlabel: str,
    ylabel: str,
    zlabel: str,
    title: str,
    cmap: str = "viridis",
) -> plt.Figure:
    """3D surface plot from gridded data."""
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    Z = np.asarray(Z, dtype=float)
    xx, yy = np.meshgrid(X, Y)

    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    surf = ax.plot_surface(xx, yy, Z, cmap=cmap)
    fig.colorbar(surf, ax=ax, shrink=0.7)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_zlabel(zlabel)
    ax.set_title(title)
    return fig
