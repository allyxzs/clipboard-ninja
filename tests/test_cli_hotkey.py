"""Testes do hotkey.py e da CLI — sem servidor X11 no ambiente de teste."""

import os
import subprocess
import sys
import time

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NINJA = os.path.join(REPO, "ninja.py")


def test_register_sem_display_levanta_runtimeerror(qapp):
    import hotkey

    assert "DISPLAY" not in os.environ or not os.environ["DISPLAY"]
    with pytest.raises(RuntimeError, match="X11"):
        hotkey.register(qapp, lambda: None)


def _env(tmp_path):
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["XDG_DATA_HOME"] = str(tmp_path)
    env.pop("DISPLAY", None)
    return env


def test_cli_version(tmp_path):
    p = subprocess.run(
        [sys.executable, NINJA, "--version"],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
        env=_env(tmp_path),
    )
    assert p.returncode == 0
    assert p.stdout.strip() == "clipboard-ninja 1.0.0"


def test_cli_help_nao_abre_gui(tmp_path):
    p = subprocess.run(
        [sys.executable, NINJA, "--help"],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
        env=_env(tmp_path),
    )
    assert p.returncode == 0
    assert "clipboard-ninja" in p.stdout
    assert "usage:" in p.stdout


def test_cli_arg_invalido_sai_com_erro(tmp_path):
    p = subprocess.run(
        [sys.executable, NINJA, "--banana"],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
        env=_env(tmp_path),
    )
    assert p.returncode == 2
    assert "unrecognized arguments" in p.stderr


def test_segunda_instancia_sai_com_mensagem(tmp_path):
    env = _env(tmp_path)
    first = subprocess.Popen(
        [sys.executable, NINJA],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        lock = tmp_path / "clipboard-ninja" / "session.lock"
        deadline = time.time() + 15
        while not lock.exists() and time.time() < deadline:
            time.sleep(0.1)
        assert lock.exists(), "primeira instância não criou o lock"
        assert first.poll() is None, "primeira instância morreu antes da hora"
        second = subprocess.run(
            [sys.executable, NINJA],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
            env=env,
        )
        assert second.returncode == 1
        assert "já está em execução" in second.stderr
    finally:
        first.terminate()
        try:
            first.wait(timeout=5)
        except subprocess.TimeoutExpired:
            first.kill()


def test_versao_do_pyproject_confere_com_o_modulo():
    import re

    import ninja as ninja_mod

    with open(os.path.join(REPO, "pyproject.toml"), encoding="utf-8") as f:
        text = f.read()
    match = re.search(r'^version = "([^"]+)"', text, re.MULTILINE)
    assert match is not None
    assert match.group(1) == ninja_mod.__version__ == "1.0.0"
