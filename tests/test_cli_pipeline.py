"""Testes de integração de linha de comando (CLI) e edge cases de arquivo."""

import numpy as np
import pytest
import sys

import main as cli_main
from src.io_hdr.image_loader import load_hdr_image


def test_invalid_inputs():
    with pytest.raises(FileNotFoundError):
        load_hdr_image("arquivo_que_nao_existe.png", lang="en")

    with pytest.raises(ValueError):
        # Extensão inválida em arquivo existente
        import tempfile, pathlib
        with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
            load_hdr_image(pathlib.Path(tmp.name), lang="en")


def test_cli_rejects_invalid_parade_max_nits(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py", "dummy.png", "--parade-max-nits", "15000", "--lang", "en"])
    with pytest.raises(SystemExit) as exc:
        cli_main.main()
    assert exc.value.code != 0


def test_cli_full_pipeline_with_mocked_jxr(tmp_path, monkeypatch):
    fake_jxr = tmp_path / "captura.jxr"
    fake_jxr.write_bytes(b"FAKE")

    # Cena simples 32x32 em scRGB linear
    scrgb = np.full((32, 32, 3), 1.0, dtype=np.float64)  # 80 nits
    scrgb[0:8, 0:8] = 10.0  # 800 nits
    monkeypatch.setattr("src.io_hdr.image_loader.load_jxr_scrgb", lambda path, lang="pt-br": scrgb)

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            str(fake_jxr),
            "--convert-to-sdr",
            "--tone-mapping", "mobius",
            "--legend-size", "large",
            "--lang", "en",
            "--parade-max-nits", "1000",
        ],
    )
    cli_main.main()

    assert (tmp_path / "captura_bt2100_pq.png").exists()
    assert (tmp_path / "captura_sdr.png").exists()
    assert (tmp_path / "captura_heatmap.png").exists()
    assert (tmp_path / "captura_gamut_analysis.png").exists()
    assert (tmp_path / "captura_parade.png").exists()

def test_cli_help_respects_lang(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--lang", "en", "--help"])
    with pytest.raises(SystemExit) as exc:
        cli_main.main()
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "HDR Analyzer" in out
    assert "Maximum RGB Parade scale peak" in out
    assert "Arquivo HDR" not in out