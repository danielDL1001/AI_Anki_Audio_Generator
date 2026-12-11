#!/bin/sh
# Roda DENTRO do container de Dockerfile.windows (Wine + PyInstaller).
# Não precisa de Windows: gera dist/Anki_Audio_Generator.exe no repositório.
set -eu

cd /src

wine pip install --no-cache-dir --upgrade pip
wine pip install --no-cache-dir -r requirements.txt

# PyInstaller roda como programa do Windows dentro do Wine. O caminho do
# ffmpeg precisa estar no formato do Windows (Z: é o / do Linux).
FFMPEG_WIN='Z:\opt\ffmpeg-win'

wine python -m PyInstaller \
    --clean \
    --noconfirm \
    --onefile \
    --console \
    --name Anki_Audio_Generator \
    --collect-all edge_tts \
    --add-binary "${FFMPEG_WIN}\\ffmpeg.exe;." \
    --add-binary "${FFMPEG_WIN}\\ffprobe.exe;." \
    main.py

test -f dist/Anki_Audio_Generator.exe
echo "OK: dist/Anki_Audio_Generator.exe"
