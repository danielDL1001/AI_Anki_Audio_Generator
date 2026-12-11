> [!NOTE]
> **AI-Generated Content**
>
> **Nota de Transparência:** A estrutura e o código deste repositório foram gerados com o auxílio de Inteligência Artificial (ex: ChatGPT, Claude, Copilot) e revisados manualmente.

# Anki-Audio-Generator

Gera áudio de voz (Edge-TTS) para os seus cards do Anki e grava nos campos certos pelo AnkiConnect. Entende fórmulas MathJax/LaTeX (lê "limite de f de x quando x tende a zero" em vez do código) e transforma o trecho escondido de um `{{c1::...}}` em uma pausa no áudio da pergunta.

Funciona em Linux, macOS e Windows (Python nativo, Docker ou `.exe`). Há um caminho para Android com Termux + AnkiDroid, com limitações — veja a seção [Android/Termux](#-androidtermux).

---

# 🤖 Aviso

Este projeto foi desenvolvido com o auxílio de Inteligência Artificial.

A implementação do código, a estrutura do projeto e parte da documentação foram geradas e refinadas utilizando ferramentas de IA sob orientação do autor. Todo o código deve ser revisado e testado antes de ser usado.

---

# 📦 Requisitos

- Python 3.10+
- Anki (aberto durante a execução)
- Add-on AnkiConnect
- **ffmpeg** instalado (usado pelo `pydub` nos cards Cloze)
- Bibliotecas Python: `requests`, `edge-tts`, `pydub` (`requirements.txt`)
- Internet (o Edge-TTS gera a voz online)

---

# ⚡ Instalação automática

O arquivo `instalar.py` vê o sistema, cria o ambiente virtual, instala as bibliotecas do `requirements.txt` e instala o ffmpeg. No Termux ele também baixa o AnkiconnectAndroid e abre o instalador.

```bash
# Linux, macOS e Termux
sh instalar.sh
```

```bat
rem Windows
instalar.bat
```

Para ver o que ele faria sem instalar nada: `python3 instalar.py --simular`. Para pular uma parte: `--sem-ffmpeg` ou `--sem-ankiconnect`.

> O Python precisa existir antes. No Termux: `pkg install python`. No Windows: `winget install Python.Python.3.12`. O instalador cria o resto sozinho e pede a senha do sistema quando precisa de `sudo`.

---

# 🔧 Instalação manual (Linux/macOS)

```bash
git clone https://github.com/danielDL1001/AI_Anki_Audio_Generator.git
cd AI_Anki_Audio_Generator

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## Instalar o ffmpeg

```text
Linux (Debian/Ubuntu):  sudo apt install ffmpeg
Linux (Arch):           sudo pacman -S ffmpeg
macOS (Homebrew):       brew install ffmpeg
Windows:                winget install Gyan.FFmpeg
```

Teste com `ffmpeg -version`. Se o ffmpeg faltar, o programa avisa ao iniciar: os cards comuns continuam funcionando, mas os cards **Cloze** falham, porque só eles precisam juntar fala + silêncio.

---

# 🔌 Instalar o AnkiConnect

No Anki:

```text
Ferramentas → Add-ons → Obter Add-ons...
```

Cole o código:

```text
2055492159
```

Reinicie o Anki.

---

# ⚠ IMPORTANTE

O script gera áudio **somente** para notas que possuem a tag:

```text
audio
```

Para adicionar a tag: no navegador do Anki (`B`), selecione os cards e use `Notas → Adicionar etiquetas...` (`Ctrl + Shift + A`). Confira com a busca `tag:audio`.

---

# 🧠 Tipos de nota e campos de áudio

O script funciona com **tipos de nota** (`note types`) e, para cada um, uma lista de campos: de qual campo vem o **texto** e em qual campo o **áudio** é gravado.

| Tipo de nota  | Campo de texto | Campo de áudio (destino) | O que é narrado                                       |
| ------------- | -------------- | ------------------------ | ----------------------------------------------------- |
| `Basic_audio` | `Front`        | `FrontAudio`             | O texto do campo                                      |
| `Basic_audio` | `Back`         | `BackAudio`              | O texto do campo                                      |
| `Basic_audio` | `Example`      | `ExampleAudio`           | O texto do campo                                      |
| `Cloze_audio` | `Text`         | `TextAudio`              | A pergunta; o trecho `{{c1::...}}` vira uma **pausa**  |
| `Cloze_audio` | `Text`         | `ExtraAudio`             | O conteúdo escondido no Cloze + o campo `Extra`        |

Esses tipos de nota precisam existir no Anki com esses nomes.

No **computador**, o script cria os campos de destino que faltarem (`modelFieldAdd`). No **Android** não: o AnkiconnectAndroid não implementa essa ação. O script detecta a falha, avisa o que fazer e continua com os campos que já existem. Veja [Android/Termux](#-androidtermux).

Para outros tipos de nota ou nomes de campo, use o menu `2` (Configurar tipos de nota / campos). A configuração fica em `~/anki_tts_config.json` (ou no caminho da variável `CONFIG_FILE`).

---

# 🎴 Mostrar os áudios no card

O áudio não toca se o template do card não tiver o campo. Em **Editar → Cards...**, adicione os campos.

## `Basic_audio` (exemplo)

**Frente**

```html
{{Front}}

{{FrontAudio}}
```

**Verso**

```html
{{FrontSide}}

<hr id=answer>

{{Back}}

{{BackAudio}}

{{Example}}

{{ExampleAudio}}
```

O `{{FrontSide}}` evita tocar o áudio da frente duas vezes.

## `Cloze_audio` (exemplo)

**Frente**

```html
{{cloze:Text}}

{{TextAudio}}
```

**Verso**

```html
{{cloze:Text}}

<br>

{{Extra}}

{{ExtraAudio}}
```

---

# ▶ Executar

Abra o Anki primeiro. Depois:

```bash
python main.py
```

O menu oferece:

```text
1 - Gerar áudios
2 - Configurar tipos de nota / campos (adicionar, editar ou remover)
```

Em **Gerar áudios**:

1. O script procura as notas com a tag `audio`.
2. Para cada tipo de nota, mostra os campos de áudio e você escolhe quais gerar (`todos` ou números separados por vírgula).
3. Se algum campo já tiver áudio, ele pergunta se deve ignorar ou refazer.
4. Cada MP3 vai ao Anki pelo `storeMediaFile` e o campo recebe `[sound:arquivo.mp3]`.

O nome local do arquivo é `<id da nota>_<campo>.mp3`, por exemplo `123456_frontaudio.mp3`. O nome final é o que o Anki devolve: no AnkiconnectAndroid ele ganha um número aleatório no fim (`123456_frontaudio_789123.mp3`), e o script usa exatamente esse nome no `[sound:...]`.

---

# 🖥 Interface gráfica

O modo terminal continua igual. Para usar a janela:

```bash
python main.py --gui
```

Ela abre sozinha no navegador, em `http://127.0.0.1:8000/`. Deixe a janela do terminal aberta: ela é o servidor. `Ctrl+C` encerra.

A interface tem:

- **Status no topo:** mostra se o AnkiConnect respondeu (Anki aberto) e se o ffmpeg existe.
- **Voz:** campo `VOICE` para digitar e o botão **Listar vozes**, que busca a lista do Edge-TTS e mostra cada voz com a bandeira do país, o idioma e o sexo (`Female` / `Male`). Dá para buscar e filtrar.
- **Ouvir prévia:** gera um áudio de teste com a voz do campo e toca no próprio navegador. Não precisa do Anki nem do `pygame`. A frase de teste muda com o idioma da voz (ex.: português para `pt-*`).
- **Tema claro / escuro:** o botão no topo troca o tema. A escolha fica salva no navegador.
- **Analisar cards:** lê as notas com a tag `audio` e lista os campos de cada tipo de nota. Você marca o que gerar.
- **Gerar áudios / Parar:** roda o mesmo processo do terminal, com a opção de refazer áudios existentes.
- **Log:** mostra cada card e cada campo sendo feito, igual ao terminal.
- **Avisos:** todo erro ou aviso aparece em um cartão no canto, com o motivo e o que fazer. Exemplos: Anki fechado, ffmpeg ausente, nenhum card com a tag `audio`, campo faltando, falha da voz.

A interface é uma página local e só usa a biblioteca padrão do Python (sem tkinter), então funciona no Windows, Linux, macOS e no Termux. Variáveis: `GUI_HOST` (padrão `127.0.0.1`), `GUI_PORT` (padrão `8000`) e `GUI_NO_BROWSER=1` para não abrir o navegador.

No Termux, abra o link no navegador do celular. A voz é salva em `~/.anki_tts_gui.json`.

> O botão **Ouvir prévia** substituiu o antigo `teste_audio.py`. O arquivo foi removido: a mesma ideia agora fica na interface, e o áudio toca no navegador.

---

# 🧮 Fórmulas MathJax/LaTeX

Fórmulas como `\( ... \)` e `\[ ... \]` (e `[$] ... [/$]`) viram uma frase em português: limites, frações, raízes, potências, integrais, somatórios, derivadas e símbolos comuns.

A conversão só afeta o texto enviado à voz. O campo original do card não é alterado.

```bash
python main.py --testar-latex
```

---

# 🎤 Vozes

A voz padrão é `pt-BR-FranciscaNeural`. Para trocar sem editar o código, use `VOICE`:

```bash
# Linux / macOS / Termux
VOICE=en-US-JennyNeural python main.py

# Windows (PowerShell)
$env:VOICE = "en-US-JennyNeural"; python main.py
```

Vozes comuns:

- **Português (BR):** `pt-BR-FranciscaNeural`, `pt-BR-BrendaNeural`, `pt-BR-AntonioNeural`, `pt-BR-DonatoNeural`
- **Inglês:** `en-US-JennyNeural`, `en-US-AriaNeural`, `en-US-GuyNeural`, `en-GB-SoniaNeural`
- **Japonês:** `ja-JP-NanamiNeural`, `ja-JP-KeitaNeural`
- **Espanhol:** `es-ES-ElviraNeural`, `es-MX-DaliaNeural`

Lista completa: `edge-tts --list-voices`.

---

# 🐳 Docker

A imagem já inclui o ffmpeg. O Anki continua no seu computador, e o container fala com o AnkiConnect pela rede.

```bash
docker compose build
docker compose run --rm anki-audio-generator
```

Use `run` (e não `up`), porque o script é interativo.

Sem compose:

```bash
docker build -t anki-audio-generator .
docker run -it --rm \
  --add-host host.docker.internal:host-gateway \
  -e ANKICONNECT_URL=http://host.docker.internal:8765 \
  -v anki-tts-data:/data \
  anki-audio-generator
```

| Variável          | Padrão no compose                  | Função                                        |
| ----------------- | ---------------------------------- | --------------------------------------------- |
| `ANKICONNECT_URL` | `http://host.docker.internal:8765` | Onde está o AnkiConnect                       |
| `CONFIG_FILE`     | `/data/anki_tts_config.json`       | Config num volume, não se perde ao sair       |
| `VOICE`           | `pt-BR-FranciscaNeural`            | Voz do Edge-TTS                               |

## Deixar o container alcançar o AnkiConnect

Por padrão o AnkiConnect só aceita conexões do próprio computador (`127.0.0.1`).

- **Windows / macOS (Docker Desktop):** `host.docker.internal` normalmente funciona sem mudar nada.
- **Linux:** em `Ferramentas → Add-ons → AnkiConnect → Config`, troque `webBindAddress` para `0.0.0.0` (ou para o IP da ponte do Docker, em geral `172.17.0.1`) e reinicie o Anki.
- **Alternativa no Linux:** use `--network host` e `ANKICONNECT_URL=http://127.0.0.1:8765`; aí nada muda no AnkiConnect.

> ⚠ O AnkiConnect não tem senha por padrão. Com `0.0.0.0`, qualquer aparelho da sua rede local alcança a porta `8765`. Prefira o IP da ponte do Docker ou bloqueie a porta no firewall.

---

# 🪟 Windows: executável (.exe)

O `.exe` é de arquivo único e já leva o `ffmpeg.exe` e o `ffprobe.exe` embutidos. Basta abrir o Anki e dar dois cliques. A janela do terminal fica aberta no final para você ler o resultado.

## Como obter

**Opção A — GitHub Actions (não precisa de Windows).** Na aba *Actions*, rode o workflow **Build Windows EXE** (*Run workflow*). Ele constrói o `.exe` dentro de um container Linux (Wine + PyInstaller) e publica o artefato `Anki-Audio-Generator-Windows`. Uma tag `v*` também dispara o build.

**Opção B — na sua máquina, com Docker.**

```bash
docker build -f Dockerfile.windows -t anki-audio-exe .
docker run --rm -v "$PWD:/src" anki-audio-exe
# resultado: dist/Anki_Audio_Generator.exe
```

**Opção C — no Windows, com Python.** Instale `requirements-build.txt` e rode:

```bat
pyinstaller --onefile --console --name Anki_Audio_Generator main.py
```

Nesse caso o `.exe` **não** leva o ffmpeg. Instale o ffmpeg no `PATH` ou ponha `ffmpeg.exe` e `ffprobe.exe` numa pasta `ffmpeg` ao lado do `.exe`; o programa procura ali e avisa quando não encontra.

## Pontos de atenção

- O Anki precisa estar aberto, com o AnkiConnect, antes de executar.
- A primeira abertura é mais lenta: o arquivo único se descompacta numa pasta temporária.
- O Windows SmartScreen ou o antivírus podem alertar, o que é comum em executáveis sem assinatura gerados pelo PyInstaller.
- O `edge-tts` vai congelado dentro do `.exe`. Se a Microsoft mudar o serviço, gere um `.exe` novo.
- O ffmpeg usado no build é o do gyan.dev, com licença **GPL**. Se você distribuir o `.exe` com o ffmpeg dentro, siga a GPL (ofereça o código-fonte ou o link do build usado).

---

# 🤖 Android/Termux

Dá para usar com **AnkiDroid** no celular, mas não é o mesmo caminho do computador.

## O que funciona

- O app não oficial [AnkiconnectAndroid](https://github.com/KamWithK/AnkiconnectAndroid) recria o AnkiConnect no próprio celular, em `http://localhost:8765`.
- O script usa só ações que ele implementa: `modelNames`, `modelFieldNames`, `findNotes`, `notesInfo`, `storeMediaFile` e `updateNoteFields`.
- A voz do Edge-TTS é gerada online e o MP3 é gravado na mídia do AnkiDroid pelo `storeMediaFile`.
- O nome devolvido pelo `storeMediaFile` (com número aleatório no fim) é o usado no `[sound:...]`.

## O que precisa ser feito à mão

1. **Instalar os apps:** AnkiDroid e AnkiconnectAndroid (APK das *Releases* do projeto ou do repositório IzzyOnDroid). Abra o AnkiconnectAndroid, aceite as permissões e toque em *start service*. Mantenha os dois apps abertos. O Android pode bloquear o APK pelo Play Protect; é preciso permitir a instalação.
2. **Criar os campos de áudio uma vez.** O AnkiconnectAndroid **não cria campos** (`modelFieldAdd` não existe). No AnkiDroid: abra uma nota → Editar → três pontos → *Gerenciar tipos de nota* → escolha o tipo → *Campos* → *Adicionar campo*. Crie `FrontAudio`, `BackAudio` e `ExampleAudio` no `Basic_audio`, e `TextAudio` e `ExtraAudio` no `Cloze_audio` (ou os nomes que você configurar).
3. **Pôr os campos no template**, no editor de cartões do AnkiDroid, senão o som não toca.
4. **Termux:** instale o Python e rode o instalador. Ele cria o ambiente, instala o ffmpeg e baixa o AnkiconnectAndroid:

```bash
pkg update
pkg install python git
git clone -b freebuff https://github.com/danielDL1001/AI_Anki_Audio_Generator.git
cd AI_Anki_Audio_Generator
sh instalar.sh
```

Antes de rodar o instalador, dê ao Termux a permissão *Instalar apps desconhecidos* (Configurações → Apps → Acesso especial). Sem essa permissão, o Android bloqueia o APK.

5. **Rodar:**

```bash
ANKICONNECT_URL=http://127.0.0.1:8765 .venv/bin/python main.py
```

`127.0.0.1:8765` já é o padrão, então `python main.py` também funciona. Use `ANKICONNECT_URL` se o app estiver em outra porta.

## Limitações (do AnkiDroid/AnkiconnectAndroid, não do script)

- Não há criação de campo nem de tipo de nota pelo AnkiConnect Android. Por isso o passo 2 é manual.
- O `storeMediaFile` muda o nome do arquivo. O script usa o nome devolvido; não conte com o nome local.
- O AnkiconnectAndroid é um projeto pequeno e não implementa todas as ações do AnkiConnect. O script só chama as que existem.
- Editar templates e criar campos ainda é feito no AnkiDroid, à mão.
- Se o script avisar que não conectou, confira se o AnkiDroid e o AnkiconnectAndroid estão abertos e se o serviço está iniciado.

> **Teste:** este caminho foi verificado só contra um servidor local que imita o subconjunto de ações do AnkiconnectAndroid. **Não foi testado em um celular Android real.** Se algo falhar no seu Motorola, anote a mensagem de erro.

---

# 📁 Onde ficam os áudios

Os áudios vão para a pasta `collection.media` do seu perfil do Anki, pelo `storeMediaFile`. Isso vale também no Docker e no Android.

Uma cópia temporária fica em `~/anki_tts_temp` (dentro do container, no caso do Docker).

---

# 🛠 Solução de problemas

| Problema                                  | O que fazer                                                                                                                 |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `não consegui conectar ao AnkiConnect`    | Abra o Anki (ou o AnkiconnectAndroid), confirme o add-on e o `ANKICONNECT_URL`. No Docker/Linux, revise o `webBindAddress`.  |
| `Nenhum card encontrado`                  | Nenhuma nota tem a tag `audio`. Confira com `tag:audio`.                                                                     |
| `a biblioteca 'pydub' não está instalada` | Rode `pip install -r requirements.txt` e instale o ffmpeg.                                                                   |
| Falha ao gerar o áudio (Edge-TTS)         | Confira a internet e atualize: `pip install -U edge-tts`.                                                                    |
| Campo não atualiza                        | Feche o navegador do Anki antes de rodar.                                                                                    |
| O áudio não toca no card                  | Confira o template (`{{FrontAudio}}` etc.) e o autoplay do Anki.                                                             |
| Aviso de campo faltando no Android        | Crie o campo à mão no AnkiDroid (veja acima) e rode de novo.                                                                 |

---

# ✅ O que foi testado

- `main.py` no Linux nativo (Python 3.12): instalação, `--testar-latex` e execução do menu.
- Geração de áudio de ponta a ponta contra um servidor que imita o AnkiconnectAndroid: aviso de campo ausente, envio de mídia e uso do nome devolvido com número aleatório.
- **Não testado:** a imagem Docker (sem Docker no ambiente de teste), o `.exe` do Windows e um celular Android real.
