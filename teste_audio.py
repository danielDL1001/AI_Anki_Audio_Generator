import asyncio
import edge_tts
import tempfile
import os

texto = "Esse é um áudio teste em português brasileiro."  # Texto teste para gerar o áudio
VOICE = os.environ.get("VOICE", "pt-BR-FranciscaNeural")  # Aqui pode alterar para outra voz disponível


async def falar():
    # Cria arquivo temporário
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_audio:
        caminho = temp_audio.name

    # Gera voz
    communicate = edge_tts.Communicate(
        text=texto,
        voice=VOICE
    )

    await communicate.save(caminho)

    try:
        import pygame
    except ImportError:
        # Sem pygame (comum no Termux) o áudio não é tocado, mas fica salvo.
        print("pygame não instalado; nada foi tocado.")
        print(f"Áudio salvo em: {caminho}")
        return

    # Inicializa player
    pygame.mixer.init()
    pygame.mixer.music.load(caminho)
    pygame.mixer.music.play()

    # Espera terminar
    while pygame.mixer.music.get_busy():
        await asyncio.sleep(0.1)

    # Remove arquivo temporário
    os.remove(caminho)


asyncio.run(falar())
