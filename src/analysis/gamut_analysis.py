"""Análise real de cobertura de gamut fora de Rec.709 no espaço CIE 1931 (x, y)."""

import numpy as np

from src.core.colorimetry import MAT_2020_TO_XYZ, PRIMARIES_P3, PRIMARIES_REC709


def _points_in_triangle_xy(
    px: np.ndarray,
    py: np.ndarray,
    triangle: tuple[tuple[float, float], tuple[float, float], tuple[float, float]],
    tol: float = 1e-3,
) -> np.ndarray:
    (x0, y0), (x1, y1), (x2, y2) = triangle
    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / det
    w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / det
    w2 = 1.0 - w0 - w1
    return (w0 >= -tol) & (w1 >= -tol) & (w2 >= -tol)


def analyze_gamut_rec2020(
    linear_nits: np.ndarray,
    source_signal: np.ndarray | None = None,
    tol: float = 1e-3,
):
    safe_linear = np.maximum(linear_nits.astype(np.float64), 0.0)
    xyz = np.tensordot(safe_linear, MAT_2020_TO_XYZ, axes=([-1], [1]))
    y_2020 = np.maximum(xyz[..., 1], 0.0)
    xyz_sum = xyz[..., 0] + xyz[..., 1] + xyz[..., 2]

    active = (y_2020 > 1e-4) & (xyz_sum > 1e-6)
    cx = np.zeros_like(y_2020, dtype=np.float64)
    cy = np.zeros_like(y_2020, dtype=np.float64)
    cx[active] = np.clip(xyz[..., 0][active] / xyz_sum[active], 0.0, 1.0)
    cy[active] = np.clip(xyz[..., 1][active] / xyz_sum[active], 0.0, 1.0)

    in_709 = _points_in_triangle_xy(cx, cy, PRIMARIES_REC709, tol=tol)
    in_p3 = _points_in_triangle_xy(cx, cy, PRIMARIES_P3, tol=tol)

    total_active = int(np.sum(active))
    if total_active == 0:
        stats = {
            "in_rec709_pct": 100.0,
            "outside_rec709_pct": 0.0,
            "p3_only_pct": 0.0,
            "rec2020_only_pct": 0.0,
        }
        vis = np.zeros((*y_2020.shape, 3), dtype=np.uint8)
        return vis, stats, np.empty((0, 2), dtype=np.float64)

    out_709 = active & (~in_709)
    p3_only = out_709 & in_p3
    rec2020_only = out_709 & (~in_p3)

    stats = {
        "in_rec709_pct": float(np.sum(active & in_709) / total_active * 100.0),
        "outside_rec709_pct": float(np.sum(out_709) / total_active * 100.0),
        "p3_only_pct": float(np.sum(p3_only) / total_active * 100.0),
        "rec2020_only_pct": float(np.sum(rec2020_only) / total_active * 100.0),
    }

    if source_signal is not None:
        orig_rgb = np.round(np.clip(source_signal, 0.0, 1.0) * 255.0).astype(np.uint8)
    else:
        norm_hdr = np.clip(safe_linear / max(float(np.max(safe_linear)), 1.0), 0.0, 1.0)
        orig_rgb = np.round(np.power(norm_hdr, 1.0 / 2.2) * 255.0).astype(np.uint8)

    gray_level = np.round(
        np.clip(np.power(np.clip(y_2020 / 203.0, 0.0, 1.0), 1.0 / 2.2), 0.0, 1.0) * 255.0
    ).astype(np.uint8)
    gray_rgb = np.stack([gray_level, gray_level, gray_level], axis=-1)

    vis = gray_rgb.copy()
    vis[out_709] = orig_rgb[out_709]

    xy_active = np.column_stack([cx[active], cy[active]])
    if xy_active.shape[0] > 40000:
        rng = np.random.default_rng(0)
        idx = rng.choice(xy_active.shape[0], size=40000, replace=False)
        xy_sample = xy_active[idx]
    else:
        xy_sample = xy_active

    return vis, stats, xy_sample