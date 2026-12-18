"""Overlays gráficos para legenda de nits e diagrama CIE 1931 no mapa de gamut."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.analysis.nit_heatmap import build_nit_colorbar_rgb
from src.core.colorimetry import CIE_LOCUS_XY, PRIMARIES_REC2020, PRIMARIES_REC709

OVERLAY_TEXTS = {
    "pt-br": {
        "nit_bands": [
            ("0-100: SDR (preto->branco)", (220, 220, 220)),
            ("100-203: Paper White (ciano->azul)", (60, 180, 255)),
            ("203-400: HDR básico (verde)", (80, 235, 110)),
            ("400-600: HDR interm. (amarelo)", (255, 230, 60)),
            ("600-1000: Picos (laranja->verm.)", (255, 95, 45)),
            (">1000: Ultra HDR (rosa/mag./roxo)", (235, 90, 255)),
        ],
        "gamut_title": "CIE Gamut vs Rec.709",
        "in_rec709": "Dentro Rec.709",
        "outside_rec709": "Fora Rec.709",
        "p3_only": "P3-only",
        "rec2020_only": "2020-only",
        "gamut_hint": "Cinza = <=709 | Cor = >709",
    },
    "en": {
        "nit_bands": [
            ("0-100: SDR (black->white)", (220, 220, 220)),
            ("100-203: Diffuse White (cyan->blue)", (60, 180, 255)),
            ("203-400: Base HDR (green)", (80, 235, 110)),
            ("400-600: Mid HDR (yellow)", (255, 230, 60)),
            ("600-1000: Highlights (orange->red)", (255, 95, 45)),
            (">1000: Specular/Ultra (pink/mag./purple)", (235, 90, 255)),
        ],
        "gamut_title": "CIE Gamut vs Rec.709",
        "in_rec709": "Inside Rec.709",
        "outside_rec709": "Outside Rec.709",
        "p3_only": "P3-only",
        "rec2020_only": "Rec.2020-only",
        "gamut_hint": "Gray = <=709 | Color = >709",
    },
}


def _resolve_scale(legend_size: str) -> int:
    key = (legend_size or "normal").lower().strip()
    if key == "normal":
        return 1
    if key == "large":
        return 2
    raise ValueError(f"Tamanho de legenda inválido: {legend_size} (use 'normal' ou 'large')")


def _resolve_lang(lang: str) -> dict:
    key = (lang or "pt-br").lower().strip()
    if key not in OVERLAY_TEXTS:
        raise ValueError(f"Idioma inválido: {lang} (use 'pt-br' ou 'en')")
    return OVERLAY_TEXTS[key]


def _load_font(size: int):
    for candidate in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def add_nit_legend(
    image_rgb: np.ndarray,
    max_nits: float,
    avg_nits: float,
    eotf: str,
    legend_size: str = "normal",
    lang: str = "pt-br",
) -> np.ndarray:
    scale = _resolve_scale(legend_size)
    texts = _resolve_lang(lang)

    base = Image.fromarray(image_rgb).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_title = _load_font(14 * scale)
    font_small = _load_font(11 * scale)

    w, h = base.size
    margin = 10 * scale
    box_w = min(440 * scale, max(240 * scale, w - 2 * margin))
    box_h = 212 * scale
    x0 = margin
    y0 = max(margin, h - box_h - margin)

    draw.rounded_rectangle(
        [x0, y0, x0 + box_w, y0 + box_h],
        radius=6 * scale,
        fill=(10, 12, 16, 210),
        outline=(90, 96, 110, 220),
        width=max(1, scale),
    )

    metrics = [
        f"Peak Luminance: {max_nits:.1f} nits",
        f"Avg Luminance:  {avg_nits:.1f} nits",
        f"Transfer (EOTF): {eotf.upper()}",
    ]
    for i, line in enumerate(metrics):
        draw.text(
            (x0 + 12 * scale, y0 + (8 + i * 18) * scale),
            line,
            fill=(245, 247, 250, 255),
            font=font_title,
        )

    bar_x0 = x0 + 12 * scale
    bar_w = box_w - 24 * scale
    bar_y0 = y0 + 70 * scale
    bar_h = 18 * scale
    bar_img = Image.fromarray(build_nit_colorbar_rgb(bar_w, bar_h), mode="RGB").convert("RGBA")
    overlay.alpha_composite(bar_img, (bar_x0, bar_y0))
    draw.rectangle(
        [bar_x0, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h],
        outline=(210, 215, 225, 220),
        width=max(1, scale),
    )

    ticks = ["0", "100", "203", "400", "600", "1k", "10k"]
    n_bands = 6
    for i, label in enumerate(ticks):
        tx = bar_x0 + int(round((i / n_bands) * bar_w))
        draw.line(
            [(tx, bar_y0 + bar_h), (tx, bar_y0 + bar_h + 4 * scale)],
            fill=(220, 220, 220, 255),
            width=max(1, scale),
        )
        offset = 0 if i == 0 else (-18 * scale if i == n_bands else -8 * scale)
        draw.text(
            (max(x0 + 4 * scale, tx + offset), bar_y0 + bar_h + 5 * scale),
            label,
            fill=(200, 205, 215, 255),
            font=font_small,
        )

    bands_desc = texts["nit_bands"]
    list_y0 = bar_y0 + bar_h + 22 * scale
    col_w = bar_w // 2
    for idx, (desc, swatch) in enumerate(bands_desc):
        col = idx % 2
        row = idx // 2
        cx = bar_x0 + col * col_w
        cy = list_y0 + row * 18 * scale
        draw.rectangle([cx, cy + 3 * scale, cx + 10 * scale, cy + 13 * scale], fill=(*swatch, 255))
        draw.text((cx + 14 * scale, cy), desc, fill=(235, 238, 244, 255), font=font_small)

    return np.asarray(Image.alpha_composite(base, overlay).convert("RGB"))


def _xy_to_plot_px(xy, px0: int, py0: int, size: int):
    x, y = xy
    u = np.clip(x / 0.85, 0.0, 1.0)
    v = np.clip(y / 0.90, 0.0, 1.0)
    return (px0 + u * size, py0 + (1.0 - v) * size)


def add_gamut_overlay(
    image_rgb: np.ndarray,
    stats: dict[str, float],
    xy_points: np.ndarray | None = None,
    legend_size: str = "normal",
    lang: str = "pt-br",
) -> np.ndarray:
    scale = _resolve_scale(legend_size)
    texts = _resolve_lang(lang)

    base = Image.fromarray(image_rgb).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = _load_font(12 * scale)

    w, h = base.size
    margin = 10 * scale
    box_w = min(430 * scale, max(260 * scale, w - 2 * margin))
    box_h = 178 * scale
    x0 = margin
    y0 = max(margin, h - box_h - margin)

    draw.rounded_rectangle(
        [x0, y0, x0 + box_w, y0 + box_h],
        radius=6 * scale,
        fill=(10, 12, 16, 215),
        outline=(95, 102, 118, 220),
        width=max(1, scale),
    )

    plot_size = 152 * scale
    px0 = x0 + 10 * scale
    py0 = y0 + 13 * scale
    draw.rectangle(
        [px0, py0, px0 + plot_size, py0 + plot_size],
        fill=(18, 20, 26, 240),
        outline=(70, 76, 90, 220),
        width=max(1, scale),
    )

    line_w = max(1, scale)
    locus_pts = [_xy_to_plot_px(pt, px0, py0, plot_size) for pt in CIE_LOCUS_XY]
    draw.polygon(locus_pts, outline=(190, 195, 205, 200))
    draw.line(locus_pts + [locus_pts[0]], fill=(190, 195, 205, 200), width=line_w)

    rec2020_pts = [_xy_to_plot_px(pt, px0, py0, plot_size) for pt in PRIMARIES_REC2020]
    draw.line(rec2020_pts + [rec2020_pts[0]], fill=(145, 150, 165, 220), width=line_w)

    rec709_pts = [_xy_to_plot_px(pt, px0, py0, plot_size) for pt in PRIMARIES_REC709]
    draw.line(rec709_pts + [rec709_pts[0]], fill=(245, 215, 70, 240), width=line_w)

    if xy_points is not None and xy_points.size > 0:
        px = np.clip(np.round((xy_points[:, 0] / 0.85) * (plot_size - 1)), 0, plot_size - 1).astype(np.int32)
        py = np.clip(np.round((1.0 - np.clip(xy_points[:, 1] / 0.90, 0.0, 1.0)) * (plot_size - 1)), 0, plot_size - 1).astype(np.int32)
        plot_arr = np.asarray(overlay).copy()
        for dy in range(scale):
            for dx in range(scale):
                xx = np.clip(px0 + px + dx, 0, w - 1)
                yy = np.clip(py0 + py + dy, 0, h - 1)
                plot_arr[yy, xx] = [255, 110, 190, 235]
        overlay = Image.fromarray(plot_arr, mode="RGBA")
        draw = ImageDraw.Draw(overlay)

    tx0 = px0 + plot_size + 14 * scale
    lines = [
        (texts["gamut_title"], (245, 247, 250, 255)),
        (f"{texts['in_rec709']}:  {stats['in_rec709_pct']:.2f}%", (215, 215, 220, 255)),
        (f"{texts['outside_rec709']}: {stats['outside_rec709_pct']:.2f}%", (255, 145, 195, 255)),
        (f"{texts['p3_only']}:         {stats['p3_only_pct']:.2f}%", (130, 220, 255, 255)),
        (f"{texts['rec2020_only']}:   {stats['rec2020_only_pct']:.2f}%", (255, 90, 180, 255)),
        (texts["gamut_hint"], (190, 196, 208, 255)),
    ]
    for i, (text, color) in enumerate(lines):
        draw.text((tx0, y0 + (16 + i * 24) * scale), text, fill=color, font=font)

    return np.asarray(Image.alpha_composite(base, overlay).convert("RGB"))