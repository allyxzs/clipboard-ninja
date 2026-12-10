# ClipBoard Ninja v1.0.0

[![CI](https://github.com/allyxzs/clipboard-ninja/actions/workflows/ci.yml/badge.svg)](https://github.com/allyxzs/clipboard-ninja/actions)
[![Python 3.10 | 3.11 | 3.12](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-brightgreen.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Histórico de textos e imagens para desktop Linux. Copie um trecho, depois outra coisa, pressione **Ctrl+Shift+V**, busque uma palavra e dê Enter para copiar o item original. Use Ctrl+V no destino. Para extrair uma frase de uma captura de tela, copie a imagem e aguarde o OCR. Use **Copiar texto** no resultado.

> **v1.0.0 é a primeira versão numerada** (código sem versão desde 2026-11-22). O que mudou de verdade — tudo verificado rodando o código, nada afirmado sem medir — está no [CHANGELOG.md](CHANGELOG.md). Resumo: `--help`/`--version` de verdade, imagem com OCR falho tenta de novo ao ser recopiado, busca agora acha estados (`OCR concluído`), OCR com falha não guarda mais texto parcial, 32 testes e CI.

![Demonstração](assets/demo.gif)

## Instalar

### No Kali / Debian / Ubuntu (recomendado)

```bash
sudo apt update
sudo apt install python3-pyqt5 python3-xlib tesseract-ocr tesseract-ocr-por tesseract-ocr-eng
git clone https://github.com/allyxzs/clipboard-ninja.git
cd clipboard-ninja
/usr/bin/python3 ninja.py
```

### Via pip (qualquer distro com Python 3.10+)

```bash
git clone https://github.com/allyxzs/clipboard-ninja.git
cd clipboard-ninja
pip install -e .
clipboard-ninja
```

O Tesseract continua sendo um binário do sistema: sem ele instalado, as imagens são guardadas mas o OCR fica como `OCR indisponível`.

Use a sessão **X11/Xorg** para captura global e atalho. O programa começa com a janela visível. Com bandeja disponível, fechar a janela mantém a captura ativa. Use **Sair** no ícone N para encerrar. Sem bandeja, fechar a janela encerra o app. Em Wayland a captura entre aplicativos depende do compositor e o atalho global desta versão fica desativado. Se Ctrl+Shift+V estiver ocupado pelo ambiente, libere essa combinação ou abra pelo painel.

```bash
clipboard-ninja --version   # clipboard-ninja 1.0.0
clipboard-ninja --help      # ajuda, sem abrir a janela
```

## Recursos e limites

- Busca local no conteúdo, no tipo e no estado das transcrições das imagens. Duplo clique ou Enter copia o original.
- Imagens são guardadas em PNG e lidas pelo Tesseract em português e inglês, conforme idiomas instalados. OCR não bloqueia a busca. Imagens sem texto continuam disponíveis para copiar. Se o OCR falhar ou a fila lotar, copiar a imagem de novo tenta outra vez.
- O histórico sobrevive ao reinício. Até 200 itens, com limite aproximado de 64 MiB de conteúdo. Itens idênticos voltam ao topo. Captura formatos de texto e imagem da área de transferência padrão, não a seleção primária do mouse.
- Texto até 1 MB e imagem até 16 megapixels e 8 MB em PNG. Até quatro imagens aguardam OCR além da atual. Se a fila lotar, a imagem é salva sem transcrição.
- Não envia conteúdo a servidores. O arquivo SQLite fica em `$XDG_DATA_HOME/clipboard-ninja` ou `~/.local/share/clipboard-ninja`. O banco **não é criptografado**. Pause antes de copiar senhas ou outros segredos. Nem todos os aplicativos sinalizam conteúdo sensível. Limpar o histórico não limpa o clipboard do sistema.
- Segunda instância não abre: mostra `ClipBoard Ninja já está em execução.` e sai.

![Janela com histórico](assets/print-janela.png)
![Busca filtrada](assets/print-busca.png)
![Testes](assets/print-testes.png)

## Desenvolvimento e testes

```bash
python -m venv .venv && .venv/bin/pip install -e .[dev]
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/ -v
.venv/bin/python -m ruff check ninja.py storage.py hotkey.py tests/
.venv/bin/python -m ruff format --check ninja.py storage.py hotkey.py tests/
```

Os testes rodam sem monitor (`QT_QPA_PLATFORM=offscreen`) e usam um stub de `tesseract` no PATH; os 2 testes de OCR real são pulados sem o binário e rodam no CI, que instala o Tesseract via apt. Resultado medido aqui: **30 passed, 2 skipped**.

## Limites honestos

- **OCR com o Tesseract real e atalho global ao vivo não foram testados** no ambiente de desenvolvimento (sem binário `tesseract` e sem servidor X11): o OCR foi exercido com um stub e o atalho, com a falha de conexão medida. O CI instala o Tesseract e roda o OCR real sobre uma imagem gerada.
- **A janela nunca foi vista ao vivo num desktop Linux**: a GUI foi exercida em Qt offscreen e as capturas acima são renders reais dessa execução, não de uma sessão X11.
- Instalação via `apt` no Kali não foi executada aqui — o `pip install` foi verificado; o `apt install` segue a lista de pacotes acima.
- O banco não é criptografado e o app é X11: em Wayland não há atalho global.
