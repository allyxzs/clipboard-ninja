"""Testes do storage.py — execução real sobre SQLite temporário."""

import pytest

from storage import History


def test_add_texto_e_busca_case_insensitive(history):
    history.add("texto", "Senha Secreta XYZ")
    assert [r[2] for r in history.results("xyz")] == ["Senha Secreta XYZ"]
    assert [r[2] for r in history.results("SENHA")] == ["Senha Secreta XYZ"]


def test_busca_cobre_estado(history):
    digest, _ = history.add("imagem", "", b"PNG")
    assert history.results("Lendo imagem")[0][0] is not None
    history.finish(digest, "ola", "OCR concluído")
    assert [r[2] for r in history.results("OCR concluído")] == ["ola"]


def test_dedup_volta_ao_topo(history):
    history.add("texto", "primeiro")
    history.add("texto", "segundo")
    _digest, new = history.add("texto", "primeiro")
    assert new is False
    rows = history.results("")
    assert rows[0][2] == "primeiro"
    assert rows[0][0] == 3  # re-inserido: id novo, no topo
    assert len(rows) == 2


def test_readd_imagem_preserva_ocr(history):
    digest, _ = history.add("imagem", "", b"PNG-BYTES")
    history.finish(digest, "texto do ocr", "OCR concluído")
    _, new = history.add("imagem", "", b"PNG-BYTES")
    assert new is False
    assert history.state(digest) == "OCR concluído"
    row = history.db.execute(
        "SELECT body FROM clips WHERE digest=?", (digest,)
    ).fetchone()
    assert row[0] == "texto do ocr"


def test_cap_200_itens(history):
    for i in range(210):
        history.add("texto", f"item {i}")
    count = history.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0]
    assert count == 200
    oldest = history.db.execute(
        "SELECT body FROM clips ORDER BY id ASC LIMIT 1"
    ).fetchone()[0]
    assert oldest == "item 10"


def test_cap_64mib(history):
    big = b"\x00" * (30 * 1024 * 1024)
    for i in range(3):
        history.add("imagem", "", big + bytes([i]))
    count = history.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0]
    total = history.db.execute("SELECT SUM(length(image)) FROM clips").fetchone()[0]
    assert count == 2
    assert total <= 64 * 1024 * 1024


def test_reabertura_marca_ocr_interrompido(tmp_path):
    path = str(tmp_path / "h.sqlite3")
    h = History(path)
    h.add("imagem", "", b"PNG")
    h.db.close()
    h2 = History(path)
    assert h2.db.execute("SELECT state FROM clips").fetchone()[0] == "OCR interrompido"


def test_finish_e_remove(history):
    digest, _ = history.add("texto", "apagar")
    history.finish(digest, "novo", "Texto")
    row = history.db.execute(
        "SELECT body FROM clips WHERE digest=?", (digest,)
    ).fetchone()
    assert row[0] == "novo"
    ident = history.results("")[0][0]
    history.remove(ident)
    assert history.results("") == []
    history.add("texto", "a")
    history.add("texto", "b")
    history.remove()
    assert history.results("") == []


def test_state_desconhecido_retorna_none(history):
    assert history.state("digest-inexistente") is None


def test_add_rejeita_kind_invalido_e_texto_vazio(history):
    with pytest.raises(ValueError):
        history.add("audio", "x")
    with pytest.raises(ValueError):
        history.add("texto", "   ")
    with pytest.raises(ValueError):
        history.add("texto", "")
