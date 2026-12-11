#!/usr/bin/env python3
"""Instala o Anki Audio Generator e o que ele precisa para rodar.

Detecta o sistema (Termux/Android, Linux, macOS ou Windows), cria o
ambiente virtual, instala as bibliotecas do ``requirements.txt``, confere
o ffmpeg e, no Termux, baixa o AnkiconnectAndroid e abre o instalador.

Uso:
    python instalar.py              # instala tudo que falta
    python instalar.py --simular    # só mostra o que faria
    python instalar.py --sem-ffmpeg --sem-ankiconnect
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VENV = RAIZ / ".venv"
REQUISITOS = RAIZ / "requirements.txt"
URL_ANKICONNECT = (
    "https://api.github.com/repos/KamWithK/AnkiconnectAndroid/releases/latest"
)
PAGINA_ANKICONNECT = "https://github.com/KamWithK/AnkiconnectAndroid/releases/latest"


class ErroInstalacao(Exception):
    """Falha que o usuário pode resolver, com uma dica do que fazer."""

    def __init__(self, mensagem, dica=""):
        super().__init__(mensagem)
        self.dica = dica


def falar(texto=""):
    print(texto, flush=True)


def titulo(texto):
    falar()
    falar(f"== {texto} ==")


def rodar(comando, simular=False, dica="", silencioso=False):
    """Executa um comando e para com uma dica amigável se ele falhar."""
    falar("$ " + " ".join(str(parte) for parte in comando))
    if simular:
        return
    try:
        resultado = subprocess.run(
            [str(parte) for parte in comando],
            capture_output=silencioso,
            text=True,
        )
    except FileNotFoundError as e:
        raise ErroInstalacao(
            f"Não encontrei o programa '{comando[0]}'.", dica
        ) from e
    if resultado.returncode != 0:
        saida = (resultado.stderr or resultado.stdout or "").strip()
        raise ErroInstalacao(
            f"O comando falhou (código {resultado.returncode}).\n{saida}", dica
        )


def e_termux():
    return bool(os.environ.get("TERMUX_VERSION")) or "com.termux" in os.environ.get(
        "PREFIX", ""
    )


def nome_do_sistema():
    if e_termux():
        return "Termux (Android)"
    if sys.platform.startswith("win"):
        return "Windows"
    if sys.platform == "darwin":
        return "macOS"
    return f"Linux ({platform.platform()})"


def python_do_venv():
    if sys.platform.startswith("win"):
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def conferir_python():
    if sys.version_info < (3, 9):
        raise ErroInstalacao(
            f"O Python {sys.version.split()[0]} é antigo demais.",
            "Instale o Python 3.9 ou mais novo e rode de novo.",
        )
    falar(f"Python {sys.version.split()[0]} em {sys.executable}")


def criar_venv(simular):
    titulo("Ambiente virtual")
    if python_do_venv().exists():
        falar(f"Já existe: {VENV}")
        return python_do_venv()
    dica = (
        "No Debian/Ubuntu instale o pacote python3-venv "
        "(sudo apt install python3-venv) e rode de novo."
    )
    rodar([sys.executable, "-m", "venv", VENV], simular=simular, dica=dica)
    return python_do_venv()


def instalar_bibliotecas(python, simular):
    titulo("Bibliotecas do Python")
    if not REQUISITOS.exists():
        raise ErroInstalacao(f"Não encontrei {REQUISITOS}.")
    rodar(
        [python, "-m", "pip", "install", "--upgrade", "pip"],
        simular=simular,
        dica="Confira a conexão com a internet.",
    )
    rodar(
        [python, "-m", "pip", "install", "-r", REQUISITOS],
        simular=simular,
        dica="Confira a conexão com a internet e rode de novo.",
    )


def comando_para_ffmpeg():
    """Devolve o comando que instala o ffmpeg neste sistema, ou None."""
    if e_termux():
        return ["pkg", "install", "-y", "ffmpeg"]
    if sys.platform == "darwin":
        return ["brew", "install", "ffmpeg"] if shutil.which("brew") else None
    if sys.platform.startswith("win"):
        return (
            ["winget", "install", "--id", "Gyan.FFmpeg", "-e", "--accept-source-agreements",
             "--accept-package-agreements"]
            if shutil.which("winget")
            else None
        )
    if shutil.which("apt-get"):
        return ["apt-get", "install", "-y", "ffmpeg"]
    if shutil.which("dnf"):
        return ["dnf", "install", "-y", "ffmpeg"]
    if shutil.which("pacman"):
        return ["pacman", "-S", "--noconfirm", "ffmpeg"]
    if shutil.which("zypper"):
        return ["zypper", "install", "-y", "ffmpeg"]
    return None


def conferir_ffmpeg(simular):
    titulo("ffmpeg")
    achado = shutil.which("ffmpeg")
    if achado:
        falar(f"Já instalado: {achado}")
        return
    comando = comando_para_ffmpeg()
    dica_manual = (
        "Instale o ffmpeg à mão: https://ffmpeg.org/download.html. "
        "Só os cards Cloze precisam dele."
    )
    if not comando:
        raise ErroInstalacao(
            "Não encontrei o ffmpeg e não sei como instalar neste sistema.", dica_manual
        )
    if (
        not e_termux()
        and not sys.platform.startswith("win")
        and hasattr(os, "geteuid")
        and os.geteuid() != 0
    ):
        comando = ["sudo"] + comando
    falar("Instalando o ffmpeg (pode pedir a senha do sistema).")
    rodar(comando, simular=simular, dica=dica_manual)
    if not simular and not shutil.which("ffmpeg"):
        raise ErroInstalacao(
            "O ffmpeg ainda não aparece no PATH. Abra um terminal novo e rode "
            "de novo.",
            dica_manual,
        )


def pasta_de_download():
    downloads = Path.home() / "storage" / "downloads"
    if downloads.is_dir():
        return downloads
    return Path(os.environ.get("PREFIX", "/tmp")) / "tmp"


def baixar_ankiconnect(simular):
    titulo("AnkiconnectAndroid")
    falar("Esse app é de terceiros. Ele faz o papel do AnkiConnect no celular.")
    if simular:
        falar(f"Baixaria o APK de {URL_ANKICONNECT} e abriria o instalador.")
        return
    pedido = urllib.request.Request(
        URL_ANKICONNECT, headers={"User-Agent": "anki-audio-generator"}
    )
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            dados = json.load(resposta)
    except Exception as e:  # noqa: BLE001 -- qualquer falha cai na dica
        raise ErroInstalacao(
            f"Não consegui consultar a página de downloads ({e}).",
            f"Baixe o APK à mão em {PAGINA_ANKICONNECT}.",
        ) from e
    apk = next(
        (item for item in dados.get("assets", []) if item["name"].endswith(".apk")),
        None,
    )
    if not apk:
        raise ErroInstalacao(
            "A última versão não tem arquivo .apk.",
            f"Baixe o APK à mão em {PAGINA_ANKICONNECT}.",
        )
    destino = pasta_de_download() / apk["name"]
    falar(f"Baixando {apk['name']}...")
    try:
        with urllib.request.urlopen(apk["browser_download_url"], timeout=120) as resposta:
            destino.write_bytes(resposta.read())
    except Exception as e:  # noqa: BLE001 -- qualquer falha cai na dica
        raise ErroInstalacao(
            f"O download falhou ({e}).", f"Baixe o APK à mão em {PAGINA_ANKICONNECT}."
        ) from e
    falar(f"Salvo em {destino}")
    if not shutil.which("termux-open"):
        falar("Abra o arquivo pelo app de arquivos e toque em instalar.")
        return
    falar("Abrindo o instalador. Permita a instalação desta fonte quando o Android pedir.")
    rodar(["termux-open", destino], dica="Abra o arquivo pelo app de arquivos.")


def instrucoes_finais(python, simular):
    titulo("Pronto")
    if simular:
        falar("Simulação: nada foi instalado.")
    falar("Abra a interface com:")
    falar(f"  {python} main.py --gui")
    falar()
    if e_termux():
        falar("No celular, antes de gerar áudios:")
        falar("  1. Abra o AnkiDroid.")
        falar("  2. Abra o AnkiconnectAndroid e toque em 'start service'.")
    else:
        falar("Antes de gerar áudios, abra o Anki com o add-on AnkiConnect ligado.")


def main():
    parser = argparse.ArgumentParser(description="Instala o Anki Audio Generator.")
    parser.add_argument("--simular", action="store_true", help="só mostra o que faria")
    parser.add_argument("--sem-ffmpeg", action="store_true", help="não mexe no ffmpeg")
    parser.add_argument(
        "--sem-ankiconnect", action="store_true", help="não baixa o AnkiconnectAndroid"
    )
    args = parser.parse_args()

    falar(f"Sistema: {nome_do_sistema()}")
    try:
        conferir_python()
        python = criar_venv(args.simular)
        instalar_bibliotecas(python, args.simular)
        if not args.sem_ffmpeg:
            conferir_ffmpeg(args.simular)
        if e_termux() and not args.sem_ankiconnect:
            baixar_ankiconnect(args.simular)
        instrucoes_finais(python, args.simular)
    except ErroInstalacao as e:
        falar()
        falar(f"ERRO: {e}")
        if e.dica:
            falar(f"DICA: {e.dica}")
        return 1
    except KeyboardInterrupt:
        falar("\nCancelado.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
