"""Orquestração do pipeline completo de carga, conversão, análise e exportação HDR."""

from pathlib import Path
import numpy as np
from PIL import Image

from src.analysis.gamut_analysis import analyze_gamut_rec2020
from src.analysis.nit_heatmap import create_nit_heatmap
from src.analysis.overlays import add_gamut_overlay, add_nit_legend
from src.analysis.rgb_parade import create_rgb_parade
from src.core.colorimetry import REC2020_LUMA
from src.core.i18n import get_messages
from src.core.tone_mapping import hdr_to_sdr_rgb8, resolve_sdr_output_path
from src.core.transfer_functions import detect_transfer_function, hlg_eotf_nits, pq_eotf_nits
from src.io_hdr.hdr_png_writer import compute_hdr_metadata_nits, save_hdr_pq_png
from src.io_hdr.image_loader import load_hdr_image


def process_hdr_image(
    input_path: str,
    output_heatmap: str | None = None,
    output_gamut: str | None = None,
    output_parade: str | None = None,
    parade_max_nits: float = 1000.0,
    legend_size: str = "normal",
    lang: str = "pt-br",
    output_png: str | None = None,
    convert_to_sdr: bool = False,
    output_sdr: str | None = None,
    tone_mapping: str = "mobius",
    eotf: str = "auto",
    hlg_peak_nits: float = 1000.0,
):
    msg = get_messages(lang)
    inp = Path(input_path)
    signal, is_jxr, linear_2020_from_jxr = load_hdr_image(inp, lang=lang)

    if is_jxr and linear_2020_from_jxr is not None:
        eotf_resolved = "pq"
        linear_nits = linear_2020_from_jxr
        max_cll, max_fall = compute_hdr_metadata_nits(linear_nits)
        print(msg["hdr_meta"].format(max_cll=max_cll, max_fall=max_fall))

        png_dest = output_png or str(inp.with_name(f"{inp.stem}_bt2100_pq.png"))
        print(msg["export_pq_png"].format(dest=png_dest))
        save_hdr_pq_png(
            png_dest,
            signal,
            max_cll=max_cll,
            max_fall=max_fall,
            master_peak_nits=max(1000.0, float(max_cll)),
            quantize_10bit=True,
        )
    else:
        if eotf == "auto":
            eotf_resolved, confidence = detect_transfer_function(signal)
            print(msg["eotf_detected"].format(eotf=eotf_resolved, confidence=confidence))
        else:
            eotf_resolved = eotf.lower()

        if eotf_resolved == "pq":
            linear_nits = pq_eotf_nits(signal)
        elif eotf_resolved == "hlg":
            linear_nits = hlg_eotf_nits(signal, peak_nits=hlg_peak_nits)
        else:
            raise ValueError(msg["invalid_eotf"].format(eotf=eotf_resolved))

        max_cll, max_fall = compute_hdr_metadata_nits(linear_nits)

        if output_png and eotf_resolved == "pq":
            save_hdr_pq_png(
                output_png,
                signal,
                max_cll=max_cll,
                max_fall=max_fall,
                master_peak_nits=max(1000.0, float(max_cll)),
                quantize_10bit=True,
            )

    sdr_rgb8 = None
    if convert_to_sdr:
        sdr_white = 203.0
        hdr_peak = max(float(max_cll), sdr_white)
        print(
            msg["convert_sdr"].format(
                tone_mapping=tone_mapping,
                sdr_white=sdr_white,
                hdr_peak=hdr_peak,
            )
        )
        sdr_rgb8 = hdr_to_sdr_rgb8(
            linear_nits,
            method=tone_mapping,
            sdr_white_nits=sdr_white,
            hdr_peak_nits=hdr_peak,
        )
        sdr_path = resolve_sdr_output_path(inp, output_sdr)
        sdr_path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(sdr_rgb8, mode="RGB").save(sdr_path, format="PNG", optimize=True)
        print(msg["sdr_saved"].format(path=sdr_path))

    y_nits = np.tensordot(linear_nits, REC2020_LUMA, axes=([-1], [0]))
    max_nits = float(np.max(y_nits))
    avg_nits = float(np.mean(y_nits))

    heatmap_rgb = create_nit_heatmap(linear_nits)
    heatmap_final = add_nit_legend(
        heatmap_rgb, max_nits, avg_nits, eotf_resolved, legend_size=legend_size, lang=lang
    )

    gamut_rgb, gamut_stats, xy_points = analyze_gamut_rec2020(linear_nits, source_signal=signal)
    gamut_final = add_gamut_overlay(
        gamut_rgb, gamut_stats, xy_points=xy_points, legend_size=legend_size, lang=lang
    )

    parade_final = create_rgb_parade(linear_nits, max_nits=parade_max_nits, diffuse_white_nits=203.0)

    heatmap_dest = Path(output_heatmap) if output_heatmap else inp.with_name(f"{inp.stem}_heatmap.png")
    heatmap_dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(heatmap_final).save(heatmap_dest)
    print(msg["heatmap_saved"].format(dest=heatmap_dest))

    gamut_dest = Path(output_gamut) if output_gamut else inp.with_name(f"{inp.stem}_gamut_analysis.png")
    gamut_dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(gamut_final).save(gamut_dest)
    print(msg["gamut_saved"].format(dest=gamut_dest))

    parade_dest = Path(output_parade) if output_parade else inp.with_name(f"{inp.stem}_parade.png")
    parade_dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(parade_final).save(parade_dest)
    print(msg["parade_saved"].format(dest=parade_dest))

    metrics = {
        "max_cll": float(max_cll),
        "max_fall": float(max_fall),
        "max_nits": max_nits,
        "avg_nits": avg_nits,
        **gamut_stats,
    }
    return heatmap_final, gamut_final, parade_final, sdr_rgb8, metrics