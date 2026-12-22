#!/usr/bin/env python3
"""CLI de entrada para o analisador HDR modularizado."""

import argparse
from pathlib import Path
import sys

# Garante que os imports relativos a `src` funcionem ao rodar de qualquer diretório
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.core.i18n import get_messages  # noqa: E402
from src.pipeline import process_hdr_image  # noqa: E402


def main():
    pre_parser = argparse.ArgumentParser(add_help=False)
    pre_parser.add_argument("--lang", choices=["pt-br", "en"], default="pt-br")
    pre_args, _ = pre_parser.parse_known_args()
    msg = get_messages(pre_args.lang)

    parser = argparse.ArgumentParser(description=msg["cli_desc"])
    parser.add_argument("input_file", help=msg["help_input_file"])
    parser.add_argument("--eotf", choices=["auto", "pq", "hlg"], default="auto", help=msg["help_eotf"])
    parser.add_argument("--hlg-peak-nits", type=float, default=1000.0, help=msg["help_hlg_peak"])
    parser.add_argument("--strict-hdr", action="store_true", help=msg["help_strict_hdr"])
    parser.add_argument("--png-output", help=msg["help_png_output"])
    parser.add_argument("--convert-to-sdr", action="store_true", help=msg["help_convert_to_sdr"])
    parser.add_argument(
        "--tone-mapping",
        choices=["mobius", "hable", "reinhard", "clip"],
        default="mobius",
        help=msg["help_tone_mapping"],
    )
    parser.add_argument("--sdr-output", help=msg["help_sdr_output"])
    parser.add_argument("--heatmap-output", help=msg["help_heatmap_output"])
    parser.add_argument(
        "--heatmap-config",
        default=str(ROOT_DIR / "heatmap_bands.ini"),
        help=msg["help_heatmap_config"],
    )
    parser.add_argument("--heatmap-bands", type=int, default=None, help=msg["help_heatmap_bands"])
    parser.add_argument("--gamut-output", help=msg["help_gamut_output"])
    parser.add_argument("--parade-output", help=msg["help_parade_output"])
    parser.add_argument(
        "--parade-max-nits",
        type=float,
        default=1000.0,
        help=msg["help_parade_max_nits"],
    )
    parser.add_argument(
        "--legend-size",
        choices=["normal", "large"],
        default="normal",
        help=msg["help_legend_size"],
    )
    parser.add_argument(
        "--lang",
        choices=["pt-br", "en"],
        default="pt-br",
        help=msg["help_lang"],
    )
    args = parser.parse_args()
    msg = get_messages(args.lang)

    if args.parade_max_nits <= 0 or args.parade_max_nits > 10000.0:
        parser.error(msg["parade_range_error"])

    if args.heatmap_bands is not None and args.heatmap_bands < 1:
        parser.error(msg["heatmap_bands_error"])

    try:
        _, _, _, _, metrics = process_hdr_image(
            input_path=args.input_file,
            output_heatmap=args.heatmap_output,
            heatmap_config=args.heatmap_config,
            heatmap_bands=args.heatmap_bands,
            output_gamut=args.gamut_output,
            output_parade=args.parade_output,
            parade_max_nits=args.parade_max_nits,
            legend_size=args.legend_size,
            lang=args.lang,
            output_png=args.png_output,
            convert_to_sdr=args.convert_to_sdr,
            output_sdr=args.sdr_output,
            tone_mapping=args.tone_mapping,
            eotf=args.eotf,
            hlg_peak_nits=args.hlg_peak_nits,
            strict_hdr=args.strict_hdr,
        )
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    print(msg["summary"])
    for k, v in metrics.items():
        print(f"  {k}: {v:.2f}")


if __name__ == "__main__":
    main()