"""Mapeamento vetorizado de nits para RGB, heatmap HDR e barra de referência."""

import numpy as np

from src.core.colorimetry import REC2020_LUMA


def nit_to_rgb(y_nits: np.ndarray) -> np.ndarray:
    """
    Mapeia luminância linear em nits (Rec.2020 Y) para RGB uint8 seguindo
    as 6 faixas:
      0-100: preto -> branco (SDR)
      100-203: ciano -> azul escuro (Paper White)
      203-400: verde (HDR básico)
      400-600: amarelo (HDR intermediário)
      600-1000: laranja -> vermelho (Altas luzes / picos)
      >1000: rosa/magenta -> roxo intenso
    """
    y = np.asarray(y_nits, dtype=np.float64)
    out = np.zeros((*y.shape, 3), dtype=np.uint8)

    m0 = y <= 100.0
    t0 = np.clip(y / 100.0, 0.0, 1.0)
    g0 = np.round(t0 * 255.0).astype(np.uint8)
    out[m0] = np.stack([g0[m0], g0[m0], g0[m0]], axis=-1)

    m1 = (y > 100.0) & (y <= 203.0)
    t1 = np.clip((y - 100.0) / 103.0, 0.0, 1.0)
    out[m1, 0] = 0
    out[m1, 1] = np.round((1.0 - t1[m1]) * 255.0).astype(np.uint8)
    out[m1, 2] = np.round(255.0 - t1[m1] * (255.0 - 110.0)).astype(np.uint8)

    m2 = (y > 203.0) & (y <= 400.0)
    t2 = np.clip((y - 203.0) / 197.0, 0.0, 1.0)
    out[m2, 0] = 0
    out[m2, 1] = np.round((0.45 + 0.55 * t2[m2]) * 255.0).astype(np.uint8)
    out[m2, 2] = 0

    m3 = (y > 400.0) & (y <= 600.0)
    t3 = np.clip((y - 400.0) / 200.0, 0.0, 1.0)
    v3 = np.round((0.55 + 0.45 * t3[m3]) * 255.0).astype(np.uint8)
    out[m3, 0] = v3
    out[m3, 1] = v3
    out[m3, 2] = 0

    m4 = (y > 600.0) & (y <= 1000.0)
    t4 = np.clip((y - 600.0) / 400.0, 0.0, 1.0)
    out[m4, 0] = 255
    out[m4, 1] = np.round((1.0 - t4[m4]) * 140.0).astype(np.uint8)
    out[m4, 2] = 0

    m5 = y > 1000.0
    t5 = np.clip(np.log10(np.maximum(y, 1000.0) / 1000.0), 0.0, 1.0)
    out[m5, 0] = np.round((1.0 - t5[m5]) * 255.0 + t5[m5] * 135.0).astype(np.uint8)
    out[m5, 1] = np.round((1.0 - t5[m5]) * 40.0).astype(np.uint8)
    out[m5, 2] = np.round((1.0 - t5[m5]) * 180.0 + t5[m5] * 255.0).astype(np.uint8)

    return out


def create_nit_heatmap(linear_nits: np.ndarray) -> np.ndarray:
    """Gera heatmap RGB (uint8) a partir de luminância linear em nits."""
    y_nits = np.tensordot(linear_nits, REC2020_LUMA, axes=([-1], [0]))
    return nit_to_rgb(y_nits)


def build_nit_colorbar_rgb(width: int, height: int = 18) -> np.ndarray:
    edges = [
        (0.0, 100.0),
        (100.0, 203.0),
        (203.0, 400.0),
        (400.0, 600.0),
        (600.0, 1000.0),
        (1000.0, 10000.0),
    ]
    n_bands = len(edges)
    seg_w = max(1, width // n_bands)
    bar = np.zeros((height, width, 3), dtype=np.uint8)

    for idx, (lo, hi) in enumerate(edges):
        x0 = idx * seg_w
        x1 = width if idx == n_bands - 1 else min(width, (idx + 1) * seg_w)
        if x1 <= x0:
            continue
        span = x1 - x0
        ramp = np.linspace(lo, hi, span, dtype=np.float64)
        row_rgb = nit_to_rgb(ramp)
        bar[:, x0:x1, :] = row_rgb[None, :, :]

    return bar