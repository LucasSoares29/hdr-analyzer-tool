"""EOTFs/OETFs reais (SMPTE ST 2084 PQ e ITU-R BT.2100 HLG) e heurística de detecção."""

import numpy as np

from src.core.colorimetry import REC2020_LUMA

PQ_M1 = 2610.0 / 16384.0
PQ_M2 = (2523.0 / 4096.0) * 128.0
PQ_C1 = 3424.0 / 4096.0
PQ_C2 = (2413.0 / 4096.0) * 32.0
PQ_C3 = (2392.0 / 4096.0) * 32.0
PQ_PEAK_NITS = 10000.0

HLG_A = 0.17883277
HLG_B = 1.0 - 4.0 * HLG_A
HLG_C = 0.55991073


def pq_eotf_nits(signal: np.ndarray) -> np.ndarray:
    """Converte sinal PQ normalizado [0, 1] para luminância linear em cd/m² (nits)."""
    e_prime = np.clip(signal.astype(np.float64), 0.0, 1.0)
    v = np.power(e_prime, 1.0 / PQ_M2)
    num = np.maximum(v - PQ_C1, 0.0)
    den = np.maximum(PQ_C2 - PQ_C3 * v, 1e-12)
    return PQ_PEAK_NITS * np.power(num / den, 1.0 / PQ_M1)


def pq_oetf_from_nits(nits: np.ndarray) -> np.ndarray:
    """Converte luminância linear em nits (cd/m²) para sinal PQ [0, 1]."""
    y = np.clip(nits.astype(np.float64) / PQ_PEAK_NITS, 0.0, 1.0)
    ym1 = np.power(y, PQ_M1)
    num = PQ_C1 + PQ_C2 * ym1
    den = 1.0 + PQ_C3 * ym1
    return np.clip(np.power(num / den, PQ_M2), 0.0, 1.0)


def hlg_eotf_nits(signal: np.ndarray, peak_nits: float = 1000.0) -> np.ndarray:
    """
    Converte sinal HLG normalizado [0, 1] para luminância linear de display (nits)
    via OETF inverso + OOTF BT.2100 (gamma de referência 1.2 em 1000 nits).
    """
    e_prime = np.clip(signal.astype(np.float64), 0.0, 1.0)

    scene = np.where(
        e_prime <= 0.5,
        (e_prime * e_prime) / 3.0,
        (np.exp((e_prime - HLG_C) / HLG_A) + HLG_B) / 12.0,
    )

    ys = np.tensordot(scene, REC2020_LUMA, axes=([-1], [0]))
    gamma = 1.2 * (1.111 ** np.log2(max(peak_nits, 1.0) / 1000.0))
    ootf_gain = peak_nits * np.power(np.maximum(ys, 0.0), gamma - 1.0)
    return scene * ootf_gain[..., None]


def detect_transfer_function(signal: np.ndarray, bit_depth: int = 16) -> tuple[str, float]:
    """
    Heurística de fallback quando não há chunk cICP no PNG.
    Imagens <= 8-bit sem cICP nunca recebem confiança alta de PQ.
    """
    if bit_depth <= 8:
        return "pq", 0.15

    luma = np.tensordot(np.clip(signal, 0.0, 1.0), REC2020_LUMA, axes=([-1], [0]))
    valid = luma[luma > 0.01]
    if valid.size < 64:
        return "pq", 0.25

    p50 = float(np.median(valid))
    p95 = float(np.percentile(valid, 95))
    p99 = float(np.percentile(valid, 99))
    frac_75 = float(np.mean(valid >= 0.75))
    frac_90 = float(np.mean(valid >= 0.90))

    # Conteúdo PQ típico (incluindo cenas bright com picos de 800-1000+ nits)
    if p99 >= 0.72 and (p95 >= 0.55 or frac_75 > 0.005):
        confidence = min(0.92, 0.65 + 0.25 * min(1.0, (p99 - 0.70) / 0.25))
        return "pq", confidence

    # HLG tende a ter corpo mais alto e uniforme sem cauda extrema próxima de 1.0
    if p50 >= 0.62 and frac_90 < 0.02:
        return "hlg", 0.68

    if p50 < 0.56 and p95 > 0.70:
        return "pq", 0.72

    return "pq", 0.45