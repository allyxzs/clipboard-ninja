"""Teste de OCR com o Tesseract real, quando ele existe.

Pulando (skip) quando não há binário `tesseract` ou fonte DejaVu: o CI
instala ambos via apt, então lá o teste roda de verdade; localmente, sem
Tesseract, ele é pulado e o OCR continua coberto pelo stub em test_ninja.py.
"""

import glob
import io
import shutil
import subprocess

import pytest
from conftest import wait_until

import ninja as ninja_mod

pytestmark = pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="tesseract não instalado"
)


def _dejavu_font():
    fonts = glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True)
    return fonts[0] if fonts else None


def test_ocr_real_com_tesseract(qapp):
    font_path = _dejavu_font()
    if font_path is None:
        pytest.skip("fonte DejaVuSans não encontrada")
    langs = subprocess.run(
        ["tesseract", "--list-langs"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    ).stdout
    lang = "+".join(x for x in ("por", "eng") if x in langs.splitlines()) or "eng"

    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (600, 120), "white")
    draw = ImageDraw.Draw(img)
    draw.text(
        (20, 20), "OLA MUNDO 123", fill="black", font=ImageFont.truetype(font_path, 48)
    )
    buf = io.BytesIO()
    img.save(buf, "PNG")
    png = buf.getvalue()

    got = []
    reader = ninja_mod.Reader("real", png, lang)
    reader.done.connect(lambda d, b, s: got.append((d, b, s)))
    reader.start()
    assert wait_until(qapp, lambda: len(got) == 1, timeout_ms=30000)
    reader.wait()
    assert got[0][0] == "real"
    assert got[0][2] == "OCR concluído", f"estado inesperado: {got[0]}"
    assert "OLA" in got[0][1].upper(), f"OCR não leu o texto: {got[0][1]!r}"


def test_tesseract_real_lista_por_e_eng():
    langs = subprocess.run(
        ["tesseract", "--list-langs"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    ).stdout
    assert "por" in langs.splitlines()
    assert "eng" in langs.splitlines()
