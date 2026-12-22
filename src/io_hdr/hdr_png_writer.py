"""Cálculo de metadados MaxCLL/MaxFALL e escritor PNG 16-bit com chunks cICP, mDCV e cLLI."""

from pathlib import Path
import struct
import zlib
import numpy as np

from src.core.colorimetry import D65_WHITE, PRIMARIES_REC2020


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def save_hdr_pq_png(
    output_path: str | Path,
    pq_signal_01: np.ndarray,
    max_cll: int,
    max_fall: int,
    master_peak_nits: float = 1000.0,
    quantize_10bit: bool = True,
) -> None:
    """
    Salva imagem BT.2100 PQ em PNG 16-bit RGB (com opção de quantização limpa em 10-bit
    dentro do container 16-bit, para importação no DaVinci Resolve) e injeta os chunks
    PNG 3rd Edition: cICP, mDCV e cLLI.
    """
    h, w, _ = pq_signal_01.shape

    if quantize_10bit:
        q10 = np.round(np.clip(pq_signal_01, 0.0, 1.0) * 1023.0).astype(np.uint16)
        rgb16 = ((q10 << 6) | (q10 >> 4)).astype(">u2")
    else:
        rgb16 = np.round(np.clip(pq_signal_01, 0.0, 1.0) * 65535.0).astype(">u2")

    filter_col = np.zeros((h, 1), dtype=np.uint8)
    raw_rows = np.hstack([filter_col, rgb16.view(np.uint8).reshape(h, w * 6)])
    idat = zlib.compress(raw_rows.tobytes(), level=6)

    ihdr = struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)
    cicp = struct.pack(">BBBB", 9, 16, 0, 1)
    clli = struct.pack(">II", int(round(max_cll * 10000)), int(round(max_fall * 10000)))

    def _c(val: float) -> int:
        return int(round(val * 50000.0))

    # PNG 3rd Edition (mDCV): ordem R, G, B (maior coordenada x primeiro), depois D65
    rx, ry = PRIMARIES_REC2020[0]
    gx, gy = PRIMARIES_REC2020[1]
    bx, by = PRIMARIES_REC2020[2]
    wx, wy = D65_WHITE
    max_disp = int(round(max(master_peak_nits, float(max_cll)) * 10000.0))
    min_disp = 1

    mdcv = struct.pack(
        ">HHHHHHHHII",
        _c(rx), _c(ry),
        _c(gx), _c(gy),
        _c(bx), _c(by),
        _c(wx), _c(wy),
        max_disp,
        min_disp,
    )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_png_chunk(b"IHDR", ihdr))
        f.write(_png_chunk(b"cICP", cicp))
        f.write(_png_chunk(b"mDCV", mdcv))
        f.write(_png_chunk(b"cLLI", clli))
        f.write(_png_chunk(b"IDAT", idat))
        f.write(_png_chunk(b"IEND", b""))


def compute_hdr_metadata_nits(linear_2020_nits: np.ndarray) -> tuple[int, int]:
    """
    Calcula MaxCLL e MaxFALL em nits sobre RGB linear Rec.2020,
    seguindo o mesmo critério do jxr_to_png / CTA-861.3.
    """
    max_rgb = np.max(np.maximum(linear_2020_nits, 0.0), axis=-1)
    max_cll = int(np.round(float(np.max(max_rgb))))
    max_fall = int(np.round(float(np.mean(max_rgb))))
    return max_cll, max_fall