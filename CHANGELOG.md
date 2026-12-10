# Changelog — ClipBoard Ninja

## v1.1.0 — 2026-12-10

- CI: adiciona Pillow às dependências de desenvolvimento, exigida pelo teste com Tesseract real.
- OCR: escolhe um idioma de texto instalado e não ativa o processamento quando só `osd` está disponível.
- Restauração: rejeita imagens corrompidas no histórico antes de substituir o clipboard.
- Testes: tornam a verificação do idioma portátil e cobrem ausência de idioma, fallback e imagem inválida; 35 testes passaram localmente.
- README: nova identidade visual, instruções atualizadas e limites claros.

## v1.0.0 — 2026-12-10 (primeira versão numerada)

Super update medido sobre o código sem versão de 2026-11-22. Antes: 0 testes,
sem CI, sem `pyproject.toml`/`requirements.txt`, sem licença, sem `--help` nem
`--version`. Depois: 32 testes (30 passando; 2 de OCR real pulados aqui por
falta do binário `tesseract`, rodando no CI), CI no GitHub Actions,
empacotamento com `pip install -e .` e comando `clipboard-ninja`.

### Bugs medidos e corrigidos

- **CLI inexistente**: `ninja.py --help`, `--version` e até `--banana` lançavam a
  janela gráfica e ficavam presos (timeout de 6 s sem imprimir nada). Agora há
  `argparse`: `--help` mostra a ajuda e `--version` imprime
  `clipboard-ninja 1.0.0` e sai com código 0, sem abrir a GUI.
- **Imagem duplicada com OCR falho nunca tentava de novo**: copiar de novo uma
  imagem cujo OCR tinha falhado (`Falha no OCR`, `OCR ocupado`,
  `OCR indisponível`, `OCR interrompido`) não enfileirava outro OCR — o estado
  de falha ficava para sempre. Agora a recaptura re-enfileira o OCR nesses
  estados (e continua sem reprocessar imagens com OCR concluído ou sem texto).
- **Busca não achava estados**: buscar `OCR concluído` ou `Lendo imagem`
  retornava 0 itens porque só corpo e tipo eram buscados. Agora o estado
  também entra na busca.
- **OCR com falha guardava texto parcial**: quando o Tesseract saía com código
  diferente de zero, a saída parcial era salva como se fosse transcrição, com
  estado `Falha no OCR`. Agora falha guarda corpo vazio.
- **Tesseract ausente gerava thread inútil por imagem**: sem o binário, cada
  imagem copiada criava um `Reader` que falhava na hora. Agora a falta do
  Tesseract é detectada uma vez na abertura e a imagem já nasce com estado
  `OCR indisponível`, sem thread.
- **Ruff com 6 erros e 3 arquivos sem formatação**: imports fora de ordem,
  `subprocess.run` sem `check` explícito, `except Exception` genérico no
  atalho, variável `cur` sem uso em `storage.py` e shebang sem permissão de
  execução. Tudo corrigido; `ruff check` e `ruff format --check` limpos.
- **Falha no atalho sem X11 virava exceção genérica**: `hotkey.register`
  deixava escapar `DisplayNameError` do Xlib. Agora traduz para
  `RuntimeError` com mensagem clara e a janela degrada para o aviso
  "Atalho indisponível ou ocupado".

### Endurecimento medido (sem mudar comportamento)

- `History.add` agora rejeita `kind` desconhecido e texto vazio
  (a interface já filtrava texto vazio antes de chamar).
- Limites de captura viraram constantes nomeadas em `ninja.py`
  (`MAX_TEXT_BYTES`, `MAX_IMAGE_PIXELS`, `MAX_IMAGE_BYTES`, `MAX_OCR_QUEUE`).
- `.gitignore` passa a cobrir `dist/`, `build/`, `*.egg-info/`,
  `.pytest_cache/` e `.ruff_cache/`.

### Verificado por execução (não afirmado sem medir)

- `storage`: dedup volta ao topo, cap de 200 itens, cap de 64 MiB,
  reabertura marca `OCR interrompido`, busca, `finish` e `remove`.
- GUI em Qt offscreen (sem monitor): captura de texto e de imagem, busca,
  restaurar, pausar, excluir, rejeição de texto > 1 MB e imagem > 16 MP,
  hint de gerenciador de senhas ignorado, lock de instância única (a 2ª
  instância sai com código 1 e a mensagem `ClipBoard Ninja já está em execução.`).
- OCR testado com um stub de `tesseract` no PATH (o binário real não existe
  nesta máquina): texto transcrito, falha com saída parcial, fila cheia
  (`OCR ocupado`) e retry de imagem duplicada.

### Não verificado (limites honestos)

- **OCR com o Tesseract real** (binário ausente no ambiente de teste).
- **Atalho global Ctrl+Shift+V ao vivo** e ícone de bandeja (sem servidor X11
  nem desktop no ambiente de teste).
- **Janela ao vivo num desktop Linux** — a GUI foi exercida em Qt offscreen,
  não vista por um olho humano numa sessão X11 real.
- Instalação via `apt` no Kali (`python3-pyqt5`, `tesseract-ocr`) — o
  `pip install` foi verificado, o `apt install` não.
