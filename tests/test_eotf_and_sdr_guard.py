"""Testes de EOTF (PQ <= 1000, PQ > 1000, HLG), leitura de cICP e proteção contra SDR 8-bit."""

import struct
import zlib
import numpy as np
import pytest
from PIL import Image

from src.core.transfer_functions import (
    detect_transfer_function,
    hlg_eotf_nits,
    pq_eotf_nits,
    pq_oetf_from_nits,
)
from src.io_hdr.hdr_png_writer import save_hdr_pq_png
from src.io_hdr.image_loader import parse_png_hdr_metadata
from src.pipeline import process_hdr_image


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _save_hlg_png_16bit(path, signal_01: np.ndarray, master_peak_nits: float = 1000.0):
    h, w, _ = signal_01.shape
    rgb16 = np.round(np.clip(signal_01, 0.0, 1.0) * 65535.0).astype(">u2")
    filter_col = np.zeros((h, 1), dtype=np.uint8)
    raw_rows = np.hstack([filter_col, rgb16.view(np.uint8).reshape(h, w * 6)])
    idat = zlib.compress(raw_rows.tobytes(), level=6)

    ihdr = struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)
    cicp = struct.pack(">BBBB", 9, 18, 0, 1)  # 18 = HLG

    def _c(val: float) -> int:
        return int(round(val * 50000.0))

    mdcv = struct.pack(
        ">HHHHHHHHII",
        _c(0.708), _c(0.292),
        _c(0.170), _c(0.797),
        _c(0.131), _c(0.046),
        _c(0.3127), _c(0.3290),
        int(round(master_peak_nits * 10000.0)),
        1,
    )

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_png_chunk(b"IHDR", ihdr))
        f.write(_png_chunk(b"cICP", cicp))
        f.write(_png_chunk(b"mDCV", mdcv))
        f.write(_png_chunk(b"IDAT", idat))
        f.write(_png_chunk(b"IEND", b""))


def test_sdr_8bit_grey_ramp_warns_and_strict_rejects(tmp_path, capsys):
    ramp = np.tile(np.linspace(0, 255, 64, dtype=np.uint8)[None, :], (16, 1))
    rgb = np.stack([ramp, ramp, ramp], axis=-1)
    sdr_path = tmp_path / "sdr_ramp.png"
    Image.fromarray(rgb, mode="RGB").save(sdr_path)

    meta = parse_png_hdr_metadata(sdr_path)
    assert meta.bit_depth == 8
    assert meta.transfer_function is None

    # Heurística nunca deve dar confiança alta para <= 8-bit
    _, conf = detect_transfer_function(rgb.astype(np.float64) / 255.0, bit_depth=8)
    assert conf <= 0.2

    # Sem --strict-hdr: executa mas emite alerta explícito
    process_hdr_image(str(sdr_path), lang="en")
    out = capsys.readouterr().out
    assert "WARNING: 8-bit PNG" in out

    # Com --strict-hdr: recusa com ValueError
    with pytest.raises(ValueError, match="strict-hdr"):
        process_hdr_image(str(sdr_path), lang="en", strict_hdr=True)


def test_pq_16bit_under_1000_nits(tmp_path):
    nits = np.full((16, 16, 3), 100.0, dtype=np.float64)
    nits[:4, :4] = 850.0
    pq = pq_oetf_from_nits(nits)

    p = tmp_path / "pq_850.png"
    save_hdr_pq_png(p, pq, max_cll=850, max_fall=140, master_peak_nits=1000.0, quantize_10bit=False)

    _, _, _, _, metrics = process_hdr_image(str(p), eotf="auto", lang="en")
    assert 840.0 <= metrics["max_nits"] <= 860.0
    assert 840.0 <= metrics["max_cll"] <= 860.0


def test_pq_16bit_over_1000_nits(tmp_path):
    nits = np.full((16, 16, 3), 203.0, dtype=np.float64)
    nits[0:2, 0:2] = 4000.0
    pq = pq_oetf_from_nits(nits)

    p = tmp_path / "pq_4000.png"
    save_hdr_pq_png(p, pq, max_cll=4000, max_fall=250, master_peak_nits=4000.0, quantize_10bit=False)

    _, _, _, _, metrics = process_hdr_image(str(p), eotf="auto", lang="en")
    assert 3950.0 <= metrics["max_nits"] <= 4050.0
    assert 3950.0 <= metrics["max_cll"] <= 4050.0


def test_hlg_16bit_1000_nits_with_cicp(tmp_path):
    hlg_sig = np.full((16, 16, 3), 0.5, dtype=np.float64)
    hlg_sig[0:4, 0:4] = 1.0

    p = tmp_path / "hlg_1000.png"
    _save_hlg_png_16bit(p, hlg_sig, master_peak_nits=1000.0)

    meta = parse_png_hdr_metadata(p)
    assert meta.transfer_function == "hlg"
    assert meta.master_peak_nits == 1000.0

    expected_peak = float(np.max(hlg_eotf_nits(hlg_sig, peak_nits=1000.0)))
    _, _, _, _, metrics = process_hdr_image(str(p), eotf="auto", lang="en")
    assert abs(metrics["max_nits"] - expected_peak) < 5.0

def test_hlg_png_output_writes_pq_with_metadata(tmp_path, capsys):
    hlg_sig = np.full((16, 16, 3), 0.5, dtype=np.float64)
    hlg_sig[0:4, 0:4] = 1.0

    src_png = tmp_path / "hlg_in.png"
    out_png = tmp_path / "hlg_out_pq.png"
    _save_hlg_png_16bit(src_png, hlg_sig, master_peak_nits=1000.0)

    process_hdr_image(str(src_png), eotf="hlg", output_png=str(out_png), lang="en")
    out = capsys.readouterr().out

    assert out_png.exists()
    assert "encoding linear luminance to BT.2100 PQ PNG" in out
    meta = parse_png_hdr_metadata(out_png)
    assert meta.transfer_function == "pq"
    assert meta.color_primaries == 9

def test_png_16bit_imagecodecs_failure_warns_and_strict_raises(tmp_path, monkeypatch, capsys):
    nits = np.full((8, 8, 3), 203.0, dtype=np.float64)
    pq = pq_oetf_from_nits(nits)
    src_png = tmp_path / "pq_16bit.png"
    save_hdr_pq_png(src_png, pq, max_cll=203, max_fall=203, master_peak_nits=1000.0, quantize_10bit=False)

    def _boom(_data):
        raise RuntimeError("decode boom")

    monkeypatch.setattr("src.io_hdr.image_loader.imagecodecs.imread", _boom)

    process_hdr_image(str(src_png), eotf="pq", lang="en", strict_hdr=False)
    out = capsys.readouterr().out
    assert "failed to read 16-bit PNG via imagecodecs" in out

    with pytest.raises(RuntimeError, match="decode boom"):
        process_hdr_image(str(src_png), eotf="pq", lang="en", strict_hdr=True)