<div align="center">
  <img src="assets/logo.svg" alt="ClipBoard Ninja" width="620" />
  <br /><br />
  <strong>Copiou. Encontrou. Colou.</strong>
  <p>Histórico local de textos e imagens para desktop Linux, com busca e OCR opcional.</p>
  <p><a href="#comece-a-usar">Comece a usar</a> · <a href="#como-funciona">Como funciona</a> · <a href="#privacidade-e-limites">Privacidade</a></p>
  <p><a href="https://github.com/allyxzs/clipboard-ninja/actions/workflows/ci.yml"><img src="https://github.com/allyxzs/clipboard-ninja/actions/workflows/ci.yml/badge.svg" alt="Status do CI" /></a> <img src="https://img.shields.io/badge/version-1.1.0-66f5cb" alt="Versão 1.1.0" /> <img src="https://img.shields.io/badge/Python-3.10%2B-a8a0e9" alt="Python 3.10+" /></p>
</div>

---

## Na sua mesa, não na nuvem

Copie um trecho, depois outro, abra o ClipBoard Ninja e encontre o que precisa. **Ctrl+Shift+V** abre a busca global em X11 quando o atalho estiver disponível. Dê Enter ou duplo clique para devolver o item original à área de transferência; use **Copiar texto** para colar uma transcrição extraída de imagem.

<div align="center"><img src="assets/demo.gif" alt="Demonstração visual do ClipBoard Ninja" width="820" /></div>

## O que a versão 1.1.0 melhora

| Área | Comportamento |
| :--- | :--- |
| **CI restaurado** | O teste de OCR real agora instala Pillow pelo grupo de desenvolvimento. |
| **Idiomas de OCR** | Prefere português e inglês; usa outro idioma de texto instalado quando necessário. Apenas `osd` não habilita OCR. |
| **Imagem restaurada** | Uma imagem inválida no histórico gera aviso e não substitui o clipboard por uma imagem vazia. |
| **Testes portáveis** | A suíte de OCR real usa um idioma disponível no computador, sem exigir português fora do CI. |

### Veja a interface

<table><tr><td width="50%"><img src="assets/print-janela.png" alt="Janela e histórico" /></td><td width="50%"><img src="assets/print-busca.png" alt="Busca filtrada" /></td></tr><tr><td align="center"><sub>Histórico</sub></td><td align="center"><sub>Busca</sub></td></tr></table>

## Comece a usar

### Kali, Debian e Ubuntu

```bash
sudo apt update
sudo apt install python3-pyqt5 python3-xlib tesseract-ocr tesseract-ocr-por tesseract-ocr-eng
git clone https://github.com/allyxzs/clipboard-ninja.git
cd clipboard-ninja
/usr/bin/python3 ninja.py
```

### Ambiente Python isolado

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
clipboard-ninja
```

O Tesseract é um executável do sistema; sem ele, imagens ainda são guardadas, mas o OCR fica indisponível. `clipboard-ninja --help` e `clipboard-ninja --version` funcionam sem abrir a janela.

## Como funciona

```mermaid
flowchart LR
  A[Clipboard] --> B[Captura local]
  B --> C[SQLite]
  B --> D[Tesseract opcional]
  D --> C
  C --> E[Busca e restauração]
```

- Textos e imagens PNG são guardados em SQLite. Uma cópia idêntica volta ao topo, sem duplicar.
- O OCR roda em uma thread separada, em português e inglês quando disponíveis. Imagens sem texto reconhecido continuam no histórico.
- A busca considera texto, tipo e estado do OCR. Resultados com erro de OCR podem ser tentados novamente ao recopiá-los.
- O histórico limita-se a **200 itens** e aproximadamente **64 MiB**. Texto até 1 MB; imagem até 16 megapixels e 8 MB em PNG; até quatro imagens aguardam OCR além da atual.

## Desenvolvimento

```bash
python -m pip install -e '.[dev]'
QT_QPA_PLATFORM=offscreen python -m pytest -q tests/
ruff check ninja.py storage.py hotkey.py tests/
ruff format --check ninja.py storage.py hotkey.py tests/
```

A suíte local passou com **35 testes** em Qt offscreen, incluindo OCR real com Tesseract em inglês. O CI verifica Python 3.10, 3.11 e 3.12 e instala português e inglês. Veja as mudanças por versão no [CHANGELOG.md](CHANGELOG.md).

## Privacidade e limites

O banco fica em `$XDG_DATA_HOME/clipboard-ninja` ou `~/.local/share/clipboard-ninja`. Ele **não é criptografado**: pause a captura antes de copiar senhas. Alguns aplicativos sinalizam conteúdo sensível e são ignorados, mas isso não cobre todos os casos. Limpar o histórico não limpa o clipboard do sistema.

A captura global e o atalho foram feitos para **X11/Xorg**. Em Wayland o atalho fica desativado e a captura entre aplicativos depende do compositor. Com bandeja disponível, fechar a janela mantém o app ativo; encerre pelo menu do ícone. O teste automatizado da interface usa Qt offscreen, sem validar um desktop X11 real.

<div align="center"><sub>Feito por <a href="https://github.com/allyxzs">allyxzs</a> · MIT</sub></div>
