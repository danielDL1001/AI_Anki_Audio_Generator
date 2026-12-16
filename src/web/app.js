/* Anki TTS - interface gráfica (front end, sem dependências) */

(function () {
  "use strict";

  var $ = function (sel) { return document.querySelector(sel); };

  var proximo = 0;
  var rodando = false;
  var vozes = null;
  var sexoFiltro = "";
  var vozDefinida = false;
  var maxToasts = 4;
  var previaUrl = null;
  var previaPedido = null;
  var TEMA_CHAVE = "anki-tts-tema";
  var TEXTO_PREVIA = "“Ouvir prévia” gera um áudio de teste com a voz escolhida " +
    "e toca aqui. Não precisa do Anki nem do pygame.";

  // ---------- utilidades ----------

  function criar(tag, classe, texto) {
    var node = document.createElement(tag);
    if (classe) node.className = classe;
    if (texto !== undefined && texto !== null) node.textContent = texto;
    return node;
  }

  function hora(ts) {
    var d = new Date((ts || Date.now() / 1000) * 1000);
    return d.toTimeString().slice(0, 8);
  }

  function semAcento(texto) {
    return (texto || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  async function api(caminho, opcoes) {
    var resposta = await fetch(caminho, opcoes);
    var dados = {};

    try {
      dados = await resposta.json();
    } catch (erro) {
      dados = {};
    }

    if (!dados.ok) {
      var falha = new Error(dados.erro || "Falha na chamada " + caminho +
        " (HTTP " + resposta.status + ")");
      falha.dica = dados.dica || "";
      throw falha;
    }

    return dados;
  }

  function postJson(caminho, corpo) {
    return api(caminho, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo || {})
    });
  }

  // ---------- avisos (widgets) ----------

  function mostrarAviso(titulo, texto, dica, nivel) {
    var caixa = $("#toasts");
    var toast = criar("div", "toast" + (nivel === "erro" ? " erro" : ""));

    var topo = criar("div", "toast-topo");
    topo.appendChild(criar("span", "toast-titulo", titulo));

    var fechar = criar("button", "toast-fechar", "✕");
    fechar.type = "button";
    fechar.setAttribute("aria-label", "Fechar aviso");
    fechar.addEventListener("click", function () { toast.remove(); });
    topo.appendChild(fechar);

    toast.appendChild(topo);

    if (texto) toast.appendChild(criar("div", "toast-texto", texto));
    if (dica) toast.appendChild(criar("div", "toast-dica", dica));

    caixa.appendChild(toast);

    while (caixa.children.length > maxToasts) {
      caixa.firstElementChild.remove();
    }
  }

  function avisoDeErro(erro, titulo) {
    mostrarAviso(
      titulo || "Não deu certo",
      erro && erro.message ? erro.message : String(erro),
      (erro && erro.dica) || "",
      "erro"
    );
  }

  // ---------- log ----------

  function adicionarLinha(nivel, texto, ts) {
    var log = $("#log");
    var vazio = log.querySelector(".log-vazio");
    if (vazio) vazio.remove();

    var linha = criar("div", "log-linha" + (nivel && nivel !== "info" ? " " + nivel : ""));
    linha.appendChild(criar("span", "hora", hora(ts)));
    linha.appendChild(criar("span", "texto", texto));
    log.appendChild(linha);

    while (log.children.length > 900) {
      log.firstElementChild.remove();
    }

    log.scrollTop = log.scrollHeight;
  }

  function evento(ev) {
    if (ev.tipo === "aviso" && ev.aviso) {
      adicionarLinha("aviso", "AVISO: " + ev.aviso.titulo + " — " + ev.aviso.texto, ev.ts);
      mostrarAviso(ev.aviso.titulo, ev.aviso.texto, ev.aviso.dica, "aviso");
      return;
    }

    adicionarLinha(ev.nivel, ev.texto, ev.ts);
  }

  // ---------- estado / conexão ----------

  function aplicarStatus(dados) {
    var anki = dados.anki;
    var pillAnki = $("#pill-anki");
    var txtAnki = $("#txt-anki");
    var pillFfmpeg = $("#pill-ffmpeg");
    var txtFfmpeg = $("#txt-ffmpeg");

    pillAnki.className = "pill";
    txtAnki.textContent = "Anki: verificando…";

    if (!anki) {
      txtAnki.textContent = "Anki: não verificado";
    } else if (anki.ok) {
      pillAnki.classList.add("ok");
      txtAnki.textContent = anki.modo === "android"
        ? "AnkiconnectAndroid conectado"
        : anki.modo === "limitado"
          ? "AnkiConnect conectado"
          : "Anki conectado";
      pillAnki.title = "AnkiConnect em " + anki.url +
        (anki.versao ? " (versão " + anki.versao + ")" : "");
    } else {
      pillAnki.classList.add("erro");
      txtAnki.textContent = "Anki desconectado";
      pillAnki.title = anki.erro || "";
    }

    pillFfmpeg.className = "pill " + (dados.ffmpeg ? "ok" : "aviso");
    txtFfmpeg.textContent = dados.ffmpeg ? "ffmpeg: ok" : "ffmpeg: ausente";
    pillFfmpeg.title = dados.ffmpeg
      ? "O ffmpeg está disponível."
      : "Sem ffmpeg, só os cards Cloze falham.";

    if (!vozDefinida && dados.voz) {
      $("#voz").value = dados.voz;
      vozDefinida = true;
    }

    if (typeof dados.rodando === "boolean") {
      definirRodando(dados.rodando);
    }
  }

  function definirRodando(valor) {
    rodando = !!valor;
    $("#btn-run").disabled = rodando;
    $("#btn-scan").disabled = rodando;
    $("#btn-stop").disabled = !rodando;
    $("#log-info").textContent = rodando ? "trabalho em andamento…" : "aguardando";
  }

  async function atualizar() {
    try {
      var dados = await api("/api/state?since=" + proximo);
      dados.eventos.forEach(evento);
      proximo = dados.proximo;
      aplicarStatus(dados);
    } catch (erro) {
      // servidor ainda subindo: tenta de novo sem barulho
    }

    window.setTimeout(atualizar, rodando ? 700 : 1500);
  }

  async function verificar() {
    try {
      var dados = await postJson("/api/check", {});
      aplicarStatus({ anki: dados.anki, ffmpeg: dados.ffmpeg });

      if (dados.anki.ok) {
        adicionarLinha("ok", "AnkiConnect respondeu em " + dados.anki.url +
          (dados.anki.versao ? " (versão " + dados.anki.versao + ")" : ""));
        if (dados.anki.criacao_de_campos === false) {
          mostrarAviso("Modo AnkiconnectAndroid", dados.anki.dica,
            "Os campos de áudio precisam já existir no tipo de nota.", "aviso");
        } else if (dados.anki.dica) {
          adicionarLinha("aviso", dados.anki.dica);
        }
      } else {
        adicionarLinha("erro", "AnkiConnect indisponível: " + dados.anki.erro);
        mostrarAviso("Anki não conectado", dados.anki.erro, dados.anki.dica, "erro");
      }
    } catch (erro) {
      avisoDeErro(erro, "Não consegui verificar o Anki");
    }
  }

  // ---------- análise ----------

  function renderizarModelos(dados) {
    var caixa = $("#modelos");
    var cartao = $("#cartao-modelos");
    caixa.textContent = "";

    if (!dados.modelos.length) {
      cartao.hidden = true;
      $("#resumo-scan").textContent = "Nenhum tipo de nota para mostrar.";
      return;
    }

    dados.modelos.forEach(function (modelo) {
      var bloco = criar("div", "modelo");

      var topo = criar("div", "modelo-topo");
      topo.appendChild(criar("strong", null, modelo.nome));
      topo.appendChild(criar("span", "contagem", modelo.total + " nota(s)"));
      bloco.appendChild(topo);

      if (!modelo.campos.length) {
        bloco.appendChild(criar("p", "dica",
          modelo.configurado
            ? "Os campos configurados não existem nestas notas."
            : "Tipo de nota sem configuração. Rode 'python main.py' e use a opção 2."));
      }

      modelo.campos.forEach(function (campo) {
        var linha = criar("label", "campo-linha");

        var check = document.createElement("input");
        check.type = "checkbox";
        check.checked = true;
        check.dataset.modelo = modelo.nome;
        check.dataset.destino = campo.destino;
        linha.appendChild(check);

        linha.appendChild(criar("span", "campo-nome", campo.destino));

        var papel = campo.papel === "normal" ? "texto" : "cloze";
        var etiqueta = criar("span", "etiqueta" + (papel === "cloze" ? " cloze" : ""), papel);
        linha.appendChild(etiqueta);

        linha.appendChild(criar("span", "etiqueta",
          "de " + campo.origem));

        if (campo.com_audio) {
          linha.appendChild(criar("span", "etiqueta tem-audio",
            campo.com_audio + " com áudio"));
        }

        bloco.appendChild(linha);
      });

      caixa.appendChild(bloco);
    });

    cartao.hidden = false;
    $("#resumo-scan").textContent =
      dados.total + " card(s) com a tag 'audio' em " + dados.modelos.length +
      " tipo(s) de nota.";
  }

  async function analisar() {
    $("#btn-scan").disabled = true;
    $("#resumo-scan").textContent = "Analisando…";

    try {
      var dados = await postJson("/api/scan", {});
      renderizarModelos(dados);
      adicionarLinha("info", "Análise: " + dados.total + " card(s) encontrados.");

      (dados.avisos || []).forEach(function (aviso) {
        adicionarLinha("aviso", "AVISO: " + aviso.titulo + " — " + aviso.texto);
        mostrarAviso(aviso.titulo, aviso.texto, aviso.dica, "aviso");
      });

      if (!dados.avisos || !dados.avisos.length) {
        mostrarAviso("Análise concluída",
          dados.total + " card(s) prontos para gerar áudio.", "", "ok");
      }
    } catch (erro) {
      $("#resumo-scan").textContent = "Falha na análise.";
      avisoDeErro(erro, "Não consegui analisar os cards");
    } finally {
      $("#btn-scan").disabled = rodando;
    }
  }

  // ---------- gerar ----------

  function selecaoAtual() {
    var selecao = {};

    document.querySelectorAll("#modelos input[type=checkbox]").forEach(function (check) {
      if (!check.checked) return;
      var modelo = check.dataset.modelo;
      selecao[modelo] = selecao[modelo] || [];
      selecao[modelo].push(check.dataset.destino);
    });

    return selecao;
  }

  async function gerar() {
    var voz = $("#voz").value.trim();
    var selecao = selecaoAtual();

    if (!voz) {
      mostrarAviso("Voz vazia",
        "Digite o nome de uma voz ou use 'Listar vozes'.",
        "Exemplo: pt-BR-FranciscaNeural", "erro");
      return;
    }

    if (!Object.keys(selecao).length) {
      mostrarAviso("Nada selecionado",
        "Clique em 'Analisar cards' e marque ao menos um campo.",
        "", "erro");
      return;
    }

    try {
      await postJson("/api/run", {
        voz: voz,
        refazer: $("#refazer").checked,
        selecao: selecao
      });

      definirRodando(true);
      adicionarLinha("info", "Trabalho iniciado com a voz " + voz + ".");
      await postJson("/api/voice", { voz: voz });
    } catch (erro) {
      avisoDeErro(erro, "Não consegui iniciar o trabalho");
    }
  }

  async function parar() {
    try {
      await postJson("/api/cancel", {});
      adicionarLinha("aviso", "Pedido de parada enviado…");
    } catch (erro) {
      avisoDeErro(erro, "Não consegui parar");
    }
  }

  // ---------- modal de vozes ----------

  async function carregarVozes(forcar) {
    var lista = $("#lista-vozes");
    lista.textContent = "";
    lista.appendChild(criar("p", "dica", "Carregando vozes do Edge-TTS…"));

    try {
      var dados = await api("/api/voices" + (forcar ? "?refresh=1" : ""));
      vozes = dados.vozes;
      renderizarVozes();
    } catch (erro) {
      lista.textContent = "";
      lista.appendChild(criar("p", "dica", "Não consegui carregar a lista."));
      avisoDeErro(erro, "Falha ao listar as vozes");
    }
  }

  function renderizarVozes() {
    var lista = $("#lista-vozes");
    var termo = semAcento($("#busca-voz").value.trim());
    var atual = $("#voz").value.trim();

    lista.textContent = "";
    $("#voz-atual").textContent = atual ? "Voz atual: " + atual : "Nenhuma voz escolhida";

    if (!vozes) return;

    var filtradas = vozes.filter(function (voz) {
      if (sexoFiltro && voz.genero !== sexoFiltro) return false;
      if (!termo) return true;
      return semAcento(voz.nome).indexOf(termo) >= 0 ||
        semAcento(voz.lingua).indexOf(termo) >= 0 ||
        semAcento(voz.pais).indexOf(termo) >= 0 ||
        semAcento(voz.idioma + "-" + voz.regiao).indexOf(termo) >= 0;
    });

    if (!filtradas.length) {
      lista.appendChild(criar("p", "dica", "Nenhuma voz encontrada com esse filtro."));
      return;
    }

    var grupos = {};

    filtradas.forEach(function (voz) {
      var chave = voz.idioma + "|" + voz.regiao;
      grupos[chave] = grupos[chave] || { voz: voz, itens: [] };
      grupos[chave].itens.push(voz);
    });

    Object.keys(grupos).sort(function (a, b) {
      var ga = grupos[a].voz;
      var gb = grupos[b].voz;
      return ga.lingua.localeCompare(gb.lingua, "pt-BR") ||
        ga.pais.localeCompare(gb.pais, "pt-BR");
    }).forEach(function (chave) {
      var grupo = grupos[chave];
      var cabeca = grupo.voz;
      var bloco = criar("div", "grupo-vozes");

      bloco.appendChild(criar("div", "grupo-titulo",
        cabeca.bandeira + "  " + cabeca.lingua + " · " + cabeca.pais +
        "  (" + cabeca.idioma + "-" + cabeca.regiao + ")"));

      grupo.itens.forEach(function (voz) {
        var botao = criar("button", "voz" + (voz.nome === atual ? " escolhida" : ""));
        botao.type = "button";
        botao.title = "Usar " + voz.nome;
        botao.appendChild(criar("span", "voz-nome", voz.nome));
        botao.appendChild(criar("span", "sexo " + voz.genero, voz.genero));

        botao.addEventListener("click", function () {
          $("#voz").value = voz.nome;
          $("#voz-atual").textContent = "Voz atual: " + voz.nome;
          $("#modal-vozes").hidden = true;
          limparPrevia();
          adicionarLinha("info", "Voz escolhida: " + voz.nome);

          postJson("/api/voice", { voz: voz.nome }).catch(function () {
            mostrarAviso("Voz não salva",
              "A voz foi usada nesta sessão, mas não consegui gravar a preferência.",
              "Confira a permissão de escrita na pasta home.", "aviso");
          });
        });

        bloco.appendChild(botao);
      });

      lista.appendChild(bloco);
    });
  }

  function abrirVozes() {
    $("#modal-vozes").hidden = false;
    if (!vozes) carregarVozes(false);
    else renderizarVozes();
    window.setTimeout(function () { $("#busca-voz").focus(); }, 30);
  }

  // ---------- tema ----------

  function temaAtual() {
    return document.documentElement.dataset.tema === "claro" ? "claro" : "escuro";
  }

  function aplicarTema(tema, salvar) {
    var claro = tema === "claro";

    if (claro) document.documentElement.dataset.tema = "claro";
    else delete document.documentElement.dataset.tema;

    document.documentElement.style.colorScheme = claro ? "light" : "dark";

    var botao = $("#btn-tema");
    botao.textContent = claro ? "🌙 Tema escuro" : "☀️ Tema claro";
    botao.setAttribute("aria-pressed", claro ? "true" : "false");
    botao.title = claro ? "Mudar para o tema escuro" : "Mudar para o tema claro";

    if (salvar) {
      try { localStorage.setItem(TEMA_CHAVE, claro ? "claro" : "escuro"); } catch (erro) {}
    }
  }

  // ---------- prévia da voz ----------

  function limparPrevia() {
    var audio = $("#previa-audio");

    audio.pause();
    audio.removeAttribute("src");
    audio.hidden = true;

    if (previaUrl) {
      URL.revokeObjectURL(previaUrl);
      previaUrl = null;
    }

    $("#previa-status").textContent = TEXTO_PREVIA;
  }

  async function ouvirPrevia() {
    var voz = $("#voz").value.trim();
    var botao = $("#btn-previa");
    var audio = $("#previa-audio");
    var status = $("#previa-status");

    if (!voz) {
      mostrarAviso("Voz vazia",
        "Digite o nome de uma voz ou use 'Listar vozes'.",
        "Exemplo: pt-BR-FranciscaNeural", "erro");
      return;
    }

    if (previaPedido) previaPedido.abort();

    var controle = new AbortController();
    previaPedido = controle;
    var relogio = window.setTimeout(function () { controle.abort(); }, 60000);

    botao.disabled = true;
    botao.textContent = "Gerando…";
    status.textContent = "Gerando a prévia com " + voz + "…";

    try {
      var resposta = await fetch("/api/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ voz: voz }),
        signal: controle.signal
      });

      if (!resposta.ok) {
        var dados = {};
        try { dados = await resposta.json(); } catch (erroJson) { dados = {}; }

        var falha = new Error(dados.erro ||
          "Falha ao gerar a prévia (HTTP " + resposta.status + ")");
        falha.dica = dados.dica || "";
        throw falha;
      }

      var blob = await resposta.blob();
      if (!blob.size) throw new Error("O Edge-TTS devolveu um áudio vazio.");

      if (previaUrl) URL.revokeObjectURL(previaUrl);
      previaUrl = URL.createObjectURL(blob);

      audio.src = previaUrl;
      audio.hidden = false;

      var tocando = audio.play();
      if (tocando && tocando.catch) {
        tocando.catch(function () {
          status.textContent = "A prévia está pronta. Clique em play no player.";
        });
      }

      status.textContent = "Prévia com " + voz + " — " +
        Math.max(1, Math.round(blob.size / 1024)) + " KB.";
      adicionarLinha("ok", "Prévia gerada com a voz " + voz + ".");
    } catch (erro) {
      if (erro.name === "AbortError") {
        status.textContent = "A prévia foi cancelada ou demorou demais.";
        mostrarAviso("Prévia cancelada",
          "O Edge-TTS não respondeu em 60 segundos.",
          "Confira a conexão com a internet e tente de novo.", "erro");
      } else {
        status.textContent = "Falha ao gerar a prévia.";
        avisoDeErro(erro, "Não consegui gerar a prévia");
      }
    } finally {
      window.clearTimeout(relogio);
      if (previaPedido === controle) previaPedido = null;
      botao.disabled = false;
      botao.textContent = "▶ Ouvir prévia";
    }
  }

  // ---------- eventos ----------

  $("#btn-check").addEventListener("click", verificar);
  $("#btn-scan").addEventListener("click", analisar);
  $("#btn-run").addEventListener("click", gerar);
  $("#btn-stop").addEventListener("click", parar);
  $("#btn-vozes").addEventListener("click", abrirVozes);
  $("#btn-previa").addEventListener("click", ouvirPrevia);
  $("#btn-tema").addEventListener("click", function () {
    aplicarTema(temaAtual() === "claro" ? "escuro" : "claro", true);
  });
  $("#fechar-vozes").addEventListener("click", function () {
    $("#modal-vozes").hidden = true;
  });
  $("#recarregar-vozes").addEventListener("click", function () {
    carregarVozes(true);
  });
  $("#busca-voz").addEventListener("input", renderizarVozes);
  $("#btn-limpar").addEventListener("click", function () {
    $("#log").textContent = "";
    $("#log").appendChild(criar("p", "log-vazio", "O log aparece aqui."));
  });

  $("#chips-sexo").addEventListener("click", function (ev) {
    var alvo = ev.target.closest(".chip");
    if (!alvo) return;

    sexoFiltro = alvo.dataset.sexo;
    document.querySelectorAll("#chips-sexo .chip").forEach(function (chip) {
      chip.classList.toggle("ativo", chip === alvo);
    });
    renderizarVozes();
  });

  $("#modal-vozes").addEventListener("click", function (ev) {
    if (ev.target === $("#modal-vozes")) $("#modal-vozes").hidden = true;
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !$("#modal-vozes").hidden) {
      $("#modal-vozes").hidden = true;
    }
  });

  $("#voz").addEventListener("change", function () {
    var valor = $("#voz").value.trim();
    limparPrevia();
    if (valor) {
      postJson("/api/voice", { voz: valor }).catch(function () {});
    }
  });

  // ---------- início ----------

  aplicarTema(temaAtual(), false);
  atualizar();
  verificar();
})();
