"""Testes de faixas customizadas (.ini), RGB Parade e overlays (escala/i18n)."""

import numpy as np

from src.analysis.nit_heatmap import (
    DEFAULT_BANDS,
    build_nit_colorbar_rgb,
    load_heatmap_bands,
    nit_to_rgb,
)
from src.analysis.overlays import add_gamut_overlay, add_nit_legend
from src.analysis.rgb_parade import create_rgb_parade, resolve_parade_max_nits


def test_default_bands_and_custom_ini(tmp_path):
    assert len(load_heatmap_bands(config_path=None)) == 6

    custom_ini = tmp_path / "custom_bands.ini"
    custom_ini.write_text(
        """[heatmap]
band_count = 6

[band_1]
min_nits = 0
max_nits = 180
label_pt = Baixo
label_en = Low
tick_label = 0
color_start = 0, 0, 0
color_end = #404040
mode = linear

[band_2]
min_nits = 180
max_nits = 220
label_pt = Paper White
label_en = Paper White
tick_label = 180
color_start = 0, 255, 255
color_end = 0, 255, 255
mode = linear

[band_3]
min_nits = 220
max_nits = 380
label_pt = Medio
label_en = Mid
tick_label = 220
color_start = 0, 128, 0
color_end = 0, 255, 0
mode = linear

[band_4]
min_nits = 380
max_nits = 460
label_pt = Dolby Solar
label_en = Dolby White
tick_label = 380
color_start = 255, 255, 0
color_end = 255, 255, 0
mode = linear

[band_5]
min_nits = 460
max_nits = 1000
label_pt = Picos
label_en = Highlights
tick_label = 460
color_start = 255, 100, 0
color_end = 255, 0, 0
mode = linear

[band_6]
min_nits = 1000
max_nits = 10000
label_pt = Ultra
label_en = Ultra
tick_label = 1k
color_start = 255, 0, 255
color_end = 128, 0, 255
mode = log10
""",
        encoding="utf-8",
    )

    bands = load_heatmap_bands(custom_ini)
    assert len(bands) == 6
    assert bands[1].min_nits == 180.0 and bands[1].max_nits == 220.0
    assert bands[3].label_en == "Dolby White"

    # Testa limitação por band_count override
    limited = load_heatmap_bands(custom_ini, band_count=2)
    assert len(limited) == 2

    # Testa mapeamento exato de cores nas faixas fixas
    samples = np.array([200.0, 420.0], dtype=np.float64)
    rgb = nit_to_rgb(samples, bands=bands)
    assert tuple(rgb[0]) == (0, 255, 255)
    assert tuple(rgb[1]) == (255, 255, 0)

    bar = build_nit_colorbar_rgb(300, 20, bands=bands)
    assert bar.shape == (20, 300, 3)


def test_rgb_parade_dimensions_and_203_line():
    linear = np.full((32, 64, 3), 100.0, dtype=np.float64)
    parade = create_rgb_parade(linear, max_nits=1000.0, diffuse_white_nits=203.0)
    assert parade.shape == (680, 1280, 3)
    assert parade.dtype == np.uint8
    # Verifica presença de linha horizontal branca pura (255, 255, 255) referente aos 203 nits
    white_rows = np.sum(np.all(parade == [255, 255, 255], axis=-1), axis=1)
    assert np.max(white_rows) > 1000


def test_overlays_sizes_and_languages():
    img = np.zeros((1080, 1920, 3), dtype=np.uint8)
    for size in ("normal", "large"):
        for lang in ("pt-br", "en"):
            hm = add_nit_legend(img, 850.0, 45.0, "pq", legend_size=size, lang=lang, bands=DEFAULT_BANDS)
            assert hm.shape == img.shape
            gm = add_gamut_overlay(
                img,
                {"in_rec709_pct": 90.0, "outside_rec709_pct": 10.0, "p3_only_pct": 8.0, "rec2020_only_pct": 2.0},
                xy_points=np.array([[0.3127, 0.3290], [0.68, 0.32]]),
                legend_size=size,
                lang=lang,
            )
            assert gm.shape == img.shape

def test_rgb_parade_supports_up_to_10000_nits():
    linear = np.full((16, 32, 3), 203.0, dtype=np.float64)
    linear[0:4, 0:4] = 4000.0
    parade = create_rgb_parade(linear, max_nits=10000.0, diffuse_white_nits=203.0)
    assert parade.shape == (680, 1280, 3)
    assert parade.dtype == np.uint8



def test_rgb_parade_auto_scales_to_10000_above_1000():
    linear_low = np.full((8, 8, 3), 850.0, dtype=np.float64)
    assert resolve_parade_max_nits(linear_low, requested_max_nits=1000.0) == 1000.0

    linear_high = np.full((8, 8, 3), 1500.0, dtype=np.float64)
    assert resolve_parade_max_nits(linear_high, requested_max_nits=1000.0) == 10000.0
    assert resolve_parade_max_nits(linear_high, requested_max_nits=1000.0, auto_scale_above_1000=False) == 1000.0