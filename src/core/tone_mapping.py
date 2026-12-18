"""Tone mapping HDR -> SDR 8-bit (mobius, hable, reinhard, clip) e resolução de caminho."""

from pathlib import Path
import numpy as np

from src.core.colorimetry import MAT_2020_TO_709, REC2020_LUMA


def _linear_to_srgb(rgb_lin: np.ndarray) -> np.ndarray:
    x = np.clip(rgb_lin, 0.0, 1.0)
    return np.where(
        x <= 0.0031308,
        12.92 * x,
        1.055 * np.power(np.maximum(x, 0.0), 1.0 / 2.4) - 0.055,
    )


def _tm_mobius(x: np.ndarray, peak: float, j: float = 0.3) -> np.ndarray:
    """Curva Mobius (mpv/libplacebo): linear até `j`, depois transição suave até `peak`."""
    if peak <= j + 1e-6:
        return np.clip(x, 0.0, 1.0)
    a = -j * j * (peak - 1.0) / (j * j - 2.0 * j + peak)
    b = (j * j - 2.0 * j * peak + peak) / max(peak - 1.0, 1e-9)
    num = b * b + 2.0 * b * j + j * j
    den = b - a
    mapped = (num / max(den, 1e-9)) * ((x + a) / np.maximum(x + b, 1e-9))
    return np.where(x <= j, x, mapped)


def _tm_hable_partial(x: np.ndarray) -> np.ndarray:
    """Polinômio Uncharted 2 / Hable."""
    A, B, C, D, E, F = 0.15, 0.50, 0.10, 0.20, 0.02, 0.30
    return ((x * (A * x + C * B) + D * E) / (x * (A * x + B) + D * F)) - (E / F)


def _tm_hable(x: np.ndarray, peak: float) -> np.ndarray:
    w_val = float(_tm_hable_partial(np.array(peak, dtype=np.float64)))
    return _tm_hable_partial(x) / max(w_val, 1e-9)


def _tm_reinhard(x: np.ndarray, peak: float) -> np.ndarray:
    """Reinhard estendido com white point no pico real (MaxCLL / paper_white)."""
    p2 = max(peak * peak, 1.0)
    return (x * (1.0 + x / p2)) / (1.0 + x)


def _tm_clip(x: np.ndarray) -> np.ndarray:
    return np.clip(x, 0.0, 1.0)


def hdr_to_sdr_rgb8(
    linear_2020_nits: np.ndarray,
    method: str = "mobius",
    sdr_white_nits: float = 203.0,
    hdr_peak_nits: float | None = None,
) -> np.ndarray:
    """
    Converte luminância linear Rec.2020 (em nits) para PNG SDR 8-bit (sRGB)
    usando branco SDR = 203 nits e pico HDR automático (MaxCLL).
    """
    rgb_2020 = np.maximum(linear_2020_nits.astype(np.float64), 0.0)
    sdr_white = max(float(sdr_white_nits), 1.0)

    if hdr_peak_nits is None or hdr_peak_nits <= 0.0:
        max_rgb = np.max(rgb_2020, axis=-1)
        hdr_peak_nits = float(np.max(max_rgb))

    rgb_norm = rgb_2020 / sdr_white
    peak_norm = max(float(hdr_peak_nits) / sdr_white, 1.0)

    y_norm = np.tensordot(rgb_norm, REC2020_LUMA, axes=([-1], [0]))

    method_key = method.lower().strip()
    if method_key == "mobius":
        y_tm = _tm_mobius(y_norm, peak=peak_norm, j=0.3)
    elif method_key == "hable":
        y_tm = _tm_hable(y_norm, peak=peak_norm)
    elif method_key == "reinhard":
        y_tm = _tm_reinhard(y_norm, peak=peak_norm)
    elif method_key == "clip":
        y_tm = _tm_clip(y_norm)
    else:
        raise ValueError(f"Algoritmo de tone-mapping inválido: {method}")

    y_tm = np.clip(y_tm, 0.0, 1.0)
    if method_key == "clip":
        rgb_2020_tm = np.clip(rgb_norm, 0.0, 1.0)
    else:
        gain = np.where(y_norm > 1e-9, y_tm / np.maximum(y_norm, 1e-9), 0.0)
        rgb_2020_tm = rgb_norm * gain[..., None]

        desat_t = np.clip((y_norm - 1.0) / max(peak_norm - 1.0, 1.0), 0.0, 1.0)
        desat = np.power(desat_t, 1.2) * 0.45
        rgb_2020_tm = rgb_2020_tm * (1.0 - desat[..., None]) + y_tm[..., None] * desat[..., None]

    rgb_709_lin = np.tensordot(rgb_2020_tm, MAT_2020_TO_709, axes=([-1], [1]))
    srgb = _linear_to_srgb(rgb_709_lin)
    return np.round(np.clip(srgb, 0.0, 1.0) * 255.0).astype(np.uint8)


def resolve_sdr_output_path(input_path: str | Path, explicit_output: str | None = None) -> Path:
    inp = Path(input_path)
    if not explicit_output:
        return inp.with_name(f"{inp.stem}_sdr.png")

    out = Path(explicit_output)
    stem = out.stem if out.stem.endswith("_sdr") else f"{out.stem}_sdr"
    return out.with_name(f"{stem}.png")