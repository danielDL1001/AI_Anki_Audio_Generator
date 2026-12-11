# Imagem para rodar o script no Linux/macOS/Windows com Docker.
# O ffmpeg já vai incluído (o pydub precisa dele nos cards Cloze).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    CONFIG_FILE=/data/anki_tts_config.json

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py teste_audio.py ./

# A configuração fica num volume para não se perder ao sair do container.
RUN mkdir -p /data
VOLUME ["/data"]

# O script é interativo: use `docker run -it` (ou `docker compose run --rm`).
# O AnkiConnect roda no computador, fora do container: passe o endereço em
# ANKICONNECT_URL (veja o README).
CMD ["python", "main.py"]
