"""Núcleo da interface gráfica.

Reaproveita o ``main.py`` (modo terminal) como biblioteca: as funções de
limpeza de texto, conversão de LaTeX, geração de áudio e envio ao Anki
são as mesmas, então o resultado é idêntico ao do terminal.

Aqui ficam também:

- o registro de eventos (log) e de avisos mostrados na interface;
- a checagem do AnkiConnect (desktop e AnkiconnectAndroid);
- a lista de vozes do Edge-TTS com bandeira e sexo;
- o trabalho de geração, que roda numa thread separada.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import main as cli  # noqa: E402

PASTA_WEB = Path(__file__).resolve().parent / "web"

ARQUIVO_PREFERENCIAS = Path(
    os.environ.get("GUI_CONFIG_FILE", os.path.expanduser("~/.anki_tts_gui.json"))
)

# =========================
# NOMES DE IDIOMA E PAÍS
# =========================
# Só o nome bonito da lista de vozes. Se faltar, mostra-se o código
# (ex.: "xx-XX"), então nada quebra por falta de entrada nova.

IDIOMAS = {
    "af": "Africâner", "am": "Amárico", "ar": "Árabe", "az": "Azerbaijano",
    "bg": "Búlgaro", "bn": "Bengali", "bs": "Bósnio", "ca": "Catalão",
    "cs": "Tcheco", "cy": "Galês", "da": "Dinamarquês", "de": "Alemão",
    "el": "Grego", "en": "Inglês", "es": "Espanhol", "et": "Estoniano",
    "eu": "Basco", "fa": "Persa", "fi": "Finlandês", "fil": "Filipino",
    "fr": "Francês", "ga": "Irlandês", "gl": "Galego", "gu": "Guzerate",
    "he": "Hebraico", "hi": "Hindi", "hr": "Croata", "hu": "Húngaro",
    "hy": "Armênio", "id": "Indonésio", "is": "Islandês", "it": "Italiano",
    "ja": "Japonês", "jv": "Javanês", "ka": "Georgiano", "kk": "Cazaque",
    "km": "Khmer", "kn": "Canarim", "ko": "Coreano", "lo": "Laociano",
    "lt": "Lituano", "lv": "Letão", "mk": "Macedônio", "ml": "Malaiala",
    "mn": "Mongol", "mr": "Marata", "ms": "Malaio", "mt": "Maltês",
    "my": "Birmanês", "nb": "Norueguês", "ne": "Nepalês", "nl": "Holandês",
    "pl": "Polonês", "ps": "Pashto", "pt": "Português", "ro": "Romeno",
    "ru": "Russo", "si": "Cingalês", "sk": "Eslovaco", "sl": "Esloveno",
    "so": "Somali", "sq": "Albanês", "sr": "Sérvio", "sv": "Sueco",
    "sw": "Suaíli", "ta": "Tâmil", "te": "Telugo", "th": "Tailandês",
    "tr": "Turco", "uk": "Ucraniano", "ur": "Urdu", "uz": "Uzbeque",
    "vi": "Vietnamita", "wuu": "Wu", "yue": "Cantonês", "zh": "Chinês",
    "zu": "Zulu",
}

PAISES = {
    "AE": "Emirados Árabes Unidos", "AF": "Afeganistão", "AL": "Albânia",
    "AR": "Argentina", "AT": "Áustria", "AU": "Austrália", "AZ": "Azerbaijão",
    "BA": "Bósnia", "BD": "Bangladesh", "BE": "Bélgica", "BG": "Bulgária",
    "BH": "Bahrein", "BO": "Bolívia", "BR": "Brasil", "CA": "Canadá",
    "CH": "Suíça", "CL": "Chile", "CN": "China", "CO": "Colômbia",
    "CR": "Costa Rica", "CU": "Cuba", "CZ": "República Tcheca",
    "DE": "Alemanha", "DK": "Dinamarca", "DO": "República Dominicana",
    "DZ": "Argélia", "EC": "Equador", "EE": "Estônia", "EG": "Egito",
    "ES": "Espanha", "ET": "Etiópia", "FI": "Finlândia", "FR": "França",
    "GB": "Reino Unido", "GE": "Geórgia", "GQ": "Guiné Equatorial",
    "GR": "Grécia", "GT": "Guatemala", "HK": "Hong Kong", "HN": "Honduras",
    "HR": "Croácia", "HU": "Hungria", "ID": "Indonésia", "IE": "Irlanda",
    "IL": "Israel", "IN": "Índia", "IQ": "Iraque", "IR": "Irã",
    "IS": "Islândia", "IT": "Itália", "JO": "Jordânia", "JP": "Japão",
    "KE": "Quênia", "KH": "Camboja", "KR": "Coreia do Sul", "KW": "Kuwait",
    "KZ": "Cazaquistão", "LA": "Laos", "LB": "Líbano", "LK": "Sri Lanka",
    "LT": "Lituânia", "LV": "Letônia", "LY": "Líbia", "MA": "Marrocos",
    "MK": "Macedônia do Norte", "MM": "Mianmar", "MN": "Mongólia",
    "MT": "Malta", "MX": "México", "MY": "Malásia", "NG": "Nigéria",
    "NI": "Nicarágua", "NL": "Países Baixos", "NO": "Noruega",
    "NP": "Nepal", "NZ": "Nova Zelândia", "OM": "Omã", "PA": "Panamá",
    "PE": "Peru", "PH": "Filipinas", "PK": "Paquistão", "PL": "Polônia",
    "PR": "Porto Rico", "PT": "Portugal", "PY": "Paraguai", "QA": "Catar",
    "RO": "Romênia", "RS": "Sérvia", "RU": "Rússia", "SA": "Arábia Saudita",
    "SE": "Suécia", "SG": "Singapura", "SI": "Eslovênia", "SK": "Eslováquia",
    "SO": "Somália", "SY": "Síria", "TH": "Tailândia", "TN": "Tunísia",
    "TR": "Turquia", "TW": "Taiwan", "TZ": "Tanzânia", "UA": "Ucrânia",
    "US": "Estados Unidos", "UY": "Uruguai", "UZ": "Uzbequistão",
    "VE": "Venezuela", "VN": "Vietnã", "ZA": "África do Sul", "ZM": "Zâmbia",
}


# =========================
# ERROS
# =========================

class ErroAnki(Exception):
    """Falha ao falar com o AnkiConnect. ``dica`` diz como resolver."""

    def __init__(self, mensagem, dica=""):
        super().__init__(mensagem)
        self.dica = dica


class Cancelado(Exception):
    """O usuário pediu para parar o trabalho."""


# =========================
# REGISTRO DE EVENTOS
# =========================

class Registro:
    """Guarda o log e os avisos. A interface lê pelo ``desde``."""

    def __init__(self, limite=2000):
        self._eventos = []
        self._id = 0
        self._limite = limite
        self._lock = threading.Lock()

    @property
    def ultimo_id(self):
        with self._lock:
            return self._id

    def adicionar(self, nivel, texto, aviso=None, tipo="log"):
        with self._lock:
            self._id += 1
            self._eventos.append(
                {
                    "id": self._id,
                    "tipo": tipo,
                    "nivel": nivel,
                    "texto": texto,
                    "aviso": aviso,
                    "ts": time.time(),
                }
            )
            if len(self._eventos) > self._limite:
                del self._eventos[: len(self._eventos) - self._limite]

    def aviso(self, codigo, titulo, texto, dica=""):
        self.adicionar(
            "aviso",
            texto,
            aviso={"codigo": codigo, "titulo": titulo, "texto": texto, "dica": dica},
        )

    def desde(self, desde):
        with self._lock:
            return [e for e in self._eventos if e["id"] > desde]

    def limpar(self):
        with self._lock:
            self._eventos.clear()


class _Fluxo:
    """Substitui o stdout durante o trabalho, para o log do terminal
    (inclusive o dos avisos do ``main.py``) aparecer na interface."""

    def __init__(self, registro):
        self._registro = registro
        self._buffer = ""

    def write(self, texto):
        self._buffer += texto
        while "\n" in self._buffer:
            linha, self._buffer = self._buffer.split("\n", 1)
            self._registro.adicionar("info", linha.rstrip())

    def flush(self):
        if self._buffer.strip():
            self._registro.adicionar("info", self._buffer.rstrip())
        self._buffer = ""


# =========================
# ANKI
# =========================

def url_anki():
    return os.environ.get("ANKICONNECT_URL", cli.ANKICONNECT_URL)


def _post_json(action, timeout=10.0, **params):
    """POST no AnkiConnect e devolve o JSON como veio.

    Só levanta ErroAnki quando a conexão ou o JSON falham; um campo
    ``error`` na resposta volta para quem chamou decidir.
    """

    import requests

    url = url_anki()

    try:
        resposta = requests.post(
            url,
            json={"action": action, "version": 6, "params": params},
            timeout=timeout,
        )
    except requests.exceptions.ConnectionError as e:
        raise ErroAnki(
            f"Não consegui conectar ao AnkiConnect em {url}.",
            "Confira se o Anki está aberto com o add-on AnkiConnect ligado. "
            "No Android, abra o AnkiconnectAndroid e confira se o endereço "
            "ANKICONNECT_URL está certo.",
        ) from e
    except requests.exceptions.Timeout as e:
        raise ErroAnki(
            f"O AnkiConnect em {url} demorou demais para responder.",
            "Verifique se o Anki está aberto e sem uma janela de diálogo "
            "travada.",
        ) from e
    except requests.exceptions.RequestException as e:
        raise ErroAnki(
            f"Falha na conexão com o AnkiConnect ({type(e).__name__}: {e})."
        ) from e

    try:
        dados = resposta.json()
    except ValueError as e:
        raise ErroAnki(
            f"O AnkiConnect devolveu uma resposta inválida na ação "
            f"'{action}' (HTTP {resposta.status_code}).",
            "Isso é comum no AnkiconnectAndroid, que implementa só parte "
            "das ações. Atualize o aplicativo ou use o Anki do computador.",
        ) from e

    return dados if isinstance(dados, dict) else {}


def _post(action, timeout=10.0, **params):
    """POST no AnkiConnect; levanta ErroAnki também quando a resposta traz
    ``error`` (em vez de encerrar o programa, como o ``invoke`` do main.py)."""

    dados = _post_json(action, timeout=timeout, **params)

    if dados.get("error"):
        raise ErroAnki(
            f"O AnkiConnect recusou a ação '{action}': {dados['error']}"
        )

    return dados


def invoke(action, **params):
    return _post(action, timeout=60.0, **params).get("result")


def verificar_anki():
    """Diz se o AnkiConnect responde (Anki aberto) e o que ele suporta."""

    cli.ANKICONNECT_URL = url_anki()

    info = {
        "ok": False,
        "url": url_anki(),
        "versao": None,
        "modo": "desconhecido",
        "criacao_de_campos": None,
        "erro": None,
        "dica": None,
    }

    # Se o HTTP responde com JSON, o Anki está aberto -- mesmo que alguma
    # ação específica não exista (caso do AnkiconnectAndroid).
    try:
        dados = _post_json("version", timeout=5.0)
    except ErroAnki as e:
        info["erro"] = str(e)
        info["dica"] = e.dica
        return info

    info["ok"] = True

    if dados.get("error"):
        info["dica"] = (
            "O AnkiConnect respondeu, mas não informou a versão "
            f"({dados['error']})."
        )
    else:
        info["versao"] = dados.get("result")

    # apiReflect diz quais ações existem. O AnkiconnectAndroid não tem
    # modelFieldAdd (criar campos), então o aviso muda.
    try:
        refletir = _post_json(
            "apiReflect",
            timeout=5.0,
            scopes=["actions"],
            actions=["modelFieldAdd"],
        )
        acoes = (refletir.get("result") or {}).get("actions") or []
        info["criacao_de_campos"] = "modelFieldAdd" in acoes
    except ErroAnki:
        info["criacao_de_campos"] = None

    if info["criacao_de_campos"] is False:
        info["modo"] = "android"
        info["dica"] = (
            "Modo AnkiconnectAndroid: este aplicativo não cria campos. "
            "Os campos de áudio precisam já existir no tipo de nota."
        )
    elif info["criacao_de_campos"] is True:
        info["modo"] = "desktop"
    elif info["dica"] is None:
        info["modo"] = "limitado"
        info["dica"] = (
            "Conectado, mas não consegui confirmar se este AnkiConnect cria "
            "campos. Se algum campo faltar, crie à mão."
        )
    else:
        info["modo"] = "limitado"

    return info


def enviar_midia(nome_audio, caminho_audio):
    """Envia o MP3 para a pasta de mídia do Anki. Devolve o nome salvo."""

    with open(caminho_audio, "rb") as f:
        dados = base64.b64encode(f.read()).decode("utf-8")

    resposta = _post(
        "storeMediaFile", timeout=120.0, filename=nome_audio, data=dados
    )
    return resposta.get("result") or nome_audio


# =========================
# VOZES
# =========================

_VOZES = None
_VOZES_LOCK = threading.Lock()


def _bandeira(regiao):
    if not regiao or len(regiao) != 2 or not regiao.isalpha():
        return "🏳️"
    return "".join(chr(0x1F1E6 + ord(letra) - ord("A")) for letra in regiao.upper())


def descrever_voz(bruta):
    nome = bruta.get("ShortName", "")
    partes = nome.split("-")

    idioma = partes[0].lower() if partes else ""
    regiao = partes[1].upper() if len(partes) > 1 else ""

    return {
        "nome": nome,
        "genero": bruta.get("Gender", ""),
        "idioma": idioma,
        "regiao": regiao,
        "bandeira": _bandeira(regiao),
        "lingua": IDIOMAS.get(idioma, idioma.upper() or "?"),
        "pais": PAISES.get(regiao, regiao),
    }


def listar_vozes(forcar=False):
    """Lista as vozes do Edge-TTS. Fica em cache depois da primeira vez."""

    global _VOZES

    with _VOZES_LOCK:
        if _VOZES is None or forcar:
            import edge_tts

            brutas = asyncio.run(edge_tts.list_voices())
            _VOZES = [descrever_voz(v) for v in brutas]

        return list(_VOZES)


# =========================
# PRÉVIA DA VOZ
# =========================

# Mesma ideia do antigo ``teste_audio.py``: uma frase curta. Quem toca o
# áudio agora é o navegador, então não precisa de pygame.
TEXTOS_PREVIA = {
    "pt": "Esse é um áudio teste em português brasileiro.",
    "en": "This is a test audio in English.",
    "es": "Este es un audio de prueba en español.",
    "fr": "Ceci est un audio de test en français.",
    "de": "Dies ist eine Testaufnahme auf Deutsch.",
    "it": "Questo è un audio di prova in italiano.",
    "ja": "これは日本語のテスト音声です。",
    "zh": "这是一段中文测试音频。",
    "ru": "Это тестовая запись на русском языке.",
    "ko": "이것은 한국어 테스트 오디오입니다.",
}

TEXTO_PREVIA_PADRAO = "This is a test audio from Edge-TTS."


class ErroPrevia(Exception):
    """Falha ao gerar a prévia. ``dica`` diz como resolver."""

    def __init__(self, mensagem, dica=""):
        super().__init__(mensagem)
        self.dica = dica


def texto_de_previa(voz):
    """Frase de teste no idioma da voz (inglês quando não há tradução)."""

    idioma = (voz or "").split("-")[0].lower()
    return TEXTOS_PREVIA.get(idioma, TEXTO_PREVIA_PADRAO)


async def _salvar_previa(voz, texto, caminho):
    import edge_tts

    await edge_tts.Communicate(text=texto, voice=voz).save(caminho)


def gerar_previa(voz, texto=None):
    """Gera um MP3 curto com a voz pedida e devolve os bytes.

    Substitui o ``teste_audio.py``: o áudio volta para a interface e é
    tocado no próprio navegador, sem pygame.
    """

    voz = (voz or "").strip()

    if not voz:
        raise ErroPrevia(
            "Nenhuma voz foi escolhida.",
            "Digite o nome de uma voz (ex.: pt-BR-FranciscaNeural) ou use "
            "'Listar vozes'.",
        )

    texto = (texto or "").strip() or texto_de_previa(voz)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as arquivo:
        caminho = arquivo.name

    try:
        asyncio.run(_salvar_previa(voz, texto, caminho))
        dados = Path(caminho).read_bytes()
    except Exception as e:  # noqa: BLE001 -- vira aviso na interface
        raise ErroPrevia(
            f"O Edge-TTS não gerou a prévia com a voz '{voz}' "
            f"({type(e).__name__}: {e}).",
            "Confira o nome da voz (use 'Listar vozes') e a conexão com a "
            "internet. Depois tente de novo.",
        ) from e
    finally:
        try:
            os.remove(caminho)
        except OSError:
            pass

    if not dados:
        raise ErroPrevia(
            f"O Edge-TTS devolveu um áudio vazio para a voz '{voz}'.",
            "Confira o nome da voz e tente de novo.",
        )

    return dados


# =========================
# PREFERÊNCIAS
# =========================

def carregar_preferencias():
    try:
        with open(ARQUIVO_PREFERENCIAS, "r", encoding="utf-8") as f:
            dados = json.load(f)
            return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}


def salvar_preferencias(dados):
    try:
        ARQUIVO_PREFERENCIAS.parent.mkdir(parents=True, exist_ok=True)
        with open(ARQUIVO_PREFERENCIAS, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def voz_padrao():
    return carregar_preferencias().get("voz") or cli.VOICE


# =========================
# ANÁLISE DOS CARDS
# =========================

def analisar():
    """Lê as notas com a tag ``audio`` e monta a lista de modelos/campos."""

    cli.ANKICONNECT_URL = url_anki()

    config = cli.carregar_config()
    notas = invoke("findNotes", query="tag:audio") or []

    if not notas:
        return {
            "total": 0,
            "modelos": [],
            "avisos": [
                {
                    "codigo": "SEM_NOTAS",
                    "titulo": "Nenhum card com a tag 'audio'",
                    "texto": "O programa só gera áudio para notas com a tag 'audio'.",
                    "dica": "Abra o navegador do Anki, selecione os cards e use "
                    "Notas → Adicionar etiquetas (Ctrl+Shift+A). Depois "
                    "pesquise 'tag:audio' para conferir.",
                }
            ],
        }

    infos = invoke("notesInfo", notes=notas) or []

    por_modelo = {}
    for nota in infos:
        por_modelo.setdefault(nota["modelName"], []).append(nota)

    modelos = []
    avisos = []

    for nome, lista in sorted(por_modelo.items()):

        campos_config = config.get(nome, {}).get("campos", [])
        amostra = lista[0].get("fields", {})

        campos = []

        for campo in campos_config:
            if campo["origem"] not in amostra:
                continue

            com_audio = sum(
                1
                for nota in lista
                if "[sound:" in nota.get("fields", {})
                .get(campo["destino"], {})
                .get("value", "")
            )

            campos.append(
                {
                    "origem": campo["origem"],
                    "destino": campo["destino"],
                    "papel": campo["papel"],
                    "com_audio": com_audio,
                }
            )

        if not campos_config:
            avisos.append(
                {
                    "codigo": "MODELO_SEM_CONFIG",
                    "titulo": f"Tipo de nota '{nome}' sem configuração",
                    "texto": f"{len(lista)} nota(s) deste tipo ficaram de fora.",
                    "dica": "Rode 'python main.py' e use a opção 2 para "
                    "configurar os campos, ou crie o tipo de nota com os "
                    "campos padrão (FrontAudio, BackAudio...).",
                }
            )
        elif not campos:
            avisos.append(
                {
                    "codigo": "MODELO_SEM_CAMPO",
                    "titulo": f"Campos configurados de '{nome}' não existem",
                    "texto": "Os campos de origem configurados não aparecem "
                    "nas notas encontradas.",
                    "dica": "Confira a configuração em ~/anki_tts_config.json.",
                }
            )

        modelos.append(
            {
                "nome": nome,
                "total": len(lista),
                "configurado": bool(campos_config),
                "campos": campos,
            }
        )

    return {"total": len(infos), "modelos": modelos, "avisos": avisos}


# =========================
# TRABALHO DE GERAÇÃO
# =========================

def montar_segmentos(nota, campo):
    """Monta os segmentos de fala de um campo, igual ao main.py.

    Devolve ``(segmentos, erro)``. ``segmentos`` é uma lista de
    ``("texto", ...)`` e ``("pausa", None)``.
    """

    campos = nota.get("fields", {})
    papel = campo["papel"]
    origem = campo["origem"]

    if papel in ("normal", "cloze_pergunta", "cloze_resposta"):
        if origem not in campos:
            return None, f"Sem campo '{origem}'"

    if papel == "normal":
        texto = cli.limpar_texto(cli.mathjax_para_fala(campos[origem]["value"]))
        return [("texto", texto)], None

    if papel == "cloze_pergunta":
        valor = cli.mathjax_para_fala(campos[origem]["value"])
        segmentos = []

        for tipo, conteudo in cli.dividir_em_segmentos_cloze(valor):
            if tipo == "pausa":
                segmentos.append(("pausa", None))
            else:
                limpo = cli.limpar_texto(conteudo)
                if limpo:
                    segmentos.append(("texto", limpo))

        return segmentos, None

    if papel == "cloze_resposta":
        valor = cli.mathjax_para_fala(campos[origem]["value"])
        respostas = [
            cli.limpar_texto(r) for r in cli.extrair_respostas_cloze(valor)
        ]
        texto_respostas = ", ".join([r for r in respostas if r])

        texto_extra = ""
        campo_extra = campo.get("extra_origem")

        if campo_extra and campo_extra in campos:
            texto_extra = cli.limpar_texto(
                cli.mathjax_para_fala(campos[campo_extra]["value"])
            )

        partes = [p for p in [texto_respostas, texto_extra] if p]
        return [("texto", ". ".join(partes))], None

    return None, f"Papel de campo desconhecido: {papel}"


class Trabalho:
    """Gera os áudios numa thread separada, avisando pelo ``Registro``."""

    def __init__(self, registro, voz, refazer, selecao):
        self.registro = registro
        self.voz = voz
        self.refazer = refazer
        self.selecao = {
            modelo: list(destinos)
            for modelo, destinos in (selecao or {}).items()
            if destinos
        }
        self.rodando = False
        self._cancelar = threading.Event()
        self._thread = None

    # ---------- controle ----------

    def iniciar(self):
        self.rodando = True
        self._thread = threading.Thread(target=self._executar, daemon=True)
        self._thread.start()

    def cancelar(self):
        self._cancelar.set()

    def _checar_cancelamento(self):
        if self._cancelar.is_set():
            raise Cancelado()

    def _log(self, nivel, texto):
        self.registro.adicionar(nivel, texto)

    # ---------- execução ----------

    def _executar(self):
        antigo_out, antigo_err = sys.stdout, sys.stderr
        fluxo = _Fluxo(self.registro)
        sys.stdout = fluxo
        sys.stderr = fluxo

        try:
            self._gerar()
        except Cancelado:
            self._log("aviso", "Trabalho cancelado pelo usuário.")
        except ErroAnki as e:
            self.registro.aviso("ANKI_ERRO", "Não consegui falar com o Anki", str(e), e.dica)
        except SystemExit:
            self.registro.aviso(
                "ANKI_ERRO",
                "O AnkiConnect parou de responder",
                "A execução foi interrompida.",
                "Confira se o Anki continua aberto e tente de novo.",
            )
        except Exception as e:  # noqa: BLE001 -- erro inesperado vira aviso
            self.registro.aviso(
                "ERRO_INTERNO",
                "Erro inesperado",
                f"{type(e).__name__}: {e}",
                "Veja o log completo e reporte o problema.",
            )
        finally:
            fluxo.flush()
            sys.stdout, sys.stderr = antigo_out, antigo_err
            self.rodando = False
            self.registro.adicionar("info", "FIM DO TRABALHO", tipo="fim")

    def _gerar(self):
        cli.VOICE = self.voz
        cli.ANKICONNECT_URL = url_anki()

        self._log("info", f"Voz: {self.voz}")
        self._log("info", f"AnkiConnect: {url_anki()}")

        if not self.selecao:
            self.registro.aviso(
                "NADA_SELECIONADO",
                "Nenhum campo selecionado",
                "Escolha ao menos um campo em 'Analisar cards' antes de gerar.",
                "Clique em 'Analisar cards' e marque os campos que deseja gerar.",
            )
            return

        config = cli.carregar_config()

        self._log("info", "Buscando notas com a tag 'audio'...")
        notas = invoke("findNotes", query="tag:audio") or []

        if not notas:
            self.registro.aviso(
                "SEM_NOTAS",
                "Nenhum card com a tag 'audio'",
                "O programa só gera áudio para notas com a tag 'audio'.",
                "No Anki, selecione os cards e use Notas → Adicionar "
                "etiquetas (Ctrl+Shift+A).",
            )
            return

        infos = invoke("notesInfo", notes=notas) or []

        por_modelo = {}
        for nota in infos:
            por_modelo.setdefault(nota["modelName"], []).append(nota)

        modelos = [nome for nome in self.selecao if nome in por_modelo]

        if not modelos:
            self.registro.aviso(
                "NADA_ENCONTRADO",
                "As notas não batem com a seleção",
                "As notas encontradas não usam os tipos de nota escolhidos.",
                "Clique em 'Analisar cards' de novo.",
            )
            return

        campos_por_modelo = {}

        for nome in modelos:
            destinos = set(self.selecao[nome])
            campos = [
                c
                for c in config.get(nome, {}).get("campos", [])
                if c["destino"] in destinos
            ]

            if not campos:
                continue

            validos = []

            for campo in campos:
                self._checar_cancelamento()

                if campo["papel"] != "normal" and not cli.FFMPEG_OK:
                    self.registro.aviso(
                        "FFMPEG",
                        "ffmpeg não encontrado",
                        f"O campo '{campo['destino']}' usa Cloze e precisa do "
                        "ffmpeg para juntar fala e pausa.",
                        "Instale o ffmpeg (sudo apt install ffmpeg, brew "
                        "install ffmpeg, winget install Gyan.FFmpeg) e abra a "
                        "interface de novo.",
                    )
                    continue

                self._log("info", f"Conferindo campo '{campo['destino']}' em '{nome}'...")

                try:
                    existe = cli.garantir_campo_no_modelo(nome, campo["destino"])
                except SystemExit:
                    raise ErroAnki(
                        "O AnkiConnect parou de responder ao conferir os campos."
                    )

                if existe:
                    validos.append(campo)
                else:
                    self.registro.aviso(
                        "CAMPO_FALTANDO",
                        f"Falta o campo '{campo['destino']}'",
                        f"O tipo de nota '{nome}' não tem este campo de áudio.",
                        "Crie o campo à mão (o log mostra o passo a passo no "
                        "AnkiDroid e no Anki) e rode de novo.",
                    )

            if not validos:
                self._log("aviso", f"Nenhum campo utilizável em '{nome}'. Pulando.")
                continue

            campos_por_modelo[nome] = validos

        if not campos_por_modelo:
            self.registro.aviso(
                "SEM_CAMPOS",
                "Nada para gerar",
                "Nenhum campo de destino pôde ser usado.",
                "Crie os campos de áudio no tipo de nota (veja o README).",
            )
            return

        processaveis = [n for m in campos_por_modelo for n in por_modelo[m]]
        total = len(processaveis)

        self._log("ok", f"TOTAL DE CARDS PROCESSÁVEIS: {total}")

        gerados = 0
        pulados = 0
        falhas = 0

        for indice, nota in enumerate(processaveis, start=1):

            self._checar_cancelamento()

            note_id = nota["noteId"]
            modelo = nota["modelName"]

            self._log("info", f"[{indice}/{total}] ({modelo}) nota {note_id}")

            for campo in campos_por_modelo[modelo]:

                self._checar_cancelamento()

                destino = campo["destino"]

                segmentos, erro = montar_segmentos(nota, campo)

                if erro:
                    self._log("aviso", f"{destino}: {erro}")
                    pulados += 1
                    continue

                texto = " ".join(
                    conteudo for tipo, conteudo in segmentos if tipo == "texto"
                ).strip()

                if not texto:
                    self._log("info", f"{destino} vazio, pulando")
                    pulados += 1
                    continue

                if not re.sub(r"[^\w\sÀ-ÿ]", "", texto).strip():
                    self._log("aviso", f"{destino} contém apenas símbolos inválidos")
                    pulados += 1
                    continue

                label = campo["destino"][5:] if destino.startswith("Audio") else destino
                nome_local = f"{note_id}_{label.lower()}.mp3"
                caminho = os.path.join(cli.TEMP_DIR, nome_local)

                existente = (
                    nota.get("fields", {}).get(destino, {}).get("value", "").strip()
                )

                if not self.refazer and "[sound:" in existente:
                    self._log("info", f"{destino} já tem áudio, pulando")
                    pulados += 1
                    continue

                # MP3 no cache local: reenvia (não gera de novo).
                if (
                    not self.refazer
                    and os.path.exists(caminho)
                    and os.path.getsize(caminho) > 0
                ):
                    self._log("info", f"Áudio já existe -> {nome_local}")

                    try:
                        nome_salvo = enviar_midia(nome_local, caminho)
                    except ErroAnki as e:
                        self._log("erro", f"Falha ao enviar mídia: {e}")
                        falhas += 1
                        continue

                    etiqueta = f"[sound:{nome_salvo}]"

                    if etiqueta not in existente:
                        try:
                            invoke(
                                "updateNoteFields",
                                note={"id": note_id, "fields": {destino: etiqueta}},
                            )
                        except ErroAnki as e:
                            self.registro.aviso(
                                "UPDATE_FALHOU",
                                "Não consegui gravar o campo",
                                f"Nota {note_id}, campo '{destino}': {e}",
                                "Confira se o campo existe no tipo de nota.",
                            )
                            falhas += 1
                            continue

                    gerados += 1
                    continue

                if self.refazer:
                    try:
                        os.remove(caminho)
                    except OSError:
                        pass

                self._log("info", f"Gerando '{destino}' (a partir de '{campo['origem']}')...")
                self._log("info", f"Texto: {texto[:90]}")

                if campo["papel"] == "normal":
                    sucesso, mensagem = asyncio.run(
                        cli.gerar_audio_unico(texto, caminho)
                    )
                else:
                    sucesso, mensagem = asyncio.run(
                        cli.gerar_audio_segmentado(segmentos, caminho)
                    )

                if not sucesso:
                    self._log("erro", f"Falha ao gerar o áudio de '{destino}': {mensagem}")
                    self.registro.aviso(
                        "TTS_FALHOU",
                        "Falha ao gerar o áudio",
                        f"Nota {note_id}, campo '{destino}': {mensagem}",
                        "Confira a conexão com a internet e o nome da voz. "
                        "Vozes erradas devolvem erro do Edge-TTS.",
                    )
                    falhas += 1
                    continue

                try:
                    nome_salvo = enviar_midia(nome_local, caminho)
                except ErroAnki as e:
                    self._log("erro", f"Falha ao enviar mídia: {e}")
                    falhas += 1
                    continue

                etiqueta = f"[sound:{nome_salvo}]"

                try:
                    invoke(
                        "updateNoteFields",
                        note={"id": note_id, "fields": {destino: etiqueta}},
                    )
                except ErroAnki as e:
                    self.registro.aviso(
                        "UPDATE_FALHOU",
                        "Não consegui gravar o campo",
                        f"Nota {note_id}, campo '{destino}': {e}",
                        "Confira se o campo existe no tipo de nota e no "
                        "template do card.",
                    )
                    falhas += 1
                    continue

                gerados += 1
                self._log("ok", f"OK -> {nome_salvo}")

        self._log(
            "ok",
            f"Concluído: {gerados} áudio(s), {pulados} pulado(s), {falhas} falha(s).",
        )

        if falhas:
            self.registro.aviso(
                "COM_FALHAS",
                "O trabalho terminou com falhas",
                f"{falhas} campo(s) não puderam ser gerados.",
                "Veja as mensagens no log acima. As causas comuns são voz "
                "inválida, internet cair e campo faltando no tipo de nota.",
            )
