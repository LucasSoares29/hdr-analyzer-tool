"""Textos de console e mensagens do CLI para pt-br e en."""

MESSAGES = {
    "pt-br": {
        "cli_desc": "Analisador HDR (PQ/HLG, JXR->PNG BT.2100 PQ, SDR tone-map, nits, gamut e RGB Parade)",
        "help_input_file": "Arquivo HDR (.png 16-bit ou .jxr)",
        "help_eotf": "Função de transferência de entrada (padrão: auto)",
        "help_hlg_peak": "Pico de luminância de referência para HLG em nits (padrão: 1000)",
        "help_strict_hdr": "Recusa PNG de 8 bits sem chunk cICP HDR ou falha de leitura 16-bit",
        "help_png_output": "Caminho de saída do PNG BT.2100 PQ convertido (padrão automático para .jxr)",
        "help_convert_to_sdr": "Exporta PNG 8-bit SDR tone-mapped com sufixo _sdr",
        "help_tone_mapping": "Curva de tone-mapping SDR (padrão: mobius)",
        "help_sdr_output": "Caminho opcional do PNG SDR (sempre normalizado para terminar em _sdr.png)",
        "help_heatmap_output": "Caminho de saída do heatmap PNG (padrão: <arquivo>_heatmap.png)",
        "help_heatmap_config": "Caminho do arquivo .ini com as faixas de nits do heatmap (padrão: heatmap_bands.ini)",
        "help_heatmap_bands": "Quantidade de faixas do heatmap a considerar (sobrepõe band_count do .ini)",
        "heatmap_bands_error": "--heatmap-bands deve ser >= 1.",
        "help_gamut_output": "Caminho de saída do mapa de gamut PNG (padrão: <arquivo>_gamut_analysis.png)",
        "help_parade_output": "Caminho de saída do RGB Parade PNG (padrão: <arquivo>_parade.png)",
        "help_parade_max_nits": "Pico máximo da escala do RGB Parade em nits (padrão: 1000; limite máximo: 10000)",
        "parade_range_error": "--parade-max-nits deve estar entre > 0 e 10000.",
        "help_legend_size": "Tamanho das legendas de heatmap e gamut (padrão: normal; large = 2x)",
        "help_lang": "Idioma das legendas/overlays e saída do CLI (padrão: pt-br; opções: pt-br, en)",
        "summary": "Resumo:",
        "jxr_detect": "Detectado JXR (scRGB linear). Convertendo pixels para BT.2100 PQ...",
        "jxr_missing_decoder": (
            "Suporte a .jxr indisponível neste ambiente. Instale `imagecodecs` "
            "(ex.: pip install imagecodecs) para decodificar JPEG XR / scRGB."
        ),
        "file_not_found": "Arquivo não encontrado: {path}",
        "unsupported_format": "Formato não suportado: {ext} (use .png 16-bit ou .jxr)",
        "hdr_meta": "Metadados HDR calculados: {max_cll} MaxCLL, {max_fall} MaxFALL",
        "export_pq_png": "Exportando PNG BT.2100 PQ (10-bit + cICP/mDCV/cLLI) para: {dest}",
        "export_hlg_as_pq_png": (
            "Entrada HLG detectada: convertendo luminância linear para PNG BT.2100 PQ "
            "(10-bit + cICP/mDCV/cLLI) em: {dest}"
        ),
        "png_16bit_fallback_warn": (
            "AVISO: falha ao ler PNG de 16 bits via imagecodecs ({err}); "
            "o fallback para Pillow pode rebaixar a análise para 8 bits."
        ),
        "png_16bit_missing_imagecodecs": (
            "PNG de 16 bits exige `imagecodecs` para preservar a profundidade de bits "
            "(o Pillow reduz PNG RGB de 16 bits para 8 bits)."
        ),
        "eotf_from_cicp": "EOTF lido do chunk PNG cICP: {eotf} (primárias={primaries})",
        "eotf_detected": "EOTF detectado (heurística): {eotf} (conf={confidence:.2f})",
        "eotf_fallback_warn": (
            "Aviso: PNG sem chunk cICP; usando fallback {eotf}. "
            "Para máxima precisão em cenas claras/picos, informe --eotf pq ou --eotf hlg."
        ),
        "sdr_8bit_warn": (
            "ALERTA: PNG de 8 bits sem chunk cICP HDR detectado! "
            "Isso provavelmente é uma imagem SDR e pode ser reportada incorretamente como HDR (ex.: 10000 nits). "
            "Use --strict-hdr para recusar esse tipo de arquivo ou --eotf pq/hlg se for realmente HDR."
        ),
        "sdr_8bit_rejected": (
            "Entrada recusada (--strict-hdr): PNG de 8 bits sem chunk cICP HDR não é aceito. "
            "Forneça um PNG 10/16-bit HDR, um arquivo .jxr ou remova --strict-hdr."
        ),
        "invalid_eotf": "EOTF inválido: {eotf}",
        "convert_sdr": (
            "Convertendo para SDR 8-bit | curva={tone_mapping} | "
            "branco SDR={sdr_white:.0f} nits | pico HDR (MaxCLL)={hdr_peak:.0f} nits"
        ),
        "sdr_saved": "SDR 8-bit (tone-mapped) salvo em: {path}",
        "heatmap_saved": "Heatmap salvo em: {dest}",
        "gamut_saved": "Gamut salvo em: {dest}",
        "parade_saved": "RGB Parade salvo em: {dest}",
    },
    "en": {
        "cli_desc": "HDR Analyzer (PQ/HLG, JXR->PNG BT.2100 PQ, SDR tone-map, nits, gamut, and RGB Parade)",
        "help_input_file": "HDR input file (16-bit .png or .jxr)",
        "help_eotf": "Input transfer function (default: auto)",
        "help_hlg_peak": "Reference peak luminance for HLG in nits (default: 1000)",
        "help_strict_hdr": "Reject 8-bit PNGs without an HDR cICP chunk or 16-bit read failures",
        "help_png_output": "Output path for converted BT.2100 PQ PNG (automatic default for .jxr)",
        "help_convert_to_sdr": "Export tone-mapped 8-bit SDR PNG with _sdr suffix",
        "help_tone_mapping": "SDR tone-mapping curve (default: mobius)",
        "help_sdr_output": "Optional SDR PNG path (always normalized to end with _sdr.png)",
        "help_heatmap_output": "Output path for heatmap PNG (default: <file>_heatmap.png)",
        "help_heatmap_config": "Path to .ini file with heatmap nit bands (default: heatmap_bands.ini)",
        "help_heatmap_bands": "Number of heatmap bands to use (overrides band_count in .ini)",
        "heatmap_bands_error": "--heatmap-bands must be >= 1.",
        "help_gamut_output": "Output path for gamut map PNG (default: <file>_gamut_analysis.png)",
        "help_parade_output": "Output path for RGB Parade PNG (default: <file>_parade.png)",
        "help_parade_max_nits": "Maximum RGB Parade scale peak in nits (default: 1000; max limit: 10000)",
        "parade_range_error": "--parade-max-nits must be in (0, 10000].",
        "help_legend_size": "Heatmap and gamut legend size (default: normal; large = 2x)",
        "help_lang": "Language for legends/overlays and CLI output (default: pt-br; options: pt-br, en)",
        "summary": "Summary:",
        "jxr_detect": "Detected JXR (scRGB linear). Converting pixels to BT.2100 PQ...",
        "jxr_missing_decoder": (
            ".jxr support is unavailable in this environment. Install `imagecodecs` "
            "(e.g., pip install imagecodecs) to decode JPEG XR / scRGB."
        ),
        "file_not_found": "File not found: {path}",
        "unsupported_format": "Unsupported format: {ext} (use 16-bit .png or .jxr)",
        "hdr_meta": "Computed HDR metadata: {max_cll} MaxCLL, {max_fall} MaxFALL",
        "export_pq_png": "Exporting BT.2100 PQ PNG (10-bit + cICP/mDCV/cLLI) to: {dest}",
        "export_hlg_as_pq_png": (
            "HLG input detected: encoding linear luminance to BT.2100 PQ PNG "
            "(10-bit + cICP/mDCV/cLLI) at: {dest}"
        ),
        "png_16bit_fallback_warn": (
            "WARNING: failed to read 16-bit PNG via imagecodecs ({err}); "
            "falling back to Pillow may downgrade analysis to 8-bit."
        ),
        "png_16bit_missing_imagecodecs": (
            "16-bit PNG requires `imagecodecs` to preserve bit depth "
            "(Pillow downgrades 16-bit RGB PNGs to 8-bit)."
        ),
        "eotf_from_cicp": "EOTF read from PNG cICP chunk: {eotf} (primaries={primaries})",
        "eotf_detected": "Detected EOTF (heuristic): {eotf} (conf={confidence:.2f})",
        "eotf_fallback_warn": (
            "Warning: PNG has no cICP chunk; using fallback {eotf}. "
            "For accurate bright/highlight analysis, pass --eotf pq or --eotf hlg."
        ),
        "sdr_8bit_warn": (
            "WARNING: 8-bit PNG without an HDR cICP chunk detected! "
            "This is likely an SDR image and may be falsely reported as HDR (e.g., 10,000 nits). "
            "Use --strict-hdr to reject such files or explicitly pass --eotf pq/hlg if it is HDR."
        ),
        "sdr_8bit_rejected": (
            "Input rejected (--strict-hdr): 8-bit PNG without an HDR cICP chunk is not allowed. "
            "Provide a 10/16-bit HDR PNG, a .jxr file, or omit --strict-hdr."
        ),
        "invalid_eotf": "Invalid EOTF: {eotf}",
        "convert_sdr": (
            "Converting to 8-bit SDR | curve={tone_mapping} | "
            "SDR white={sdr_white:.0f} nits | HDR peak (MaxCLL)={hdr_peak:.0f} nits"
        ),
        "sdr_saved": "8-bit SDR (tone-mapped) saved to: {path}",
        "heatmap_saved": "Heatmap saved to: {dest}",
        "gamut_saved": "Gamut saved to: {dest}",
        "parade_saved": "RGB Parade saved to: {dest}",
    },
}


def get_messages(lang: str = "pt-br") -> dict[str, str]:
    key = (lang or "pt-br").lower().strip()
    if key not in MESSAGES:
        raise ValueError(f"Idioma inválido / Invalid language: {lang} (use 'pt-br' ou 'en')")
    return MESSAGES[key]