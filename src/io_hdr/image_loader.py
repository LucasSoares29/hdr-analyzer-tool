"""Carga de imagens HDR (PNG 16-bit e JXR scRGB linear -> BT.2100 PQ)."""

from dataclasses import dataclass
from pathlib import Path
import struct
import numpy as np
from PIL import Image

from src.core.colorimetry import MAT_709_TO_2020
from src.core.i18n import get_messages
from src.core.transfer_functions import pq_oetf_from_nits

try:
    import cv2  # type: ignore
except ImportError:
    cv2 = None

try:
    import imagecodecs  # type: ignore
except ImportError:
    imagecodecs = None


@dataclass(frozen=True)
class PngHdrMetadata:
    color_primaries: int | None = None
    transfer_function: str | None = None
    master_peak_nits: float | None = None
    bit_depth: int = 8


def parse_png_hdr_metadata(path: Path) -> PngHdrMetadata:
    """Lê chunks IHDR (bit_depth), cICP e mDCV de um PNG quando presentes."""
    primaries = None
    transfer = None
    master_peak = None
    bit_depth = 8

    with open(path, "rb") as f:
        sig = f.read(8)
        if sig != b"\x89PNG\r\n\x1a\n":
            return PngHdrMetadata()

        while True:
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            length, chunk_type = struct.unpack(">I4s", hdr)
            data = f.read(length)
            f.read(4)  # CRC

            if chunk_type == b"IHDR" and len(data) >= 9:
                bit_depth = int(data[8])
            elif chunk_type == b"cICP" and len(data) >= 4:
                cp, tc, _mc, _fr = struct.unpack(">BBBB", data[:4])
                primaries = cp
                if tc == 16:
                    transfer = "pq"
                elif tc == 18:
                    transfer = "hlg"
            elif chunk_type == b"mDCV" and len(data) >= 24:
                max_disp = struct.unpack(">I", data[16:20])[0]
                if max_disp > 0:
                    master_peak = max_disp / 10000.0

            if chunk_type == b"IEND":
                break

    return PngHdrMetadata(
        color_primaries=primaries,
        transfer_function=transfer,
        master_peak_nits=master_peak,
        bit_depth=bit_depth,
    )


def load_jxr_scrgb(path: Path, lang: str = "pt-br") -> np.ndarray:
    """Decodifica arquivo .jxr preservando float linear scRGB (1.0 = 80 nits)."""
    msg = get_messages(lang)
    arr = None
    if imagecodecs is not None:
        arr = np.asarray(imagecodecs.jpegxr_decode(path.read_bytes()))
    elif cv2 is not None:
        arr = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if arr is not None and arr.ndim == 3 and arr.shape[-1] >= 3:
            arr = arr[..., :3][..., ::-1]

    if arr is None:
        raise RuntimeError(msg["jxr_missing_decoder"])

    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=-1)
    elif arr.shape[-1] >= 4:
        arr = arr[..., :3]

    if np.issubdtype(arr.dtype, np.integer):
        max_int = float(np.iinfo(arr.dtype).max)
        return arr.astype(np.float64) / max_int

    return arr.astype(np.float64)


def _load_png_preserving_bit_depth(
    path: Path,
    bit_depth: int = 8,
    lang: str = "pt-br",
    strict_hdr: bool = False,
) -> np.ndarray:
    """Carrega PNG preservando 16-bit via imagecodecs; expõe falha/aviso em vez de degradar em silêncio."""
    msg = get_messages(lang)
    raw_bytes = path.read_bytes()

    if imagecodecs is not None:
        try:
            arr = np.asarray(imagecodecs.imread(raw_bytes))
            if arr.ndim == 2:
                arr = np.repeat(arr[..., None], 3, axis=-1)
            elif arr.shape[-1] >= 4:
                arr = arr[..., :3]

            if np.issubdtype(arr.dtype, np.integer):
                scale = float(np.iinfo(arr.dtype).max)
                return arr.astype(np.float64) / scale
            return np.clip(arr.astype(np.float64), 0.0, 1.0)
        except Exception as exc:
            if bit_depth > 8:
                if strict_hdr:
                    raise RuntimeError(msg["png_16bit_fallback_warn"].format(err=exc)) from exc
                print(msg["png_16bit_fallback_warn"].format(err=exc))
    elif bit_depth > 8:
        if strict_hdr:
            raise RuntimeError(msg["png_16bit_missing_imagecodecs"])
        print(msg["png_16bit_missing_imagecodecs"])

    with Image.open(path) as img:
        if img.mode == "I;16":
            arr = np.asarray(img, dtype=np.float64) / 65535.0
            return np.repeat(arr[..., None], 3, axis=-1)

        raw = np.asarray(img)
        if raw.ndim == 3 and raw.shape[-1] >= 3 and raw.dtype == np.uint16:
            return raw[..., :3].astype(np.float64) / 65535.0

        rgb = img.convert("RGB")
        arr = np.asarray(rgb)
        if arr.dtype == np.uint16:
            return arr.astype(np.float64) / 65535.0
        return arr.astype(np.float64) / 255.0


def load_hdr_image(
    path: str | Path,
    lang: str = "pt-br",
    strict_hdr: bool = False,
) -> tuple[np.ndarray, bool, np.ndarray | None, PngHdrMetadata | None]:
    """
    Retorna (signal_01, is_jxr, linear_2020_nits_or_none, png_metadata_or_none).
    Para .jxr, converte scRGB linear estendido (Rec.709, 1.0 = 80 nits) para
    Rec.2020 nits SEM cortar componentes negativos antes da matriz de primárias.
    """
    msg = get_messages(lang)
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(msg["file_not_found"].format(path=p))

    ext = p.suffix.lower()

    if ext == ".png":
        meta = parse_png_hdr_metadata(p)
        signal = _load_png_preserving_bit_depth(
            p,
            bit_depth=meta.bit_depth,
            lang=lang,
            strict_hdr=strict_hdr,
        )
        return signal, False, None, meta

    if ext == ".jxr":
        print(msg["jxr_detect"])
        scrgb = load_jxr_scrgb(p, lang=lang)

        # Preserva valores negativos de scRGB durante a mudança de primárias
        scrgb_nits_709 = scrgb.astype(np.float64) * 80.0
        linear_2020_nits = np.tensordot(scrgb_nits_709, MAT_709_TO_2020, axes=([-1], [1]))
        linear_2020_nits = np.maximum(linear_2020_nits, 0.0)

        pq_signal = pq_oetf_from_nits(linear_2020_nits)
        return pq_signal, True, linear_2020_nits, None

    raise ValueError(msg["unsupported_format"].format(ext=ext))