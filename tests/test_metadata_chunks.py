"""Testes de integridade e ordem dos chunks PNG 3rd Edition (cICP, mDCV, cLLI) e parser."""

import struct
import zlib
import numpy as np

from src.io_hdr.hdr_png_writer import compute_hdr_metadata_nits, save_hdr_pq_png
from src.io_hdr.image_loader import parse_png_hdr_metadata


def _read_all_chunks(png_path):
    data = open(png_path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "Assinatura PNG inválida"
    pos = 8
    chunks = {}
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        crc_stored = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]
        crc_calc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        assert crc_stored == crc_calc, f"CRC inválido no chunk {ctype!r}"
        chunks[ctype] = payload
        pos += 12 + length
        if ctype == b"IEND":
            break
    return chunks


def test_mdcv_primaries_order_rgb_and_crc(tmp_path):
    out = tmp_path / "hdr_test.png"
    dummy = np.zeros((8, 8, 3), dtype=np.float64)
    save_hdr_pq_png(out, dummy, max_cll=850, max_fall=120, master_peak_nits=1000.0)

    chunks = _read_all_chunks(out)
    assert b"cICP" in chunks
    assert b"mDCV" in chunks
    assert b"cLLI" in chunks

    # cICP: Rec.2020 (9), PQ (16), Identity (0), Full Range (1)
    cp, tc, mc, fr = struct.unpack(">BBBB", chunks[b"cICP"])
    assert (cp, tc, mc, fr) == (9, 16, 0, 1)

    # mDCV: ordem R, G, B (maior coordenada x primeiro), depois D65
    mdcv_vals = struct.unpack(">HHHHHHHHII", chunks[b"mDCV"])
    coords = [(mdcv_vals[i] / 50000.0, mdcv_vals[i + 1] / 50000.0) for i in range(0, 8, 2)]
    r, g, b, w = coords
    assert r[0] > g[0] > b[0]
    assert abs(r[0] - 0.708) < 1e-3 and abs(r[1] - 0.292) < 1e-3
    assert abs(g[0] - 0.170) < 1e-3 and abs(g[1] - 0.797) < 1e-3
    assert abs(b[0] - 0.131) < 1e-3 and abs(b[1] - 0.046) < 1e-3
    assert abs(w[0] - 0.3127) < 1e-3 and abs(w[1] - 0.3290) < 1e-3
    assert mdcv_vals[8] / 10000.0 == 1000.0
    assert mdcv_vals[9] / 10000.0 == 0.0001

    # cLLI
    max_cll_raw, max_fall_raw = struct.unpack(">II", chunks[b"cLLI"])
    assert max_cll_raw / 10000.0 == 850.0
    assert max_fall_raw / 10000.0 == 120.0

    # Round-trip no parser
    meta = parse_png_hdr_metadata(out)
    assert meta.bit_depth == 16
    assert meta.color_primaries == 9
    assert meta.transfer_function == "pq"
    assert meta.master_peak_nits == 1000.0


def test_compute_hdr_metadata_nits():
    linear = np.full((4, 4, 3), 100.0, dtype=np.float64)
    linear[0, 0] = [1000.0, 200.0, 50.0]
    max_cll, max_fall = compute_hdr_metadata_nits(linear)
    assert max_cll == 1000
    assert max_fall == int(round((15 * 100.0 + 1000.0) / 16.0))