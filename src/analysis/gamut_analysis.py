"""Análise de gamut Rec.2020 vs Rec.709 / DCI-P3 no espaço CIE 1931 xy."""

import numpy as np

from src.core.colorimetry import (
    D65_WHITE,
    MAT_2020_TO_709,
    PRIMARIES_P3,
    PRIMARIES_REC709,
    REC2020_LUMA,
)
from src.core.tone_mapping import hdr_to_sdr_rgb8


def _points_in_triangle_mask(xy: np.ndarray, tri: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Teste baricêntrico vetorizado para pontos (N, 2) dentro do triângulo (3, 2)."""
    p = np.asarray(xy, dtype=np.float64)
    t = np.asarray(tri, dtype=np.float64)
    a, b, c = t[0], t[1], t[2]

    v0 = c - a
    v1 = b - a
    v2 = p - a

    dot00 = np.dot(v0, v0)
    dot01 = np.dot(v0, v1)
    dot11 = np.dot(v1, v1)
    dot02 = np.einsum("ni,i->n", v2, v0)
    dot12 = np.einsum("ni,i->n", v2, v1)

    inv_denom = 1.0 / max(dot00 * dot11 - dot01 * dot01, 1e-12)
    u = (dot11 * dot02 - dot01 * dot12) * inv_denom
    v = (dot00 * dot12 - dot01 * dot02) * inv_denom

    return (u >= -eps) & (v >= -eps) & (u + v <= 1.0 + eps)


def analyze_gamut_rec2020(
    linear_nits: np.ndarray,
    source_signal: np.ndarray | None = None,
    sdr_preview_rgb8: np.ndarray | None = None,
    tone_mapping: str = "mobius",
    max_points: int = 8000,
) -> tuple[np.ndarray, dict[str, float], np.ndarray]:
    """
    Calcula percentuais de pixels dentro/fora de Rec.709, P3-only e Rec.2020-only.
    Na saída visual:
      - Pixels dentro do Rec.709: tons de cinza (base SDR tone-mapped).
      - Pixels fora do Rec.709: cor original da base SDR tone-mapped.
    """
    arr = np.maximum(np.asarray(linear_nits, dtype=np.float64), 0.0)
    h, w, _ = arr.shape

    # Base visual SDR tone-mapped (reaproveita sdr_rgb8 se já foi calculado no pipeline)
    if sdr_preview_rgb8 is not None and sdr_preview_rgb8.shape[:2] == (h, w):
        base_rgb = np.asarray(sdr_preview_rgb8, dtype=np.float64)
    else:
        hdr_peak = max(float(np.max(arr)), 203.0)
        base_rgb = hdr_to_sdr_rgb8(
            arr,
            method=tone_mapping,
            sdr_white_nits=203.0,
            hdr_peak_nits=hdr_peak,
        ).astype(np.float64)

    # Conversão linear Rec.2020 -> Rec.709 preservando negativos para detectar fora do gamut
    rec709_lin = np.tensordot(arr, MAT_2020_TO_709, axes=([-1], [1]))
    rgb_sum = np.sum(arr, axis=-1)
    active = rgb_sum > 1e-6

    # Coordenadas xy aproximadas via primárias Rec.2020 / D65
    prim_xy = np.array(
        [
            [0.708, 0.292],  # R Rec.2020
            [0.170, 0.797],  # G Rec.2020
            [0.131, 0.046],  # B Rec.2020
        ],
        dtype=np.float64,
    )
    weights = np.where(active[..., None], arr / np.maximum(rgb_sum[..., None], 1e-12), 0.0)
    xy_map = np.tensordot(weights, prim_xy, axes=([-1], [0]))
    xy_map[~active] = D65_WHITE

    flat_xy = xy_map.reshape(-1, 2)
    flat_active = active.reshape(-1)

    in_p3 = _points_in_triangle_mask(flat_xy, PRIMARIES_P3)
    in_709_tri = _points_in_triangle_mask(flat_xy, PRIMARIES_REC709)

    # Fora de Rec.709 por cromaticidade (negativos na conversão linear OU fora do triângulo Rec.709)
    eps = 1e-4
    outside_709_lin = np.any(rec709_lin < -eps, axis=-1)
    outside_709_tri = (~in_709_tri).reshape(h, w)
    outside_709 = active & (outside_709_lin | outside_709_tri)
    inside_709 = ~outside_709

    total_px = float(h * w)
    in_709_pct = float(np.sum(inside_709) / total_px * 100.0)
    outside_709_pct = float(np.sum(outside_709) / total_px * 100.0)

    flat_outside = outside_709.reshape(-1)
    active_out = flat_active & flat_outside
    p3_only_mask = active_out & in_p3 & (~in_709_tri)
    rec2020_only_mask = active_out & (~in_p3)

    p3_only_pct = float(np.sum(p3_only_mask) / total_px * 100.0)
    rec2020_only_pct = float(np.sum(rec2020_only_mask) / total_px * 100.0)

    # Composição visual:
    # - Dentro do Rec.709 -> tons de cinza
    # - Fora do Rec.709   -> cor original da base SDR tone-mapped
    gray = np.tensordot(base_rgb, REC2020_LUMA, axes=([-1], [0]))
    gray_rgb = np.repeat(gray[..., None], 3, axis=-1)

    out_rgb = np.where(outside_709[..., None], base_rgb, gray_rgb).astype(np.uint8)

    # Amostra de pontos para o diagrama CIE no overlay
    candidate_idx = np.flatnonzero(flat_active)
    if candidate_idx.size > 0:
        if candidate_idx.size > max_points:
            step = max(1, candidate_idx.size // max_points)
            candidate_idx = candidate_idx[::step][:max_points]
        xy_points = flat_xy[candidate_idx]
    else:
        xy_points = np.empty((0, 2), dtype=np.float64)

    stats = {
        "in_rec709_pct": in_709_pct,
        "outside_rec709_pct": outside_709_pct,
        "p3_only_pct": p3_only_pct,
        "rec2020_only_pct": rec2020_only_pct,
    }
    return out_rgb, stats, xy_points