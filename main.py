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
    parser.add_argument("input_file", help="Arquivo HDR (.png 16-bit ou .jxr)")
    parser.add_argument("--eotf", choices=["auto", "pq", "hlg"], default="auto")
    parser.add_argument("--hlg-peak-nits", type=float, default=1000.0)
    parser.add_argument(
        "--png-output",
        help="Caminho de saída do PNG BT.2100 PQ convertido (padrão automático para .jxr)",
    )
    parser.add_argument(
        "--convert-to-sdr",
        action="store_true",
        help="Exporta PNG 8-bit SDR tone-mapped com sufixo _sdr",
    )
    parser.add_argument(
        "--tone-mapping",
        choices=["mobius", "hable", "reinhard", "clip"],
        default="mobius",
        help="Curva de tone-mapping SDR (padrão: mobius)",
    )
    parser.add_argument(
        "--sdr-output",
        help="Caminho opcional do PNG SDR (sempre normalizado para terminar em _sdr.png)",
    )
    parser.add_argument(
        "--heatmap-output",
        help="Caminho de saída do heatmap PNG (padrão: <arquivo>_heatmap.png)",
    )
    parser.add_argument(
        "--gamut-output",
        help="Caminho de saída do mapa de gamut PNG (padrão: <arquivo>_gamut_analysis.png)",
    )
    parser.add_argument(
        "--parade-output",
        help="Caminho de saída do RGB Parade PNG (padrão: <arquivo>_parade.png)",
    )
    parser.add_argument(
        "--parade-max-nits",
        type=float,
        default=1000.0,
        help="Pico máximo da escala do RGB Parade em nits (padrão e limite máximo: 1000)",
    )
    parser.add_argument(
        "--legend-size",
        choices=["normal", "large"],
        default="normal",
        help="Tamanho das legendas de heatmap e gamut (padrão: normal; large = 2x)",
    )
    parser.add_argument(
        "--lang",
        choices=["pt-br", "en"],
        default="pt-br",
        help="Idioma das legendas/overlays e saída do CLI (padrão: pt-br; opções: pt-br, en)",
    )
    args = parser.parse_args()
    msg = get_messages(args.lang)

    if args.parade_max_nits <= 0 or args.parade_max_nits > 1000.0:
        parser.error(msg["parade_range_error"])

    _, _, _, _, metrics = process_hdr_image(
        input_path=args.input_file,
        output_heatmap=args.heatmap_output,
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
    )

    print(msg["summary"])
    for k, v in metrics.items():
        print(f"  {k}: {v:.2f}")


if __name__ == "__main__":
    main()