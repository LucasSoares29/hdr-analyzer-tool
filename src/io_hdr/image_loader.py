"""Carga de imagens HDR (PNG 16-bit e JXR scRGB linear -> BT.2100 PQ)."""

from pathlib import Path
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


def _load_png_preserving_bit_depth(path: Path) -> np.ndarray:
    """Carrega PNG preservando 16-bit quando possível (evitando truncamento do PIL.convert)."""
    if imagecodecs is not None:
        try:
            arr = np.asarray(imagecodecs.imread(path.read_bytes()))
            if arr.ndim == 2:
                arr = np.repeat(arr[..., None], 3, axis=-1)
            elif arr.shape[-1] >= 4:
                arr = arr[..., :3]

            if np.issubdtype(arr.dtype, np.integer):
                scale = float(np.iinfo(arr.dtype).max)
                return arr.astype(np.float64) / scale
            return np.clip(arr.astype(np.float64), 0.0, 1.0)
        except Exception:
            pass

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
) -> tuple[np.ndarray, bool, np.ndarray | None]:
    """
    Retorna (signal_01, is_jxr, linear_2020_nits_or_none).
    Para .jxr, converte scRGB linear estendido (Rec.709, 1.0 = 80 nits) para
    Rec.2020 nits SEM cortar componentes negativos antes da matriz de primárias.
    """
    msg = get_messages(lang)
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(msg["file_not_found"].format(path=p))

    ext = p.suffix.lower()

    if ext == ".png":
        signal = _load_png_preserving_bit_depth(p)
        return signal, False, None

    if ext == ".jxr":
        print(msg["jxr_detect"])
        scrgb = load_jxr_scrgb(p, lang=lang)

        # Preserva valores negativos de scRGB durante a mudança de primárias
        scrgb_nits_709 = scrgb.astype(np.float64) * 80.0
        linear_2020_nits = np.tensordot(scrgb_nits_709, MAT_709_TO_2020, axes=([-1], [1]))
        linear_2020_nits = np.maximum(linear_2020_nits, 0.0)

        pq_signal = pq_oetf_from_nits(linear_2020_nits)
        return pq_signal, True, linear_2020_nits

    raise ValueError(msg["unsupported_format"].format(ext=ext))