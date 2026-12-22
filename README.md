# HDR Analyzer Tool

> **Idioma / Language:** [Português (BR)](#português-br) | [English](#english)

---

## Português (BR)

### Objetivo da aplicação

O **HDR Analyzer Tool** é uma ferramenta de linha de comando (CLI) em Python desenvolvida para análise técnica e conversão de imagens em High Dynamic Range (HDR), com suporte a arquivos **PNG 16-bit** e **JXR (scRGB linear)**.

Principais recursos:
- **Conversão JXR (scRGB linear) → PNG BT.2100 PQ (10-bit):** preserva componentes negativos do espaço estendido `scRGB` durante a conversão de primárias (Rec.709 → Rec.2020), evitando o corte de cores fora de Rec.709, e grava os chunks nativos `cICP`, `mDCV` (com primárias na ordem **R, G, B** conforme PNG 3rd Edition) e `cLLI`.
- **Exportação PQ a partir de HLG (`--png-output`):** quando um PNG HLG é passado com `--png-output`, converte a luminância linear para BT.2100 PQ (10-bit + metadados `cICP`/`mDCV`/`cLLI`) em vez de ignorar o arquivo silenciosamente.
- **Proteção contra SDR 8-bit e falhas de 16-bit:** emite alertas explícitos para PNG 8-bit sem `cICP` HDR ou falhas de leitura 16-bit via `imagecodecs`, com bloqueio estrito via `--strict-hdr`.
- **Cálculo de metadados HDR:** calcula `MaxCLL` e `MaxFALL` reais em nits.
- **Conversão HDR → SDR 8-bit (`_sdr.png`):** aplica *tone mapping* selecionável (`mobius`, `hable`, `reinhard`, `clip`) com branco SDR fixo em `203 nits` e pico HDR automático via `MaxCLL`.
- **Heatmap de luminância (`_heatmap.png`):** gera mapa de calor em escala configurável de nits via `.ini` externo (`heatmap_bands.ini`, `--heatmap-config`, `--heatmap-bands`), com faixas contínuas de *highlights* (`1k–2k`, `2k–4k`, `4k–10k`), legenda em 2 tamanhos e suporte a `pt-br` / `en`.
- **Análise de Gamut (`_gamut_analysis.png`):** calcula a cobertura real fora de Rec.709 (P3-only e Rec.2020-only) no espaço CIE 1931 `(x, y)`, com mini diagrama cromático na legenda e composição visual sobre base SDR *tone-mapped* (reaproveitando `sdr_rgb8` quando disponível para evitar *highlights* lavados).
- **RGB Parade (`_parade.png`):** exporta escopo RGB Parade em escala logarítmica de nits (pico configurável até **`10000 nits`**) com **auto-escala automática para `10000 nits`** sempre que a imagem contiver picos acima do teto solicitado (ex.: `> 1000 nits`), largura exata no *canvas*, *ticks* adaptativos e linha branca horizontal em `203 nits` (*diffuse white*).
- **Suporte a idiomas (`--lang`):** permite alternar entre `pt-br` (padrão) e `en` nos overlays das imagens, nas mensagens do terminal e no `--help` / erros do `argparse`.

---

### Estrutura do Projeto

```text
hdr_tool/
├── main.py
├── pytest.ini
├── requirements.txt
├── heatmap_bands.ini
├── LICENSE
├── .github/
│   └── workflows/
│       └── tests.yml
├── src/
│   ├── __init__.py
│   ├── pipeline.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── colorimetry.py
│   │   ├── i18n.py
│   │   ├── tone_mapping.py
│   │   └── transfer_functions.py
│   ├── io_hdr/
│   │   ├── __init__.py
│   │   ├── hdr_png_writer.py
│   │   └── image_loader.py
│   └── analysis/
│       ├── __init__.py
│       ├── gamut_analysis.py
│       ├── nit_heatmap.py
│       ├── overlays.py
│       └── rgb_parade.py
└── tests/
    ├── test_cli_pipeline.py
    ├── test_color_and_tone_mapping.py
    ├── test_eotf_and_sdr_guard.py
    ├── test_heatmap_bands_and_scopes.py
    └── test_metadata_chunks.py
```

#### Descrição de cada módulo

- **`main.py`**: ponto de entrada da CLI (`argparse`). Define todas as flags (`--eotf`, `--strict-hdr`, `--tone-mapping`, `--heatmap-config`, `--heatmap-bands`, `--parade-max-nits`, `--legend-size`, `--lang`, etc.), localiza `help` e mensagens de erro conforme `--lang` e chama o pipeline principal.
- **`pytest.ini`**: configura `pythonpath = .` e `testpaths = tests` para execução direta do `pytest`.
- **`.github/workflows/tests.yml`**: pipeline de CI no GitHub Actions que instala dependências e executa `pytest -v` em `push` e `pull_request`.
- **`requirements.txt`**: lista as dependências externas necessárias para executar o projeto (`numpy`, `Pillow`, `imagecodecs`).
- **`src/pipeline.py`**: orquestra todo o fluxo de processamento — carga da imagem (repassando `strict_hdr`), detecção/aplicação de EOTF, cálculo de metadados HDR, exportação PNG PQ (incluindo re-codificação de HLG), conversão SDR, reaproveitamento de preview SDR no gamut, geração de heatmap, gamut, RGB Parade (com `auto_scale_above_1000=True`) e salvamento dos arquivos.
- **`src/core/colorimetry.py`**: define constantes colorimétricas (D65, primárias Rec.2020, Rec.709 e Display P3, locus espectral CIE 1931) e constrói as matrizes de conversão entre espaços de cor.
- **`src/core/transfer_functions.py`**: implementa as funções de transferência SMPTE ST 2084 (PQ) e ITU-R BT.2100 (HLG), além da heurística de detecção automática de EOTF.
- **`src/core/tone_mapping.py`**: implementa os algoritmos de *tone mapping* HDR → SDR (`mobius`, `hable`, `reinhard` e `clip`), dessaturação suave nos *highlights* e normalização do nome do arquivo `_sdr.png`.
- **`src/core/i18n.py`**: centraliza textos do CLI (`help`), mensagens de console, alertas de 8-bit/16-bit e erros nos idiomas `pt-br` e `en`.
- **`src/io_hdr/image_loader.py`**: carrega imagens `.png` (preservando 16-bit via `imagecodecs` com aviso/erro explícito em caso de falha ou ausência em vez de queda silenciosa para 8-bit) e decodifica `.jxr` (`scRGB` linear) convertendo para Rec.2020 / BT.2100 PQ sem cortar cores fora do Rec.709.
- **`src/io_hdr/hdr_png_writer.py`**: calcula `MaxCLL` / `MaxFALL` e exporta PNG 16-bit (com quantização limpa em 10-bit) injetando os chunks oficiais `cICP`, `mDCV` (primárias na ordem **R, G, B** + D65) e `cLLI`.
- **`src/analysis/nit_heatmap.py`**: carrega faixas customizadas de `.ini` (incluindo gradientes contínuos para `1k–2k`, `2k–4k` e `4k–10k`), mapeia luminância linear (nits) para faixas de cor em RGB e gera a barra de cores (*colorbar*) de referência.
- **`src/analysis/gamut_analysis.py`**: realiza o teste geométrico real no diagrama CIE 1931 `(x, y)` (convertendo primárias para array NumPy no teste baricêntrico) e compõe o mapa visual sobre base SDR *tone-mapped*.
- **`src/analysis/rgb_parade.py`**: gera o escopo RGB Parade vetorizado em escala logarítmica de nits (até `10000 nits`), com `resolve_parade_max_nits()` para **auto-escala até `10000 nits`** quando há picos acima do teto solicitado, ajuste exato de largura no *canvas*, *ticks* adaptativos e linha de *diffuse white* (`203 nits`).
- **`src/analysis/overlays.py`**: desenha as legendas do heatmap e do mapa de gamut com suporte a escala (`normal` e `large` 2x) e idioma (`pt-br` e `en`).

---

### Suíte de Testes (`tests/`)

Como rodar localmente:

```bash
pytest -v
```

O que é testado em cada arquivo da aba `tests/`:

- **`tests/test_metadata_chunks.py`** *(substitui o antigo `test_mdcv_order.py`)*:
  - Integridade do cabeçalho PNG e validação do CRC de todos os chunks (`IHDR`, `cICP`, `mDCV`, `cLLI`, `IDAT`, `IEND`).
  - Ordem das primárias no chunk `mDCV` conforme PNG 3rd Edition (**R, G, B**, maior `x` primeiro), ponto branco D65 e luminâncias mínima/máxima.
  - Valores de `cICP` `(9, 16, 0, 1)` e `cLLI` (`MaxCLL`/`MaxFALL`).
  - *Round-trip* com `parse_png_hdr_metadata()` e cálculo de `compute_hdr_metadata_nits()`.
- **`tests/test_eotf_and_sdr_guard.py`**:
  - Rampa SDR 8-bit sem `cICP`: baixa confiança na heurística, emissão de alerta sem `--strict-hdr` e rejeição com `ValueError` com `--strict-hdr`.
  - PNG 16-bit PQ até `1000 nits` e acima de `1000 nits` (ex.: `4000 nits`).
  - PNG 16-bit HLG com `cICP` (`tc=18`) e exportação `--png-output` re-codificada em BT.2100 PQ com metadados.
  - Falha/exceção do `imagecodecs.imread` em PNG 16-bit: aviso com `strict_hdr=False` e propagação de `RuntimeError` com `strict_hdr=True`.
- **`tests/test_color_and_tone_mapping.py`**:
  - Preservação de componentes negativos em `scRGB` (`.jxr` mockado) e métricas de gamut fora de Rec.709.
  - Curvas de *tone mapping* (`mobius`, `hable`, `reinhard`, `clip`) retornando `uint8` válido e normalização de caminhos em `resolve_sdr_output_path()`.
- **`tests/test_heatmap_bands_and_scopes.py`**:
  - Carregamento de faixas padrão e `.ini` customizado (`band_count`, `linear`/`log10`, cores hex e RGB, override por `--heatmap-bands`).
  - Dimensões exatas do RGB Parade `(680, 1280, 3)`, presença da linha de referência em `203 nits` e suporte até `10000 nits`.
  - Auto-escala do RGB Parade (`resolve_parade_max_nits()`): mantém `1000 nits` para picos `<= 1000`, expande automaticamente para `10000 nits` quando há picos `> 1000` e respeita `auto_scale_above_1000=False`.
  - Escalas (`normal`/`large`) e idiomas (`pt-br`/`en`) nos overlays de heatmap e gamut.
- **`tests/test_cli_pipeline.py`**:
  - Entradas inválidas (arquivo inexistente e extensão não suportada).
  - Rejeição de `--parade-max-nits` fora do intervalo válido (ex.: `15000`).
  - Localização do `--help` respeitando `--lang en`.
  - Integração completa do CLI com `.jxr` mockado e geração de todos os artefatos (`_bt2100_pq.png`, `_sdr.png`, `_heatmap.png`, `_gamut_analysis.png`, `_parade.png`).

---

### Como instalar a aplicação

1. **Clone o repositório:**
   ```bash
   git clone <URL_DO_REPOSITORIO>
   cd <PASTA_DO_PROJETO>
   ```

2. **(Opcional, recomendado) Crie e ative um ambiente virtual:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   pip install pytest
   ```

> **Requisito:** Python 3.10 ou superior.

---

### Exemplo de uso

1. **Execução básica:** passe o caminho de uma imagem `.jxr` ou `.png` (16-bit) para rodar o pipeline completo:
   ```bash
   python main.py "image.jxr"
   ```

   Abaixo está o exemplo de `image.jxr` em PNG 16-bit HDR no formato original BT.2100 PQ
   (Habilite o HDR no Windows para visualizar em HDR - <kbd>ALT</kbd> + <kbd>Windows</kbd> + <kbd>B</kbd>):
   ![Exemplo HDR](screenshots/example_bt2100_pq.png)

   Ao processar uma imagem `.jxr`, o script executa automaticamente as seguintes etapas:
   - Calcula os metadados HDR reais (`MaxCLL` e `MaxFALL`) em nits.
   - Converte e exporta a imagem para **PNG 16-bit** (com quantização 10-bit e chunks `cICP`/`mDCV`/`cLLI`) seguindo a curva **BT.2100 PQ** (`_bt2100_pq.png`).
   - Gera o **Heatmap de luminância** em PNG 8-bit (`_heatmap.png`).
   - Gera a **Análise de Gamut** em PNG 8-bit (`_gamut_analysis.png`).
   - Gera o **RGB Parade** em PNG 8-bit (`_parade.png`), expandindo automaticamente até `10000 nits` caso existam picos acima de `1000 nits`.

2. **Heatmap de luminância gerado pelo script:**
   ![Heatmap](screenshots/example_heatmap.png)

3. **Análise de gamut gerada pelo script:**
   ![Gamut](screenshots/example_gamut.png)

4. **RGB Parade gerado pelo script:**
   ![Parade](screenshots/example_parade.png)

#### Exemplo avançado com flags
```bash
python main.py "image.jxr" --convert-to-sdr --tone-mapping mobius --parade-max-nits 4000 --legend-size large --strict-hdr --lang pt-br
```

#### Referência de Flags (CLI)

| Flag | Opções / Tipo | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `--eotf` | `auto`, `pq`, `hlg` | `auto` | Define a função de transferência (EOTF) para leitura de imagens `.png` (para `.jxr`, sempre usa `pq`). |
| `--hlg-peak-nits` | `float` (nits) | `1000.0` | Pico de luminância de referência usado ao decodificar imagens HLG. |
| `--strict-hdr` | *flag* (booleano) | `False` | Recusa PNG 8-bit sem chunk `cICP` HDR e propaga falhas de leitura 16-bit via `imagecodecs`. |
| `--png-output` | `caminho` | `<arquivo>_bt2100_pq.png` | Caminho de saída para o PNG BT.2100 PQ convertido (em entradas HLG, re-codifica via PQ). |
| `--convert-to-sdr` | *flag* (booleano) | `False` | Exporta uma versão PNG 8-bit SDR com *tone mapping* (branco SDR `203 nits` e pico automático via `MaxCLL`). |
| `--tone-mapping` | `mobius`, `hable`, `reinhard`, `clip` | `mobius` | Seleciona a curva de *tone mapping* usada na conversão para SDR. |
| `--sdr-output` | `caminho` | `<arquivo>_sdr.png` | Caminho personalizado para o PNG SDR (normalizado para terminar em `_sdr.png`). |
| `--heatmap-output` | `caminho` | `<arquivo>_heatmap.png` | Caminho personalizado de saída para o heatmap de luminância. |
| `--heatmap-config` | `caminho` | `heatmap_bands.ini` | Caminho do arquivo `.ini` com as faixas de nits do heatmap. |
| `--heatmap-bands` | `int` (`>= 1`) | `None` | Quantidade de faixas do heatmap a considerar (sobrepõe `band_count` do `.ini`). |
| `--gamut-output` | `caminho` | `<arquivo>_gamut_analysis.png` | Caminho personalizado de saída para o mapa de análise de gamut. |
| `--parade-output` | `caminho` | `<arquivo>_parade.png` | Caminho personalizado de saída para o escopo RGB Parade. |
| `--parade-max-nits` | `float` (`> 0` até `10000`) | `1000.0` | Define o teto inicial da escala logarítmica do RGB Parade em nits (auto-escala para `10000` se houver picos maiores). |
| `--legend-size` | `normal`, `large` | `normal` | Controla o tamanho das legendas no heatmap e gamut (`large` escala tudo em 2x, ideal para 4K). |
| `--lang` | `pt-br`, `en` | `pt-br` | Define o idioma dos overlays gráficos, do `--help`/erros da CLI e das mensagens exibidas no terminal. |

---

### Licença

Este projeto é distribuído sob a **Licença de Uso Não Comercial** descrita no arquivo [`LICENSE`](LICENSE). É permitido usar, modificar e adaptar trechos do código para fins pessoais, educacionais, de pesquisa ou outros projetos não comerciais, desde que mantida a atribuição.

---

## English

### Project Goal

**HDR Analyzer Tool** is a Python command-line (CLI) utility designed for technical analysis and conversion of High Dynamic Range (HDR) images, supporting **16-bit PNG** and **JXR (scRGB linear)** files.

Key features:
- **JXR (scRGB linear) → BT.2100 PQ PNG (10-bit) conversion:** preserves negative components from the extended `scRGB` space during primary conversion (Rec.709 → Rec.2020) to prevent clipping out-of-Rec.709 colors, and writes native `cICP`, `mDCV` (primaries in **R, G, B** order per PNG 3rd Edition), and `cLLI` chunks.
- **PQ export from HLG (`--png-output`):** when an HLG PNG is passed with `--png-output`, encodes linear luminance to BT.2100 PQ (10-bit + `cICP`/`mDCV`/`cLLI` metadata) instead of silently skipping export.
- **8-bit SDR guard and 16-bit read protection:** emits explicit warnings for 8-bit PNGs without an HDR `cICP` chunk or `imagecodecs` 16-bit read failures, with strict rejection via `--strict-hdr`.
- **HDR metadata calculation:** computes real `MaxCLL` and `MaxFALL` values in nits.
- **HDR → 8-bit SDR conversion (`_sdr.png`):** applies selectable tone mapping (`mobius`, `hable`, `reinhard`, `clip`) using a fixed `203 nits` SDR white and automatic HDR peak detection via `MaxCLL`.
- **Luminance Heatmap (`_heatmap.png`):** generates a configurable nit heatmap via external `.ini` (`heatmap_bands.ini`, `--heatmap-config`, `--heatmap-bands`), including continuous highlight bands (`1k–2k`, `2k–4k`, `4k–10k`), a two-size legend, and `pt-br` / `en` localization.
- **Gamut Analysis (`_gamut_analysis.png`):** computes real out-of-Rec.709 coverage (P3-only and Rec.2020-only) in CIE 1931 `(x, y)` space, including a mini chromaticity plot and rendering over a tone-mapped SDR base (reusing `sdr_rgb8` when available to avoid washed-out highlights).
- **RGB Parade (`_parade.png`):** exports a logarithmic nit-scale RGB Parade scope (configurable peak up to **`10000 nits`**) with **automatic scaling to `10000 nits`** whenever the image contains peaks above the requested ceiling (e.g., `> 1000 nits`), exact canvas width, adaptive ticks, and a horizontal white line at `203 nits` (*diffuse white*).
- **Language support (`--lang`):** switches between `pt-br` (default) and `en` for image overlays, terminal messages, and `argparse` `--help` / errors.

---

### Project Structure

```text
hdr_tool/
├── main.py
├── pytest.ini
├── requirements.txt
├── heatmap_bands.ini
├── LICENSE
├── .github/
│   └── workflows/
│       └── tests.yml
├── src/
│   ├── __init__.py
│   ├── pipeline.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── colorimetry.py
│   │   ├── i18n.py
│   │   ├── tone_mapping.py
│   │   └── transfer_functions.py
│   ├── io_hdr/
│   │   ├── __init__.py
│   │   ├── hdr_png_writer.py
│   │   └── image_loader.py
│   └── analysis/
│       ├── __init__.py
│       ├── gamut_analysis.py
│       ├── nit_heatmap.py
│       ├── overlays.py
│       └── rgb_parade.py
└── tests/
    ├── test_cli_pipeline.py
    ├── test_color_and_tone_mapping.py
    ├── test_eotf_and_sdr_guard.py
    ├── test_heatmap_bands_and_scopes.py
    └── test_metadata_chunks.py
```

#### Module Overview

- **`main.py`**: CLI entry point (`argparse`). Defines all flags (`--eotf`, `--strict-hdr`, `--tone-mapping`, `--heatmap-config`, `--heatmap-bands`, `--parade-max-nits`, `--legend-size`, `--lang`, etc.), localizes `help` and error strings by `--lang`, and invokes the main pipeline.
- **`pytest.ini`**: configures `pythonpath = .` and `testpaths = tests` for direct `pytest` runs.
- **`.github/workflows/tests.yml`**: GitHub Actions CI workflow installing dependencies and running `pytest -v` on `push` and `pull_request`.
- **`requirements.txt`**: lists third-party dependencies (`numpy`, `Pillow`, `imagecodecs`).
- **`src/pipeline.py`**: orchestrates the full workflow — image loading (forwarding `strict_hdr`), EOTF detection/application, HDR metadata computation, PQ PNG export (including HLG re-encoding), SDR conversion, SDR preview reuse in gamut analysis, heatmap, gamut, RGB Parade generation (with `auto_scale_above_1000=True`), and file saving.
- **`src/core/colorimetry.py`**: defines colorimetric constants (D65, Rec.2020, Rec.709, Display P3 primaries, CIE 1931 spectral locus) and builds color-space conversion matrices.
- **`src/core/transfer_functions.py`**: implements SMPTE ST 2084 (PQ) and ITU-R BT.2100 (HLG) transfer functions, plus the automatic EOTF detection heuristic.
- **`src/core/tone_mapping.py`**: implements HDR → SDR tone-mapping curves (`mobius`, `hable`, `reinhard`, `clip`), highlight desaturation, and `_sdr.png` output path normalization.
- **`src/core/i18n.py`**: centralizes CLI `help` strings, console messages, 8-bit/16-bit warnings, and errors for `pt-br` and `en`.
- **`src/io_hdr/image_loader.py`**: loads `.png` images (preserving 16-bit via `imagecodecs` with explicit warnings/errors on failure or missing dependency instead of silently falling back to 8-bit) and decodes linear `scRGB` `.jxr` files, converting to Rec.2020 / BT.2100 PQ without clipping wide-gamut colors.
- **`src/io_hdr/hdr_png_writer.py`**: computes `MaxCLL` / `MaxFALL` and writes 16-bit PNG files (with clean 10-bit quantization) containing `cICP`, `mDCV` (primaries in **R, G, B** order + D65), and `cLLI` chunks.
- **`src/analysis/nit_heatmap.py`**: loads custom `.ini` bands (including continuous gradients for `1k–2k`, `2k–4k`, and `4k–10k`), maps linear luminance (nits) to RGB bands, and builds the reference colorbar.
- **`src/analysis/gamut_analysis.py`**: performs geometric testing on the CIE 1931 `(x, y)` diagram (converting primaries to NumPy arrays for barycentric testing) and composites the visual map over a tone-mapped SDR base.
- **`src/analysis/rgb_parade.py`**: renders the vectorized logarithmic nit-scale RGB Parade scope (up to `10000 nits`), featuring `resolve_parade_max_nits()` for **automatic scaling to `10000 nits`** when peaks exceed the requested ceiling, exact canvas width, adaptive ticks, and a `203 nits` diffuse white line.
- **`src/analysis/overlays.py`**: draws heatmap and gamut legends with size scaling (`normal` and `large` 2x) and localization (`pt-br` and `en`).

---

### Test Suite (`tests/`)

How to run locally:

```bash
pytest -v
```

What is covered in each file under `tests/`:

- **`tests/test_metadata_chunks.py`** *(replaces the former `test_mdcv_order.py`)*:
  - PNG signature validation and CRC verification for all chunks (`IHDR`, `cICP`, `mDCV`, `cLLI`, `IDAT`, `IEND`).
  - Primary ordering inside `mDCV` per PNG 3rd Edition (**R, G, B**, largest `x` first), D65 white point, and min/max mastering luminance.
  - `cICP` `(9, 16, 0, 1)` and `cLLI` (`MaxCLL`/`MaxFALL`) values.
  - Round-trip with `parse_png_hdr_metadata()` and `compute_hdr_metadata_nits()`.
- **`tests/test_eotf_and_sdr_guard.py`**:
  - 8-bit SDR ramp without `cICP`: low heuristic confidence, warning without `--strict-hdr`, and `ValueError` rejection with `--strict-hdr`.
  - 16-bit PQ up to `1000 nits` and above `1000 nits` (e.g., `4000 nits`).
  - 16-bit HLG with `cICP` (`tc=18`) and `--png-output` PQ re-encoding with metadata.
  - `imagecodecs.imread` failure on 16-bit PNG: warning with `strict_hdr=False` and `RuntimeError` propagation with `strict_hdr=True`.
- **`tests/test_color_and_tone_mapping.py`**:
  - Negative `scRGB` component preservation (mocked `.jxr`) and out-of-Rec.709 gamut metrics.
  - Tone-mapping curves (`mobius`, `hable`, `reinhard`, `clip`) producing valid `uint8` output and `resolve_sdr_output_path()` normalization.
- **`tests/test_heatmap_bands_and_scopes.py`**:
  - Default and custom `.ini` bands (`band_count`, `linear`/`log10`, hex and RGB colors, `--heatmap-bands` override).
  - Exact RGB Parade dimensions `(680, 1280, 3)`, `203 nits` reference line, and support up to `10000 nits`.
  - RGB Parade auto-scaling (`resolve_parade_max_nits()`): stays at `1000 nits` for peaks `<= 1000`, automatically expands to `10000 nits` when peaks exceed `1000`, and respects `auto_scale_above_1000=False`.
  - Size scaling (`normal`/`large`) and languages (`pt-br`/`en`) on heatmap and gamut overlays.
- **`tests/test_cli_pipeline.py`**:
  - Invalid inputs (missing file and unsupported extension).
  - Rejection of `--parade-max-nits` outside valid bounds (e.g., `15000`).
  - `--help` localization respecting `--lang en`.
  - End-to-end CLI integration with mocked `.jxr` producing `_bt2100_pq.png`, `_sdr.png`, `_heatmap.png`, `_gamut_analysis.png`, and `_parade.png`.

---

### How to Install

1. **Clone the repository:**
   ```bash
   git clone <REPOSITORY_URL>
   cd <PROJECT_FOLDER>
   ```

2. **(Optional, recommended) Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install pytest
   ```

> **Requirement:** Python 3.10 or higher.

---

### Usage Examples

1. **Basic run:** pass the path to a `.jxr` or 16-bit `.png` image to execute the full analysis pipeline:
   ```bash
   python main.py "image.jxr"
   ```

   Here is the `image.jxr` sample in PNG 16-bit HDR format in BT.2100 PQ
   (Please, enable HDR in Windows to visualize the screenshot in HDR - <kbd>ALT</kbd> + <kbd>Windows</kbd> + <kbd>B</kbd>):
   ![Exemplo HDR](screenshots/example_bt2100_pq.png)

   When processing a `.jxr` image, the script automatically performs the following steps:
   - Computes real HDR metadata (`MaxCLL` and `MaxFALL`) in nits.
   - Converts and exports a **16-bit PNG** (with clean 10-bit quantization and `cICP`/`mDCV`/`cLLI` chunks) using the **BT.2100 PQ** transfer curve (`_bt2100_pq.png`).
   - Generates the **Luminance Heatmap** as an 8-bit PNG (`_heatmap.png`).
   - Generates the **Gamut Analysis** image as an 8-bit PNG (`_gamut_analysis.png`).
   - Generates the **RGB Parade** scope as an 8-bit PNG (`_parade.png`), automatically scaling to `10000 nits` if peaks exceed `1000 nits`.

2. **Luminance heatmap generated by the script:**
   ![Heatmap](screenshots/example_heatmap.png)

3. **Gamut analysis generated by the script:**
   ![Gamut](screenshots/example_gamut.png)

4. **RGB Parade generated by the script:**
   ![Parade](screenshots/example_parade.png)

#### Advanced example with flags
```bash
python main.py "image.jxr" --convert-to-sdr --tone-mapping mobius --parade-max-nits 4000 --legend-size large --strict-hdr --lang en
```

#### CLI Flags Reference

| Flag | Options / Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--eotf` | `auto`, `pq`, `hlg` | `auto` | Transfer function (EOTF) used for `.png` inputs (`.jxr` always uses `pq`). |
| `--hlg-peak-nits` | `float` (nits) | `1000.0` | Reference peak luminance used when decoding HLG images. |
| `--strict-hdr` | *flag* (boolean) | `False` | Rejects 8-bit PNGs without an HDR `cICP` chunk and propagates `imagecodecs` 16-bit read failures. |
| `--png-output` | `path` | `<file>_bt2100_pq.png` | Output path for the converted BT.2100 PQ PNG (re-encodes HLG inputs as PQ). |
| `--convert-to-sdr` | *flag* (boolean) | `False` | Exports a tone-mapped 8-bit SDR PNG (`203 nits` SDR white, automatic `MaxCLL` HDR peak). |
| `--tone-mapping` | `mobius`, `hable`, `reinhard`, `clip` | `mobius` | Tone-mapping curve applied during SDR conversion. |
| `--sdr-output` | `path` | `<file>_sdr.png` | Custom output path for the SDR PNG (always normalized to end with `_sdr.png`). |
| `--heatmap-output` | `path` | `<file>_heatmap.png` | Custom output path for the luminance heatmap. |
| `--heatmap-config` | `path` | `heatmap_bands.ini` | Path to `.ini` file containing heatmap nit bands. |
| `--heatmap-bands` | `int` (`>= 1`) | `None` | Number of heatmap bands to use (overrides `band_count` in `.ini`). |
| `--gamut-output` | `path` | `<file>_gamut_analysis.png` | Custom output path for the gamut analysis image. |
| `--parade-output` | `path` | `<file>_parade.png` | Custom output path for the RGB Parade scope. |
| `--parade-max-nits` | `float` (`> 0` up to `10000`) | `1000.0` | Initial peak luminance ceiling on the logarithmic RGB Parade scale (auto-scales to `10000` if peaks are higher). |
| `--legend-size` | `normal`, `large` | `normal` | Legend overlay scale for heatmap and gamut (`large` doubles size for 4K images). |
| `--lang` | `pt-br`, `en` | `pt-br` | Language for graphical overlays, CLI `--help`/errors, and terminal output messages. |

---

### License

This project is distributed under the **Non-Commercial License** described in the [`LICENSE`](LICENSE) file. Using, modifying, and adapting portions of the code is permitted for personal, educational, research, or other non-commercial projects, provided attribution is maintained.