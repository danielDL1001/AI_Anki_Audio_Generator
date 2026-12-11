"""Servidor HTTP local da interface gráfica.

Só biblioteca padrão: ``http.server``. A página fica em ``src/web`` e a
API devolve JSON.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

try:
    from . import engine
except ImportError:  # executado como script solto
    import engine  # type: ignore[no-redef]


TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


class App:
    """Estado da aplicação: log, trabalho atual e última checagem."""

    def __init__(self):
        self.registro = engine.Registro()
        self.trabalho = None
        self.lock = threading.Lock()
        self.anki = None
        self.voz = engine.voz_padrao()
        self.ffmpeg = bool(engine.cli.FFMPEG_OK)

    # ---------- estado ----------

    def estado(self, desde=0):
        with self.lock:
            rodando = bool(self.trabalho and self.trabalho.rodando)
            return {
                "ok": True,
                "eventos": self.registro.desde(desde),
                "proximo": self.registro.ultimo_id,
                "rodando": rodando,
                "anki": self.anki,
                "ffmpeg": self.ffmpeg,
                "voz": self.voz,
                "url_anki": engine.url_anki(),
            }

    def checar(self):
        info = engine.verificar_anki()
        with self.lock:
            self.anki = info
        return info

    # ---------- ações ----------

    def definir_voz(self, voz):
        voz = (voz or "").strip()
        if not voz:
            return False
        with self.lock:
            self.voz = voz
        preferencias = engine.carregar_preferencias()
        preferencias["voz"] = voz
        engine.salvar_preferencias(preferencias)
        return True

    def analisar(self):
        return engine.analisar()

    def iniciar(self, voz, refazer, selecao):
        with self.lock:
            if self.trabalho and self.trabalho.rodando:
                return False, "Já existe um trabalho em execução."

            if voz and voz.strip():
                self.voz = voz.strip()

            self.trabalho = engine.Trabalho(
                self.registro, self.voz, bool(refazer), selecao or {}
            )
            self.trabalho.iniciar()

        return True, "Trabalho iniciado."

    def cancelar(self):
        with self.lock:
            if self.trabalho and self.trabalho.rodando:
                self.trabalho.cancelar()
                return True
        return False


class _Handler(BaseHTTPRequestHandler):
    server_version = "AnkiTTSGui/1.0"

    def log_message(self, *args):  # silencia o log padrão no terminal
        pass

    @property
    def app(self):
        return self.server.app  # type: ignore[attr-defined]

    # ---------- respostas ----------

    def _json(self, dados, status=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _bytes(self, corpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, nome):
        caminho = engine.PASTA_WEB / nome

        if not caminho.is_file():
            self._json({"ok": False, "erro": "Arquivo não encontrado"}, 404)
            return

        corpo = caminho.read_bytes()
        tipo = TIPOS.get(caminho.suffix.lower(), "application/octet-stream")

        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _corpo(self):
        tamanho = int(self.headers.get("Content-Length", 0) or 0)
        if tamanho <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except ValueError:
            return {}

    # ---------- GET ----------

    def do_GET(self):
        rota = urlparse(self.path)

        if rota.path in ("/", "/index.html"):
            self._arquivo("index.html")
            return

        if rota.path in ("/styles.css", "/app.js"):
            self._arquivo(rota.path.lstrip("/"))
            return

        if rota.path == "/api/state":
            consulta = parse_qs(rota.query)
            try:
                desde = int(consulta.get("since", ["0"])[0] or 0)
            except ValueError:
                desde = 0
            self._json(self.app.estado(desde))
            return

        if rota.path == "/api/voices":
            consulta = parse_qs(rota.query)
            forcar = consulta.get("refresh", ["0"])[0] in ("1", "true")
            try:
                vozes = engine.listar_vozes(forcar=forcar)
            except Exception as e:
                self._json(
                    {
                        "ok": False,
                        "erro": (
                            "Não consegui baixar a lista de vozes do Edge-TTS "
                            f"({type(e).__name__}: {e})."
                        ),
                        "dica": "Confira a conexão com a internet e tente de novo.",
                    },
                    502,
                )
                return
            self._json({"ok": True, "vozes": vozes})
            return

        self._json({"ok": False, "erro": "Rota não encontrada"}, 404)

    def _previa(self, corpo):
        """Gera um MP3 de teste e devolve o áudio (não JSON).

        Funciona com o Anki fechado: só depende do Edge-TTS.
        """

        voz = (corpo.get("voz") or self.app.voz or "").strip()

        try:
            audio = engine.gerar_previa(voz, corpo.get("texto"))
        except engine.ErroPrevia as e:
            self._json({"ok": False, "erro": str(e), "dica": e.dica}, 502)
            return

        self.app.registro.adicionar("info", f"Prévia da voz '{voz}' gerada.")
        self._bytes(audio, "audio/mpeg")

    # ---------- POST ----------

    def do_POST(self):
        rota = urlparse(self.path)
        corpo = self._corpo()

        try:
            if rota.path == "/api/check":
                info = self.app.checar()
                self._json(
                    {"ok": True, "anki": info, "ffmpeg": self.app.ffmpeg}
                )
                return

            if rota.path == "/api/scan":
                self._json({"ok": True, **self.app.analisar()})
                return

            if rota.path == "/api/preview":
                self._previa(corpo)
                return

            if rota.path == "/api/run":
                ok, mensagem = self.app.iniciar(
                    corpo.get("voz"), corpo.get("refazer"), corpo.get("selecao")
                )
                self._json({"ok": ok, "mensagem": mensagem}, 200 if ok else 409)
                return

            if rota.path == "/api/cancel":
                ok = self.app.cancelar()
                self._json({"ok": ok})
                return

            if rota.path == "/api/voice":
                ok = self.app.definir_voz(corpo.get("voz", ""))
                self._json({"ok": ok})
                return

            self._json({"ok": False, "erro": "Rota não encontrada"}, 404)

        except engine.ErroAnki as e:
            self._json({"ok": False, "erro": str(e), "dica": e.dica}, 502)
        except Exception as e:  # noqa: BLE001 -- a interface mostra o erro
            self._json(
                {"ok": False, "erro": f"{type(e).__name__}: {e}", "dica": ""}, 500
            )


def criar_servidor(host="127.0.0.1", porta=8000):
    """Cria o servidor. Se a porta estiver ocupada, tenta as seguintes."""

    app = App()
    ultimo_erro = None

    for tentativa in range(20):
        try:
            servidor = ThreadingHTTPServer((host, porta + tentativa), _Handler)
            servidor.daemon_threads = True
            servidor.app = app
            return servidor
        except OSError as e:
            ultimo_erro = e

    raise OSError(
        f"Não consegui abrir uma porta para a interface ({ultimo_erro})."
    )
