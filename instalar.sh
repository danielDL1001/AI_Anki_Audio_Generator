#!/bin/sh
# Instala o Anki Audio Generator e o que ele precisa.
# Uso: sh instalar.sh   (ou: ./instalar.sh)
cd "$(dirname "$0")" || exit 1
exec python3 instalar.py "$@"
