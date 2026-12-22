"""Geração de RGB Parade HDR em escala logarítmica com referência de branco difuso (203 nits)."""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int):
    for candidate in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _format_nit_tick(value: float) -> str:
    if value >= 1000.0:
        k_val = value / 1000.0
        return f"{k_val:g}k"
    return f"{value:g}"


def _build_tick_values(min_nits: float, max_nits: float, diffuse_white_nits: float) -> list[float]:
    candidates = [
        min_nits,
        10.0,
        50.0,
        100.0,
        diffuse_white_nits,
        500.0,
        1000.0,
        2000.0,
        4000.0,
        10000.0,
        max_nits,
    ]
    ticks: list[float] = []
    for val in candidates:
        if min_nits <= val <= max_nits:
            if not any(abs(val - existing) / max(max_nits, 1.0) < 0.03 for existing in ticks):
                ticks.append(float(val))
    ticks.sort()
    return ticks


def resolve_parade_max_nits(
    linear_nits: np.ndarray,
    requested_max_nits: float = 1000.0,
    auto_scale_above_1000: bool = True,
) -> float:
    """
    Resolve o teto efetivo do RGB Parade.
    Quando auto_scale_above_1000=True, se o sinal contiver picos acima de
    requested_max_nits (ex.: > 1000 nits em capturas de jogos/mastering HDR),
    expande a escala para 10000.0 nits em vez de travar em 1000 nits.
    """
    base_max = float(np.clip(requested_max_nits, 1.0, 10000.0))
    if not auto_scale_above_1000:
        return base_max

    arr = np.asarray(linear_nits, dtype=np.float64)
    if arr.size == 0:
        return base_max

    peak_nits = float(np.max(np.nan_to_num(arr[..., :3], nan=0.0, posinf=10000.0, neginf=0.0)))
    if peak_nits > base_max:
        return 10000.0
    return base_max


def create_rgb_parade(
    linear_nits: np.ndarray,
    max_nits: float = 1000.0,
    diffuse_white_nits: float = 203.0,
    width: int = 1280,
    height: int = 680,
    auto_scale_above_1000: bool = True,
) -> np.ndarray:
    """
    Gera um RGB Parade HDR em escala logarítmica (0..effective_max_nits, até 10000 nits)
    com linha horizontal branca de referência no branco difuso (padrão: 203 nits).
    """
    min_nits = 1.0
    arr = np.maximum(np.asarray(linear_nits, dtype=np.float64), 0.0)
    if arr.ndim != 3 or arr.shape[-1] < 3:
        raise ValueError("linear_nits deve ter formato (H, W, >=3)")
    rgb = arr[..., :3]

    effective_max_nits = resolve_parade_max_nits(
        rgb,
        requested_max_nits=max_nits,
        auto_scale_above_1000=auto_scale_above_1000,
    )

    margin_left = 72
    margin_right = 24
    margin_top = 42
    margin_bottom = 36
    plot_h = max(120, height - margin_top - margin_bottom)
    plot_w_total = max(300, width - margin_left - margin_right)

    gap = 18
    pane_w = max(80, (plot_w_total - 2 * gap) // 3)
    actual_w = margin_left + 3 * pane_w + 2 * gap + margin_right
    extra_right = width - actual_w if width > actual_w else 0

    canvas = np.full((height, width, 3), 14, dtype=np.uint8)
    log_min = math.log10(min_nits)
    log_max = math.log10(max(effective_max_nits, min_nits + 1e-6))
    denom = max(log_max - log_min, 1e-9)

    pane_colors = [
        (235, 65, 65),
        (65, 235, 95),
        (75, 145, 255),
    ]

    src_w = rgb.shape[1]
    eps = 1e-6
    pane_widths: list[int] = []

    for ch in range(3):
        px0 = margin_left + ch * (pane_w + gap)
        cur_pane_w = pane_w + (extra_right if ch == 2 else 0)
        pane_widths.append(cur_pane_w)

        x_idx = np.linspace(0, max(src_w - 1, 0), cur_pane_w).astype(np.int32)
        sampled_ch = rgb[:, x_idx, ch]
        pos_mask = sampled_ch > eps

        log_ch = np.zeros_like(sampled_ch)
        log_ch[pos_mask] = np.log10(np.maximum(sampled_ch[pos_mask], min_nits))
        norm_y = np.clip((log_ch - log_min) / denom, 0.0, 1.0)
        ch_y = np.round((1.0 - norm_y) * (plot_h - 1)).astype(np.int32)

        hist = np.zeros((plot_h, cur_pane_w), dtype=np.float32)
        cols = np.broadcast_to(np.arange(cur_pane_w)[None, :], ch_y.shape)

        ys_valid = ch_y[pos_mask]
        xs_valid = cols[pos_mask]
        if ys_valid.size > 0:
            np.add.at(hist, (ys_valid, xs_valid), 1.0)

        if hist.max() > 0:
            density = np.log1p(hist) / math.log1p(float(hist.max()))
            density = np.power(density, 0.65)
        else:
            density = hist

        r_c, g_c, b_c = pane_colors[ch]
        pane_rgb = np.stack(
            [
                np.clip(density * r_c, 0, 255),
                np.clip(density * g_c, 0, 255),
                np.clip(density * b_c, 0, 255),
            ],
            axis=-1,
        ).astype(np.uint8)
        canvas[margin_top : margin_top + plot_h, px0 : px0 + cur_pane_w] = pane_rgb

    img = Image.fromarray(canvas, mode="RGB")
    draw = ImageDraw.Draw(img)
    font = _load_font(12)
    font_title = _load_font(14)

    labels = ["R (Rec.2020)", "G (Rec.2020)", "B (Rec.2020)"]
    for ch in range(3):
        px0 = margin_left + ch * (pane_w + gap)
        cur_pane_w = pane_widths[ch]
        draw.rectangle([px0, margin_top, px0 + cur_pane_w, margin_top + plot_h], outline=(70, 76, 90))
        draw.text((px0 + 6, margin_top - 22), labels[ch], fill=pane_colors[ch], font=font_title)

    ticks = _build_tick_values(min_nits, effective_max_nits, diffuse_white_nits)
    for t_val in ticks:
        ratio = (math.log10(max(t_val, min_nits)) - log_min) / denom
        y = margin_top + int(round((1.0 - np.clip(ratio, 0.0, 1.0)) * (plot_h - 1)))
        is_ref = abs(t_val - diffuse_white_nits) < 1e-6
        line_color = (255, 255, 255) if is_ref else (45, 50, 60)
        line_w = 2 if is_ref else 1

        for ch in range(3):
            px0 = margin_left + ch * (pane_w + gap)
            cur_pane_w = pane_widths[ch]
            draw.line([(px0, y), (px0 + cur_pane_w, y)], fill=line_color, width=line_w)

        label = _format_nit_tick(t_val)
        text_color = (255, 255, 255) if is_ref else (175, 182, 196)
        draw.text((8, max(margin_top - 6, y - 7)), label, fill=text_color, font=font)

    title = (
        f"HDR RGB Parade (log10, {min_nits:g}-{_format_nit_tick(effective_max_nits)} nits "
        f"| ref: {diffuse_white_nits:g} nits)"
    )
    draw.text((margin_left, height - 24), title, fill=(215, 220, 230), font=font)

    return np.asarray(img)