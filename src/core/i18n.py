"""Textos de console e mensagens do CLI para pt-br e en."""

MESSAGES = {
    "pt-br": {
        "cli_desc": "Analisador HDR (PQ/HLG, JXR->PNG BT.2100 PQ, SDR tone-map, nits, gamut e RGB Parade)",
        "parade_range_error": "--parade-max-nits deve estar entre > 0 e 1000.",
        "summary": "Resumo:",
        "jxr_detect": "Detectado JXR (scRGB linear). Convertendo pixels para BT.2100 PQ...",
        "jxr_missing_decoder": (
            "Suporte a .jxr indisponível neste ambiente. Instale `imagecodecs` "
            "(ex.: pip install imagecodecs) para decodificar JPEG XR / scRGB."
        ),
        "file_not_found": "Arquivo não encontrado: {path}",
        "unsupported_format": "Formato não suportado: {ext} (use .png 16-bit ou .jxr)",
        "hdr_meta": "Computed HDR metadata: {max_cll} MaxCLL, {max_fall} MaxFALL",
        "export_pq_png": "Exportando PNG BT.2100 PQ (10-bit + cICP/mDCV/cLLI) para: {dest}",
        "eotf_detected": "EOTF detectado (heurística): {eotf} (conf={confidence:.2f})",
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
        "parade_range_error": "--parade-max-nits must be in (0, 1000].",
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
        "eotf_detected": "Detected EOTF (heuristic): {eotf} (conf={confidence:.2f})",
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