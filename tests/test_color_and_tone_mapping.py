"""Testes de preservação de gamut fora de Rec.709 (scRGB negativo) e curvas de tone mapping."""

import numpy as np
import pytest

from src.analysis.gamut_analysis import analyze_gamut_rec2020
from src.core.colorimetry import MAT_2020_TO_709
from src.core.tone_mapping import hdr_to_sdr_rgb8, resolve_sdr_output_path
from src.io_hdr.image_loader import load_hdr_image


def test_jxr_preserves_negative_scrgb_wide_gamut(tmp_path, monkeypatch):
    # Verde puro em Rec.2020 convertido para scRGB Rec.709 gera componentes negativos (R < 0, B < 0)
    rec2020_green_nits = np.full((16, 16, 3), 0.0, dtype=np.float64)
    rec2020_green_nits[..., 1] = 200.0
    scrgb_709_nits = np.tensordot(rec2020_green_nits, MAT_2020_TO_709, axes=([-1], [1]))
    scrgb_709 = scrgb_709_nits / 80.0
    assert np.min(scrgb_709) < 0.0, "Esperava componente negativo no scRGB para cor fora de Rec.709"

    fake_jxr = tmp_path / "wide_gamut.jxr"
    fake_jxr.write_bytes(b"FAKE")

    monkeypatch.setattr("src.io_hdr.image_loader.load_jxr_scrgb", lambda path, lang="pt-br": scrgb_709)

    pq_sig, is_jxr, linear_2020, _ = load_hdr_image(fake_jxr, lang="en")
    assert is_jxr is True
    assert linear_2020 is not None

    _, stats, _ = analyze_gamut_rec2020(linear_2020, source_signal=pq_sig)
    assert stats["outside_rec709_pct"] > 99.0
    assert stats["rec2020_only_pct"] > 99.0


@pytest.mark.parametrize("method", ["mobius", "hable", "reinhard", "clip"])
def test_tone_mapping_curves_return_valid_uint8(method):
    linear = np.array(
        [
            [[0.0, 0.0, 0.0], [100.0, 100.0, 100.0]],
            [[203.0, 203.0, 203.0], [1500.0, 1500.0, 1500.0]],
        ],
        dtype=np.float64,
    )
    out = hdr_to_sdr_rgb8(linear, method=method, sdr_white_nits=203.0, hdr_peak_nits=1500.0)
    assert out.shape == linear.shape
    assert out.dtype == np.uint8
    assert out[0, 0, 0] == 0
    assert out[1, 1, 0] == 255


def test_resolve_sdr_output_path():
    assert resolve_sdr_output_path("dir/foto.jxr").name == "foto_sdr.png"
    assert resolve_sdr_output_path("dir/foto.jxr", "out/custom.png").name == "custom_sdr.png"
    assert resolve_sdr_output_path("dir/foto.jxr", "out/custom_sdr.png").name == "custom_sdr.png"