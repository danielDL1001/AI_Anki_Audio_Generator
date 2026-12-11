"""Abre a interface gráfica do Anki TTS.

Uso:

    python main.py --gui          # atalho
    python -m src.gui             # direto

A interface é uma página web servida em 127.0.0.1; o navegador padrão
abre sozinho. Nada de tkinter: assim funciona também no Termux/Android.

Variáveis de ambiente:

    GUI_HOST   endereço do servidor (padrão 127.0.0.1; use 0.0.0.0 no Docker)
    GUI_PORT   porta (padrão 8000; se estiver ocupada, tenta a seguinte)
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import webbrowser

try:
    from . import server
except ImportError:  # executado como script solto
    import server  # type: ignore[no-redef]


def _abrir_navegador(url):
    """Abre a URL no navegador. No Termux usa o termux-open-url."""

    if os.environ.get("GUI_NO_BROWSER"):
        return

    try:
        if subprocess.run(
            ["which", "termux-open-url"],
            capture_output=True,
            check=False,
        ).returncode == 0:
            subprocess.run(
                ["termux-open-url", url],
                capture_output=True,
                check=False,
            )
            return
    except Exception:
        pass

    try:
        webbrowser.open(url)
    except Exception:
        pass


def main(host=None, porta=None, abrir=True):
    host = host or os.environ.get("GUI_HOST", "127.0.0.1")

    try:
        porta = int(porta or os.environ.get("GUI_PORT", "8000"))
    except ValueError:
        porta = 8000

    servidor = server.criar_servidor(host, porta)
    porta_real = servidor.server_address[1]

    mostrar = "127.0.0.1" if host in ("0.0.0.0", "", "::") else host
    url = f"http://{mostrar}:{porta_real}/"

    print("\n" + "=" * 60)
    print("ANKI TTS - INTERFACE GRÁFICA")
    print("=" * 60)
    print(f"\nAbrindo: {url}")
    print("Deixe esta janela aberta. Ctrl+C encerra.\n")

    if abrir:
        threading.Timer(0.8, _abrir_navegador, args=(url,)).start()

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        servidor.server_close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
