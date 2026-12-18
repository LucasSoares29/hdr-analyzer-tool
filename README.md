# HDR Analyzer Tool

> **Idioma / Language:** [Português (BR)](#português-br) | [English](#english)

---

## Português (BR)

### Objetivo da aplicação

O **HDR Analyzer Tool** é uma ferramenta de linha de comando (CLI) em Python desenvolvida para análise técnica e conversão de imagens em High Dynamic Range (HDR), com suporte a arquivos **PNG 16-bit** e **JXR (scRGB linear)**.

Principais recursos:
- **Conversão JXR (scRGB linear) → PNG BT.2100 PQ (10-bit):** preserva componentes negativos do espaço estendido `scRGB` durante a conversão de primárias (Rec.709 → Rec.2020), evitando o corte de cores fora de Rec.709, e grava os chunks nativos `cICP`, `mDCV` e `cLLI`.
- **Cálculo de metadados HDR:** calcula `MaxCLL` e `MaxFALL` reais em nits.
- **Conversão HDR → SDR 8-bit (`_sdr.png`):** aplica *tone mapping* selecionável (`mobius`, `hable`, `reinhard`, `clip`) com branco SDR fixo em `203 nits` e pico HDR automático via `MaxCLL`.
- **Heatmap de luminância (`_heatmap.png`):** gera mapa de calor em escala fixa de nits (com legenda em 2 tamanhos e suporte a `pt-br` / `en`).
- **Análise de Gamut (`_gamut_analysis.png`):** calcula a cobertura real fora de Rec.709 (P3-only e Rec.2020-only) no espaço CIE 1931 `(x, y)`, com mini diagrama cromático na legenda.
- **RGB Parade (`_parade.png`):** exporta escopo RGB Parade em escala logarítmica de nits (pico configurável até `1000 nits`) com linha branca horizontal em `203 nits` (*diffuse white*).
- **Suporte a idiomas (`--lang`):** permite alternar entre `pt-br` (padrão) e `en` tanto nos overlays das imagens quanto nas mensagens do terminal.

---

### Estrutura do Projeto

```text
hdr_tool/
├── main.py
├── requirements.txt
└── src/
    ├── __init__.py
    ├── pipeline.py
    ├── core/
    │   ├── __init__.py
    │   ├── colorimetry.py
    │   ├── i18n.py
    │   ├── tone_mapping.py
    │   └── transfer_functions.py
    ├── io_hdr/
    │   ├── __init__.py
    │   ├── hdr_png_writer.py
    │   └── image_loader.py
    └── analysis/
        ├── __init__.py
        ├── gamut_analysis.py
        ├── nit_heatmap.py
        ├── overlays.py
        └── rgb_parade.py
```

#### Descrição de cada módulo

- **`main.py`**: ponto de entrada da CLI (`argparse`). Define todas as flags (`--eotf`, `--tone-mapping`, `--parade-max-nits`, `--legend-size`, `--lang`, etc.) e chama o pipeline principal.
- **`requirements.txt`**: lista as dependências externas necessárias para executar o projeto (`numpy`, `Pillow`, `imagecodecs`).
- **`src/pipeline.py`**: orquestra todo o fluxo de processamento — carga da imagem, detecção/aplicação de EOTF, cálculo de metadados HDR, exportação PNG PQ, conversão SDR, geração de heatmap, gamut, RGB Parade e salvamento dos arquivos.
- **`src/core/colorimetry.py`**: define constantes colorimétricas (D65, primárias Rec.2020, Rec.709 e Display P3, locus espectral CIE 1931) e constrói as matrizes de conversão entre espaços de cor.
- **`src/core/transfer_functions.py`**: implementa as funções de transferência SMPTE ST 2084 (PQ) e ITU-R BT.2100 (HLG), além da heurística de detecção automática de EOTF.
- **`src/core/tone_mapping.py`**: implementa os algoritmos de *tone mapping* HDR → SDR (`mobius`, `hable`, `reinhard` e `clip`), dessaturação suave nos *highlights* e normalização do nome do arquivo `_sdr.png`.
- **`src/core/i18n.py`**: centraliza as mensagens de console e erros da CLI nos idiomas `pt-br` e `en`.
- **`src/io_hdr/image_loader.py`**: carrega imagens `.png` (preservando 16-bit quando possível) e decodifica `.jxr` (`scRGB` linear) convertendo para Rec.2020 / BT.2100 PQ sem cortar cores fora do Rec.709.
- **`src/io_hdr/hdr_png_writer.py`**: calcula `MaxCLL` / `MaxFALL` e exporta PNG 16-bit (com quantização limpa em 10-bit) injetando os chunks oficiais `cICP`, `mDCV` e `cLLI`.
- **`src/analysis/nit_heatmap.py`**: mapeia luminância linear (nits) para faixas de cor em RGB e gera a barra de cores (*colorbar*) de referência.
- **`src/analysis/gamut_analysis.py`**: realiza o teste geométrico real no diagrama CIE 1931 `(x, y)` para separar pixels dentro de Rec.709, P3-only e Rec.2020-only.
- **`src/analysis/rgb_parade.py`**: gera o escopo RGB Parade vetorizado em escala logarítmica de nits com grades por década e linha de *diffuse white* (`203 nits`).
- **`src/analysis/overlays.py`**: desenha as legendas do heatmap e do mapa de gamut com suporte a escala (`normal` e `large` 2x) e idioma (`pt-br` e `en`).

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
   ```

> **Requisito:** Python 3.10 ou superior.

---

### Exemplo de uso

1. **Execução básica:** passe o caminho de uma imagem `.jxr` ou `.png` (16-bit) para rodar o pipeline completo:
   ```bash
   python main.py "image.jxr"
   ```

   Abaixo está o exemplo de `image.jxr` (convertida para SDR apenas para visualização no navegador):
   ![Exemplo SDR](screenshots/example_sdr.png)

   Se seu navegador suportar, eis a mesma imagem em PNG 16-bit HDR no formato original BT.2100 PQ:
   ![Exemplo HDR](screenshots/example_bt2100_pq.png)

   Ao processar uma imagem `.jxr`, o script executa automaticamente as seguintes etapas:
   - Calcula os metadados HDR reais (`MaxCLL` e `MaxFALL`) em nits.
   - Converte e exporta a imagem para **PNG 16-bit** (com quantização 10-bit e chunks `cICP`/`mDCV`/`cLLI`) seguindo a curva **BT.2100 PQ** (`_bt2100_pq.png`).
   - Gera o **Heatmap de luminância** em PNG 8-bit (`_heatmap.png`).
   - Gera a **Análise de Gamut** em PNG 8-bit (`_gamut_analysis.png`).
   - Gera o **RGB Parade** em PNG 8-bit (`_parade.png`).

2. **Heatmap de luminância gerado pelo script:**
   ![Heatmap](screenshots/example_heatmap.png)

3. **Análise de gamut gerada pelo script:**
   ![Gamut](screenshots/example_gamut.png)

4. **RGB Parade gerado pelo script:**
   ![Parade](screenshots/example_parade.png)

#### Exemplo avançado com flags
```bash
python main.py "image.jxr" --convert-to-sdr --tone-mapping mobius --parade-max-nits 1000 --legend-size large --lang pt-br
```

#### Referência de Flags (CLI)

| Flag | Opções / Tipo | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `--eotf` | `auto`, `pq`, `hlg` | `auto` | Define a função de transferência (EOTF) para leitura de imagens `.png` (para `.jxr`, sempre usa `pq`). |
| `--hlg-peak-nits` | `float` (nits) | `1000.0` | Pico de luminância de referência usado ao decodificar imagens HLG. |
| `--png-output` | `caminho` | `<arquivo>_bt2100_pq.png` | Caminho de saída para o PNG BT.2100 PQ convertido (usado automaticamente para `.jxr`). |
| `--convert-to-sdr` | *flag* (booleano) | `False` | Exporta uma versão PNG 8-bit SDR com *tone mapping* (branco SDR `203 nits` e pico automático via `MaxCLL`). |
| `--tone-mapping` | `mobius`, `hable`, `reinhard`, `clip` | `mobius` | Seleciona a curva de *tone mapping* usada na conversão para SDR. |
| `--sdr-output` | `caminho` | `<arquivo>_sdr.png` | Caminho personalizado para o PNG SDR (normalizado para terminar em `_sdr.png`). |
| `--heatmap-output` | `caminho` | `<arquivo>_heatmap.png` | Caminho personalizado de saída para o heatmap de luminância. |
| `--gamut-output` | `caminho` | `<arquivo>_gamut_analysis.png` | Caminho personalizado de saída para o mapa de análise de gamut. |
| `--parade-output` | `caminho` | `<arquivo>_parade.png` | Caminho personalizado de saída para o escopo RGB Parade. |
| `--parade-max-nits` | `float` (`> 0` até `1000`) | `1000.0` | Define o pico máximo da escala logarítmica do RGB Parade em nits. |
| `--legend-size` | `normal`, `large` | `normal` | Controla o tamanho das legendas no heatmap e gamut (`large` escala tudo em 2x, ideal para 4K). |
| `--lang` | `pt-br`, `en` | `pt-br` | Define o idioma dos overlays gráficos e das mensagens exibidas no terminal. |

---

## English

### Project Goal

**HDR Analyzer Tool** is a Python command-line (CLI) utility designed for technical analysis and conversion of High Dynamic Range (HDR) images, supporting **16-bit PNG** and **JXR (scRGB linear)** files.

Key features:
- **JXR (scRGB linear) → BT.2100 PQ PNG (10-bit) conversion:** preserves negative components from the extended `scRGB` space during primary conversion (Rec.709 → Rec.2020) to prevent clipping out-of-Rec.709 colors, and writes native `cICP`, `mDCV`, and `cLLI` chunks.
- **HDR metadata calculation:** computes real `MaxCLL` and `MaxFALL` values in nits.
- **HDR → 8-bit SDR conversion (`_sdr.png`):** applies selectable tone mapping (`mobius`, `hable`, `reinhard`, `clip`) using a fixed `203 nits` SDR white and automatic HDR peak detection via `MaxCLL`.
- **Luminance Heatmap (`_heatmap.png`):** generates a fixed-scale nit heatmap with a legend available in two sizes and `pt-br` / `en` localization.
- **Gamut Analysis (`_gamut_analysis.png`):** computes real out-of-Rec.709 coverage (P3-only and Rec.2020-only) in CIE 1931 `(x, y)` space, including a mini chromaticity plot in the overlay.
- **RGB Parade (`_parade.png`):** exports a logarithmic nit-scale RGB Parade scope (configurable peak up to `1000 nits`) with a horizontal white line at `203 nits` (*diffuse white*).
- **Language support (`--lang`):** switches between `pt-br` (default) and `en` for both image overlays and terminal output.

---

### Project Structure

```text
hdr_tool/
├── main.py
├── requirements.txt
└── src/
    ├── __init__.py
    ├── pipeline.py
    ├── core/
    │   ├── __init__.py
    │   ├── colorimetry.py
    │   ├── i18n.py
    │   ├── tone_mapping.py
    │   └── transfer_functions.py
    ├── io_hdr/
    │   ├── __init__.py
    │   ├── hdr_png_writer.py
    │   └── image_loader.py
    └── analysis/
        ├── __init__.py
        ├── gamut_analysis.py
        ├── nit_heatmap.py
        ├── overlays.py
        └── rgb_parade.py
```

#### Module Overview

- **`main.py`**: CLI entry point (`argparse`). Defines all flags (`--eotf`, `--tone-mapping`, `--parade-max-nits`, `--legend-size`, `--lang`, etc.) and invokes the main pipeline.
- **`requirements.txt`**: lists third-party dependencies (`numpy`, `Pillow`, `imagecodecs`).
- **`src/pipeline.py`**: orchestrates the full workflow — image loading, EOTF detection/application, HDR metadata computation, PQ PNG export, SDR conversion, heatmap, gamut, RGB Parade generation, and file saving.
- **`src/core/colorimetry.py`**: defines colorimetric constants (D65, Rec.2020, Rec.709, Display P3 primaries, CIE 1931 spectral locus) and builds color-space conversion matrices.
- **`src/core/transfer_functions.py`**: implements SMPTE ST 2084 (PQ) and ITU-R BT.2100 (HLG) transfer functions, plus the automatic EOTF detection heuristic.
- **`src/core/tone_mapping.py`**: implements HDR → SDR tone-mapping curves (`mobius`, `hable`, `reinhard`, `clip`), highlight desaturation, and `_sdr.png` output path normalization.
- **`src/core/i18n.py`**: centralizes CLI console messages and error strings for `pt-br` and `en`.
- **`src/io_hdr/image_loader.py`**: loads `.png` images (preserving 16-bit precision when possible) and decodes linear `scRGB` `.jxr` files, converting to Rec.2020 / BT.2100 PQ without clipping wide-gamut colors.
- **`src/io_hdr/hdr_png_writer.py`**: computes `MaxCLL` / `MaxFALL` and writes 16-bit PNG files (with clean 10-bit quantization) containing `cICP`, `mDCV`, and `cLLI` chunks.
- **`src/analysis/nit_heatmap.py`**: maps linear luminance (nits) to fixed RGB bands and builds the reference colorbar.
- **`src/analysis/gamut_analysis.py`**: performs geometric testing on the CIE 1931 `(x, y)` diagram to classify pixels inside Rec.709, P3-only, and Rec.2020-only.
- **`src/analysis/rgb_parade.py`**: renders the vectorized logarithmic nit-scale RGB Parade scope with decade gridlines and a `203 nits` diffuse white line.
- **`src/analysis/overlays.py`**: draws heatmap and gamut legends with size scaling (`normal` and `large` 2x) and localization (`pt-br` and `en`).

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
   ```

> **Requirement:** Python 3.10 or higher.

---

### Usage Examples

1. **Basic run:** pass the path to a `.jxr` or 16-bit `.png` image to execute the full analysis pipeline:
   ```bash
   python main.py "image.jxr"
   ```

   Below is a sample `image.jxr` (converted to SDR solely for browser preview):
   ![SDR Preview](screenshots/example_sdr.png)

   If your browser supports, here is the sample in PNG 16-bit HDR format in BT.2100 PQ:
   ![Exemplo HDR](screenshots/example_bt2100_pq.png)

   When processing a `.jxr` image, the script automatically performs the following steps:
   - Computes real HDR metadata (`MaxCLL` and `MaxFALL`) in nits.
   - Converts and exports a **16-bit PNG** (with clean 10-bit quantization and `cICP`/`mDCV`/`cLLI` chunks) using the **BT.2100 PQ** transfer curve (`_bt2100_pq.png`).
   - Generates the **Luminance Heatmap** as an 8-bit PNG (`_heatmap.png`).
   - Generates the **Gamut Analysis** image as an 8-bit PNG (`_gamut_analysis.png`).
   - Generates the **RGB Parade** scope as an 8-bit PNG (`_parade.png`).

2. **Luminance heatmap generated by the script:**
   ![Heatmap](screenshots/example_heatmap.png)

3. **Gamut analysis generated by the script:**
   ![Gamut](screenshots/example_gamut.png)

4. **RGB Parade generated by the script:**
   ![Parade](screenshots/example_parade.png)

#### Advanced example with flags
```bash
python main.py "image.jxr" --convert-to-sdr --tone-mapping mobius --parade-max-nits 1000 --legend-size large --lang en
```

#### CLI Flags Reference

| Flag | Options / Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--eotf` | `auto`, `pq`, `hlg` | `auto` | Transfer function (EOTF) used for `.png` inputs (`.jxr` always uses `pq`). |
| `--hlg-peak-nits` | `float` (nits) | `1000.0` | Reference peak luminance used when decoding HLG images. |
| `--png-output` | `path` | `<file>_bt2100_pq.png` | Output path for the converted BT.2100 PQ PNG (automatically used for `.jxr`). |
| `--convert-to-sdr` | *flag* (boolean) | `False` | Exports a tone-mapped 8-bit SDR PNG (`203 nits` SDR white, automatic `MaxCLL` HDR peak). |
| `--tone-mapping` | `mobius`, `hable`, `reinhard`, `clip` | `mobius` | Tone-mapping curve applied during SDR conversion. |
| `--sdr-output` | `path` | `<file>_sdr.png` | Custom output path for the SDR PNG (always normalized to end with `_sdr.png`). |
| `--heatmap-output` | `path` | `<file>_heatmap.png` | Custom output path for the luminance heatmap. |
| `--gamut-output` | `path` | `<file>_gamut_analysis.png` | Custom output path for the gamut analysis image. |
| `--parade-output` | `path` | `<file>_parade.png` | Custom output path for the RGB Parade scope. |
| `--parade-max-nits` | `float` (`> 0` up to `1000`) | `1000.0` | Maximum peak luminance on the logarithmic RGB Parade scale (in nits). |
| `--legend-size` | `normal`, `large` | `normal` | Legend overlay scale for heatmap and gamut (`large` doubles size for 4K images). |
| `--lang` | `pt-br`, `en` | `pt-br` | Language for graphical overlays and terminal output messages. |