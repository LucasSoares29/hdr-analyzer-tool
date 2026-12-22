"""Mapeamento vetorizado de nits para RGB, heatmap HDR configurável por .ini e barra de referência."""

import configparser
from dataclasses import dataclass
from pathlib import Path
import numpy as np

from src.core.colorimetry import REC2020_LUMA


@dataclass(frozen=True)
class NitBand:
    min_nits: float
    max_nits: float
    label_pt: str
    label_en: str
    tick_label: str
    color_start: tuple[int, int, int]
    color_end: tuple[int, int, int]
    mode: str = "linear"


DEFAULT_BANDS: tuple[NitBand, ...] = (
    NitBand(0.0, 100.0, "0-100: SDR (preto->branco)", "0-100: SDR (black->white)", "0", (0, 0, 0), (255, 255, 255), "linear"),
    NitBand(100.0, 203.0, "100-203: Paper White (ciano->azul)", "100-203: Diffuse White (cyan->blue)", "100", (0, 255, 255), (0, 0, 110), "linear"),
    NitBand(203.0, 400.0, "203-400: HDR básico (verde)", "203-400: Base HDR (green)", "203", (0, 115, 0), (0, 255, 0), "linear"),
    NitBand(400.0, 600.0, "400-600: HDR interm. (amarelo)", "400-600: Mid HDR (yellow)", "400", (140, 140, 0), (255, 255, 0), "linear"),
    NitBand(600.0, 1000.0, "600-1000: Picos (laranja->verm.)", "600-1000: Highlights (orange->red)", "600", (255, 140, 0), (255, 0, 0), "linear"),
    NitBand(1000.0, 10000.0, ">1000: Ultra HDR (rosa/mag./roxo)", ">1000: Specular/Ultra (pink/mag./purple)", "1k", (255, 40, 180), (135, 0, 255), "log10"),
)


def _parse_rgb(raw: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    text = (raw or "").strip()
    if text.startswith("#") and len(text) in (7, 4):
        hex_val = text[1:]
        if len(hex_val) == 3:
            hex_val = "".join(ch * 2 for ch in hex_val)
        return (int(hex_val[0:2], 16), int(hex_val[2:4], 16), int(hex_val[4:6], 16))
    parts = [p.strip() for p in text.split(",")]
    if len(parts) != 3:
        return fallback
    return tuple(int(np.clip(float(p), 0.0, 255.0)) for p in parts)  # type: ignore[return-value]


def load_heatmap_bands(
    config_path: str | Path | None = None,
    band_count: int | None = None,
) -> list[NitBand]:
    """
    Carrega as faixas de nits de um arquivo .ini (padrão: DEFAULT_BANDS).
    Permite limitar/customizar a quantidade de faixas via `band_count` ou `band_count` no .ini.
    """
    bands: list[NitBand] = list(DEFAULT_BANDS)

    if config_path:
        cfg_path = Path(config_path)
        if cfg_path.exists():
            parser = configparser.ConfigParser()
            parser.read(cfg_path, encoding="utf-8")

            ini_count = None
            if parser.has_option("heatmap", "band_count"):
                ini_count = max(1, parser.getint("heatmap", "band_count"))

            band_sections = sorted(
                (s for s in parser.sections() if s.lower().startswith("band_")),
                key=lambda s: int(s.split("_", 1)[1]) if "_" in s and s.split("_", 1)[1].isdigit() else 9999,
            )

            parsed: list[NitBand] = []
            for idx, sec in enumerate(band_sections):
                fb = DEFAULT_BANDS[idx] if idx < len(DEFAULT_BANDS) else DEFAULT_BANDS[-1]
                min_n = parser.getfloat(sec, "min_nits", fallback=fb.min_nits)
                max_n = parser.getfloat(sec, "max_nits", fallback=fb.max_nits)
                default_lbl = f"{min_n:g}-{max_n:g}"
                label_pt = parser.get(sec, "label_pt", fallback=parser.get(sec, "label", fallback=default_lbl))
                label_en = parser.get(sec, "label_en", fallback=parser.get(sec, "label", fallback=default_lbl))
                tick_label = parser.get(sec, "tick_label", fallback=f"{min_n:g}")
                c_start = _parse_rgb(parser.get(sec, "color_start", fallback=""), fb.color_start)
                c_end = _parse_rgb(parser.get(sec, "color_end", fallback=""), fb.color_end)
                mode = parser.get(sec, "mode", fallback=fb.mode).strip().lower()
                parsed.append(
                    NitBand(
                        min_nits=min_n,
                        max_nits=max_n,
                        label_pt=label_pt,
                        label_en=label_en,
                        tick_label=tick_label,
                        color_start=c_start,
                        color_end=c_end,
                        mode=mode,
                    )
                )

            if parsed:
                if ini_count is not None:
                    parsed = parsed[:ini_count]
                bands = parsed

    if band_count is not None:
        target = max(1, int(band_count))
        bands = bands[:target]

    return bands


def nit_to_rgb(
    y_nits: np.ndarray,
    bands: list[NitBand] | tuple[NitBand, ...] | None = None,
) -> np.ndarray:
    """Mapeia luminância linear em nits (Rec.2020 Y) para RGB uint8 usando as faixas configuradas."""
    active_bands = list(bands) if bands else list(DEFAULT_BANDS)
    y = np.asarray(y_nits, dtype=np.float64)
    out = np.zeros((*y.shape, 3), dtype=np.uint8)

    for idx, band in enumerate(active_bands):
        lo = float(band.min_nits)
        hi = max(float(band.max_nits), lo + 1e-6)
        is_first = idx == 0
        is_last = idx == len(active_bands) - 1

        if is_first and is_last:
            mask = np.ones_like(y, dtype=bool)
        elif is_first:
            mask = y <= hi
        elif is_last:
            mask = y > lo
        else:
            mask = (y > lo) & (y <= hi)

        if not np.any(mask):
            continue

        vals = y[mask]
        if band.mode == "log10" and lo > 0.0:
            t = np.clip(np.log10(np.maximum(vals, lo) / lo) / max(np.log10(hi / lo), 1e-6), 0.0, 1.0)
        else:
            t = np.clip((vals - lo) / (hi - lo), 0.0, 1.0)

        c0 = np.asarray(band.color_start, dtype=np.float64)
        c1 = np.asarray(band.color_end, dtype=np.float64)
        rgb = np.round(c0[None, :] * (1.0 - t[:, None]) + c1[None, :] * t[:, None]).astype(np.uint8)
        out[mask] = rgb

    return out


def create_nit_heatmap(
    linear_nits: np.ndarray,
    bands: list[NitBand] | tuple[NitBand, ...] | None = None,
) -> np.ndarray:
    """Gera heatmap RGB (uint8) a partir de luminância linear em nits."""
    y_nits = np.tensordot(linear_nits, REC2020_LUMA, axes=([-1], [0]))
    return nit_to_rgb(y_nits, bands=bands)


def build_nit_colorbar_rgb(
    width: int,
    height: int = 18,
    bands: list[NitBand] | tuple[NitBand, ...] | None = None,
) -> np.ndarray:
    active_bands = list(bands) if bands else list(DEFAULT_BANDS)
    n_bands = max(1, len(active_bands))
    seg_w = max(1, width // n_bands)
    bar = np.zeros((height, width, 3), dtype=np.uint8)

    for idx, band in enumerate(active_bands):
        x0 = idx * seg_w
        x1 = width if idx == n_bands - 1 else min(width, (idx + 1) * seg_w)
        if x1 <= x0:
            continue
        span = x1 - x0
        lo = float(band.min_nits)
        hi = max(float(band.max_nits), lo + 1e-6)
        ramp = np.linspace(lo, hi, span, dtype=np.float64)
        row_rgb = nit_to_rgb(ramp, bands=[band])
        bar[:, x0:x1, :] = row_rgb[None, :, :]

    return bar