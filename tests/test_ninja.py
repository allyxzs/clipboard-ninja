"""Testes da janela Ninja — Qt offscreen, execução real, OCR por stub."""

from conftest import pump, wait_until
from PyQt5 import QtGui as G
from PyQt5.QtCore import QMimeData

import ninja as ninja_mod


def make_image(color="white", width=200, height=100):
    img = G.QImage(width, height, G.QImage.Format_RGB32)
    img.fill(G.QColor(color))
    return img


def test_janela_abre_com_status_ativo(window):
    win, _store, _qapp = window
    assert win.windowTitle() == "ClipBoard Ninja"
    assert "Captura ativa" in win.status.text()
    assert win.lang == "por+eng"  # stub anuncia por+eng
    assert win.tesseract is True


def test_captura_texto_e_busca(window):
    win, _store, qapp = window
    win.clip.setText("primeiro texto copiado")
    pump(qapp)
    win.clip.setText("segundo texto com PALAVRA-chave")
    pump(qapp)
    assert win.list.count() == 2
    win.find.setText("palavra")
    pump(qapp)
    assert win.list.count() == 1
    assert "PALAVRA" in win.preview.toPlainText()
    win.find.setText("inexistente")
    pump(qapp)
    assert win.list.count() == 0
    assert win.preview.toPlainText() == "Nenhum item nesta busca."


def test_restore_devolve_texto_sem_duplicar(window):
    win, store, qapp = window
    win.clip.setText("texto para restaurar")
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 1
    win.list.setCurrentRow(0)
    win.restore()
    pump(qapp)
    assert win.clip.text() == "texto para restaurar"
    assert "Copiado" in win.status.text()
    # restaurar não recaptura o próprio clipboard
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 1


def test_pausa_bloqueia_captura(window):
    win, store, qapp = window
    win.pause()
    assert win.paused is True
    assert win.pausebtn.text() == "Retomar"
    win.clip.setText("nao deve entrar")
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 0
    win.pause()
    win.clip.setText("deve entrar")
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 1


def test_texto_vazio_e_maior_que_1mb_rejeitados(window):
    win, store, qapp = window
    win.clip.setText("ok")
    pump(qapp)
    win.clip.setText("   ")
    pump(qapp)
    win.clip.setText("x" * 1_000_001)
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 1
    assert "Texto excede 1 MB" in win.status.text()


def test_imagem_grande_demais_rejeitada(window):
    win, store, qapp = window
    win.clip.setImage(make_image(width=5000, height=5000))  # 25 MP > 16 MP
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 0
    assert "muito grande" in win.status.text()


def test_imagem_ocr_com_stub(window):
    win, store, qapp = window
    win.clip.setImage(make_image())
    ok = wait_until(
        qapp,
        lambda: (
            store.db.execute("SELECT state FROM clips").fetchone()[0] == "OCR concluído"
        ),
    )
    assert ok, "OCR não concluiu com o stub"
    row = store.db.execute("SELECT body,state FROM clips").fetchone()
    assert row == ("TEXTO FALSO DO OCR", "OCR concluído")
    assert win.list.count() == 1


def test_fila_cheia_marca_ocr_ocupado(window):
    win, store, qapp = window
    win.queue.extend([("d1", b"1"), ("d2", b"2"), ("d3", b"3"), ("d4", b"4")])
    win.worker = None
    try:
        win.clip.setImage(make_image(color="red"))
        pump(qapp)
    finally:
        win.queue.clear()
    row = store.db.execute("SELECT body,state FROM clips").fetchone()
    assert row == ("", "OCR ocupado")


def test_imagem_duplicada_com_falha_tenta_ocr_de_novo(window):
    win, store, qapp = window
    img = make_image(color="blue")
    win.clip.setImage(img)
    assert wait_until(
        qapp,
        lambda: (
            store.db.execute("SELECT state FROM clips").fetchone()[0] == "OCR concluído"
        ),
    )
    digest = store.db.execute("SELECT digest FROM clips").fetchone()[0]
    store.finish(digest, "", "Falha no OCR")
    win.clip.setText("intervalo")  # garante um dataChanged novo na recaptura
    pump(qapp)
    win.clip.setImage(img)  # mesma imagem: antes, nunca retentava
    assert wait_until(
        qapp,
        lambda: store.state(digest) == "OCR concluído",
        timeout_ms=5000,
    )


def test_hint_de_gerenciador_de_senhas_ignorado(window):
    win, store, qapp = window
    mime = QMimeData()
    mime.setText("senha-secreta-123")
    mime.setData("application/x-kde-passwordManagerHint", b"1")
    win.clip.setMimeData(mime)
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 0


def test_excluir_e_operacoes_sem_selecao_nao_quebram(window):
    win, store, qapp = window
    win.clip.setText("para excluir")
    pump(qapp)
    win.list.setCurrentRow(0)
    win.delete()
    pump(qapp)
    assert store.db.execute("SELECT COUNT(*) FROM clips").fetchone()[0] == 0
    win.find.setText("zzzz-nada")
    pump(qapp)
    win.restore()  # sem seleção: não faz nada, não quebra
    win.detail()
    win.delete()


def test_reader_falha_nao_salva_texto_parcial(qapp, failing_tesseract):
    got = []
    reader = ninja_mod.Reader("abc", b"fake-png", "por+eng")
    reader.done.connect(lambda d, b, s: got.append((d, b, s)))
    reader.start()
    assert wait_until(qapp, lambda: len(got) == 1)
    reader.wait()
    assert got == [("abc", "", "Falha no OCR")]


def test_sem_tesseract_marca_indisponivel_sem_thread(qapp, tmp_path, no_tesseract):
    from storage import History

    store = History(str(tmp_path / "history.sqlite3"))
    win = ninja_mod.Ninja(qapp, store)
    try:
        assert win.tesseract is False
        win.clip.setImage(make_image())
        pump(qapp)
        row = store.db.execute("SELECT body,state FROM clips").fetchone()
        assert row == ("", "OCR indisponível")
        assert win.worker is None
    finally:
        win.close()


def test_restore_imagem_sem_texto_avisa(window):
    win, store, qapp = window
    _digest, _ = store.add("imagem", "", b"PNG-SEM-OCR")
    win.refresh()
    assert win.list.count() == 1
    win.list.setCurrentRow(0)
    win.restore(text_only=True)
    pump(qapp)
    assert "ainda não tem texto reconhecido" in win.status.text()


def test_tesseract_sem_idiomas_nao_inicia_ocr(
    qapp, tmp_path, fake_tesseract, monkeypatch
):
    from storage import History

    monkeypatch.setattr(
        ninja_mod.subprocess,
        "check_output",
        lambda *args, **kwargs: "List of available languages (1):\nosd\n",
    )
    store = History(str(tmp_path / "history.sqlite3"))
    win = ninja_mod.Ninja(qapp, store)
    try:
        assert win.tesseract is False
        win.clip.setImage(make_image(color="green"))
        pump(qapp)
        assert (
            store.db.execute("SELECT state FROM clips").fetchone()[0]
            == "OCR indisponível"
        )
    finally:
        win.close()


def test_tesseract_usa_idioma_instalado(qapp, tmp_path, fake_tesseract, monkeypatch):
    from storage import History

    monkeypatch.setattr(
        ninja_mod.subprocess,
        "check_output",
        lambda *args, **kwargs: "List of available languages (1):\nfra\n",
    )
    win = ninja_mod.Ninja(qapp, History(str(tmp_path / "history.sqlite3")))
    try:
        assert win.tesseract is True
        assert win.lang == "fra"
    finally:
        win.close()


def test_imagem_corrompida_nao_substitui_clipboard(window):
    win, store, qapp = window
    store.add("imagem", "", b"nao-e-um-png")
    win.refresh()
    win.restore()
    pump(qapp)
    assert "Imagem inválida" in win.status.text()
