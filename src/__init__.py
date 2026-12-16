"""Interface gráfica (web local) do Anki TTS.

Módulos:

- ``engine``: núcleo. Reaproveita o ``main.py`` como biblioteca.
- ``server``: servidor HTTP local (``http.server``) com a API em JSON.
- ``gui``:    abre o servidor e o navegador.

Só usa a biblioteca padrão do Python, então roda no Windows, no Linux,
no macOS e no Termux/Android, sem tkinter e sem instalar nada a mais.
"""
