"""Geração vetorizada de RGB Parade HDR em escala logarítmica de nits."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int):
    for candidate in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _nits_to_y_norm(nits: np.ndarray | float, max_nits: float) -> np.ndarray:
    """
    Mapeia luminância em nits para coordenada vertical normalizada [0, 1]
    em escala log10 (0 -> 0.0, max_nits -> 1.0), similar ao escopo da imagem de referência.
    """
    max_n = min(max(float(max_nits), 1.0), 1000.0)
    log_min = np.log10(0.1)  # 0.1 nit como piso da escala logarítmica
    log_max = np.log10(max_n)
    val = np.maximum(nits, 0.0)
    y = (np.log10(np.maximum(val, 0.1)) - log_min) / max(log_max - log_min, 1e-9)
    return np.clip(y, 0.0, 1.0)


def create_rgb_parade(
    linear_nits: np.ndarray,
    max_nits: float = 1000.0,
    diffuse_white_nits: float = 203.0,
    canvas_width: int = 1280,
    canvas_height: int = 680,
) -> np.ndarray:
    """
    Renderiza um RGB Parade HDR em PNG RGB uint8:
      - Escala logarítmica de nits configurável até 1000 nits (padrão: 1000)
      - Três seções lado a lado (R, G, B) com acúmulo de densidade
      - Grades horizontais amarelas nas décadas (0, 1, 10, 100, 1000)
      - Linha horizontal branca contínua em 203 nits (diffuse white)
    """
    max_nits = min(max(float(max_nits), 1.0), 1000.0)

    margin_left = 72
    margin_right = 20
    margin_top = 46
    margin_bottom = 32

    plot_w = max(300, canvas_width - margin_left - margin_right)
    plot_h = max(200, canvas_height - margin_top - margin_bottom)
    panel_w = plot_w // 3
    plot_w = panel_w * 3

    img = Image.new("RGB", (canvas_width, canvas_height), (0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Barra de título superior discreta
    draw.rectangle([0, 0, canvas_width, 32], fill=(42, 42, 46))
    font_title = _load_font(15)
    font_label = _load_font(13)
    title = "Parade"
    tb = draw.textbbox((0, 0), title, font=font_title)
    draw.text(((canvas_width - (tb[2] - tb[0])) // 2, 7), title, fill=(240, 240, 245), font=font_title)

    # Acúmulo de densidade por canal (R, G, B)
    h, w, _ = linear_nits.shape
    x_bins = np.clip((np.arange(w) * panel_w) // max(w, 1), 0, panel_w - 1)
    x_grid = np.broadcast_to(x_bins[None, :], (h, w)).ravel()

    parade_canvas = np.zeros((plot_h, plot_w, 3), dtype=np.float64)

    for ch_idx in range(3):
        ch_nits = linear_nits[..., ch_idx]
        y_norm = _nits_to_y_norm(ch_nits, max_nits=max_nits)
        y_idx = np.clip(np.round((1.0 - y_norm) * (plot_h - 1)).astype(np.int32), 0, plot_h - 1).ravel()

        hist = np.zeros((plot_h, panel_w), dtype=np.float64)
        np.add.at(hist, (y_idx, x_grid), 1.0)

        # Compressão logarítmica para destacar contornos e picos sem saturar rapidamente
        gain = np.log1p(hist)
        norm = gain / max(float(np.percentile(gain[gain > 0], 99.5)) if np.any(gain > 0) else 1.0, 1e-6)
        intensity = np.clip(norm, 0.0, 1.0)

        x0 = ch_idx * panel_w
        x1 = x0 + panel_w
        parade_canvas[:, x0:x1, ch_idx] = np.maximum(parade_canvas[:, x0:x1, ch_idx], intensity)
        # Leve brilho branco nos pontos de maior densidade (efeito de fósforo/escopo)
        hot = np.clip((intensity - 0.65) / 0.35, 0.0, 1.0) * 0.55
        for c in range(3):
            if c != ch_idx:
                parade_canvas[:, x0:x1, c] = np.maximum(parade_canvas[:, x0:x1, c], hot)

    parade_u8 = np.round(np.clip(parade_canvas, 0.0, 1.0) * 255.0).astype(np.uint8)
    img.paste(Image.fromarray(parade_u8, mode="RGB"), (margin_left, margin_top))

    # Ticks menores logarítmicos à esquerda
    px0 = margin_left
    px1 = margin_left + plot_w
    for base in (0.1, 1.0, 10.0, 100.0):
        for mult in range(2, 10):
            val = base * mult
            if val >= max_nits:
                break
            y_n = float(_nits_to_y_norm(val, max_nits=max_nits))
            py = margin_top + int(round((1.0 - y_n) * (plot_h - 1)))
            draw.line([(px0, py), (px0 + 10, py)], fill=(195, 165, 85), width=1)

    # Linhas principais horizontais (amarelas)
    major_ticks = [0.0, 1.0, 10.0, 100.0, 1000.0]
    for val in major_ticks:
        if val > max_nits + 1e-6:
            continue
        y_n = float(_nits_to_y_norm(val, max_nits=max_nits))
        py = margin_top + int(round((1.0 - y_n) * (plot_h - 1)))
        draw.line([(px0, py), (px1, py)], fill=(215, 180, 70), width=1)
        label = "0" if val == 0 else (f"{int(val)}" if val >= 1 else f"{val:.1f}")
        tb = draw.textbbox((0, 0), label, font=font_label)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        draw.text((px0 - tw - 10, py - th // 2 - 1), label, fill=(245, 225, 150), font=font_label)

    # Se max_nits customizado (< 1000), marca o topo também
    if max_nits < 999.9:
        py_top = margin_top
        draw.line([(px0, py_top), (px1, py_top)], fill=(215, 180, 70), width=1)
        label = f"{int(round(max_nits))}"
        tb = draw.textbbox((0, 0), label, font=font_label)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        draw.text((px0 - tw - 10, py_top - th // 2 - 1), label, fill=(245, 225, 150), font=font_label)

    # Linha horizontal branca no 203 nits (diffuse white)
    if diffuse_white_nits <= max_nits:
        y_dw = float(_nits_to_y_norm(diffuse_white_nits, max_nits=max_nits))
        py_dw = margin_top + int(round((1.0 - y_dw) * (plot_h - 1)))
        draw.line([(px0, py_dw), (px1, py_dw)], fill=(255, 255, 255), width=2)
        dw_label = "203"
        tb = draw.textbbox((0, 0), dw_label, font=font_label)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        draw.text((px0 - tw - 10, py_dw - th // 2 - 1), dw_label, fill=(255, 255, 255), font=font_label)

    # Divisórias verticais e ticks inferiores entre R | G | B
    py_bot = margin_top + plot_h - 1
    for i in range(4):
        vx = px0 + i * panel_w
        if i in (1, 2):
            draw.line([(vx, margin_top), (vx, py_bot)], fill=(90, 90, 95), width=1)
        draw.line([(vx, py_bot), (vx, py_bot + 8)], fill=(215, 180, 70), width=1)

    return np.asarray(img)