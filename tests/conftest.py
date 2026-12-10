"""Fixtures: Qt offscreen, stub de tesseract e janela Ninja real."""

import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from PyQt5 import QtWidgets as W

TESSERACT_STUB = """#!/bin/sh
if [ "$1" = "--list-langs" ]; then
  printf 'List of available languages (3):\\neng\\npor\\n'
  exit 0
fi
cat >/dev/null
printf 'TEXTO FALSO DO OCR\\n'
"""

TESSERACT_FAIL_STUB = """#!/bin/sh
if [ "$1" = "--list-langs" ]; then
  printf 'List of available languages (3):\\neng\\npor\\n'
  exit 0
fi
cat >/dev/null
printf 'texto parcial que nao deve ser salvo'
exit 1
"""


def _write_stub(path, content):
    path.write_text(content)
    path.chmod(0o755)


@pytest.fixture(scope="session")
def qapp():
    app = W.QApplication.instance() or W.QApplication([])
    yield app


@pytest.fixture()
def fake_tesseract(tmp_path, monkeypatch):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _write_stub(bindir / "tesseract", TESSERACT_STUB)
    monkeypatch.setenv("PATH", str(bindir) + ":" + os.environ["PATH"])
    return bindir


@pytest.fixture()
def failing_tesseract(tmp_path, monkeypatch):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _write_stub(bindir / "tesseract", TESSERACT_FAIL_STUB)
    monkeypatch.setenv("PATH", str(bindir) + ":" + os.environ["PATH"])
    return bindir


@pytest.fixture()
def no_tesseract(tmp_path, monkeypatch):
    bindir = tmp_path / "emptybin"
    bindir.mkdir()
    monkeypatch.setenv("PATH", str(bindir))
    return bindir


@pytest.fixture()
def history(tmp_path):
    from storage import History

    return History(str(tmp_path / "history.sqlite3"))


@pytest.fixture()
def window(qapp, tmp_path, fake_tesseract):
    """Janela Ninja real, com OCR de stub e banco temporário."""
    import ninja as ninja_mod
    from storage import History

    store = History(str(tmp_path / "history.sqlite3"))
    win = ninja_mod.Ninja(qapp, store)
    yield win, store, qapp
    win.close()


def pump(qapp, ms=400):
    end = time.time() + ms / 1000
    while time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)


def wait_until(qapp, condition, timeout_ms=5000):
    end = time.time() + timeout_ms / 1000
    while time.time() < end:
        qapp.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return condition()
