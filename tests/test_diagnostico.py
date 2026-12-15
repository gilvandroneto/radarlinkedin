import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from radar.config import Settings
from radar.diagnostico import Verificacao, perfil, recomendacao, rede
from radar.navegador import resumir_erro


@pytest.mark.parametrize(
    ("mensagem", "causa"),
    [
        (
            "BrowserType.launch_persistent_context: Chromium distribution 'chrome' is not found "
            "at C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "não está instalado",
        ),
        (
            "BrowserType.launch_persistent_context: Executable doesn't exist at C:\\x\\chrome.exe",
            "não está instalado",
        ),
        (
            "Target page, context or browser has been closed\nBrowser logs:\n"
            "Opening in existing browser session.",
            "já está aberto",
        ),
        ("Target page, context or browser has been closed", "fechou logo depois de abrir"),
        ("spawn EACCES", "antivírus"),
        ("Timeout 60000ms exceeded.", "demorou demais"),
    ],
)
def test_resumir_erro_traduz_causas_conhecidas(mensagem, causa):
    resumo = resumir_erro(Exception(mensagem))
    assert causa in resumo
    assert mensagem.splitlines()[0][:50] in resumo  # mantém a mensagem original para depurar


def test_resumir_erro_desconhecido_devolve_primeira_linha():
    assert resumir_erro(Exception("algo novo\ncom detalhes")) == "algo novo"


def _resultados(**navegadores):
    itens = [Verificacao("Rede até o LinkedIn", "ok", "")]
    itens += [
        Verificacao(f"Navegador {nome}", situacao, "") for nome, situacao in navegadores.items()
    ]
    return itens


def test_recomenda_o_configurado_quando_ele_funciona(tmp_path):
    ok, texto = recomendacao(_resultados(chrome="ok", msedge="ok"), Settings(dados_dir=tmp_path))
    assert ok
    assert "uv run radar login" in texto


def test_recomenda_outro_navegador_quando_o_configurado_falha(tmp_path):
    ok, texto = recomendacao(
        _resultados(chrome="falha", msedge="ok", chromium="aviso"), Settings(dados_dir=tmp_path)
    )
    assert ok
    assert "--navegador msedge" in texto
    assert "RADAR_NAVEGADOR_CANAL=msedge" in texto


def test_sem_navegador_nenhum_pede_a_saida(tmp_path):
    ok, texto = recomendacao(
        _resultados(chrome="falha", msedge="falha", chromium="aviso"), Settings(dados_dir=tmp_path)
    )
    assert not ok
    assert "Copie esta saída" in texto


def test_navegador_abre_mas_nao_carrega(tmp_path):
    resultados = [
        Verificacao("Rede até o LinkedIn", "ok", ""),
        Verificacao("Navegador chrome", "aviso", "abre (Chrome 141), mas não carregou o LinkedIn"),
        Verificacao("Navegador msedge", "falha", "não está instalado"),
    ]
    ok, texto = recomendacao(resultados, Settings(dados_dir=tmp_path))
    assert not ok
    assert "não carrega o LinkedIn" in texto
    assert "chrome" in texto


def test_sem_rede_aponta_a_rede(tmp_path):
    resultados = [
        Verificacao("Rede até o LinkedIn", "falha", ""),
        Verificacao("Navegador chrome", "falha", ""),
    ]
    ok, texto = recomendacao(resultados, Settings(dados_dir=tmp_path))
    assert not ok
    assert "rede" in texto


def test_perfil_aponta_janela_aberta(tmp_path):
    settings = Settings(dados_dir=tmp_path)
    assert perfil(settings).situacao == "aviso"  # ainda não existe
    settings.perfil_navegador_dir.mkdir(parents=True)
    assert perfil(settings).situacao == "ok"
    (settings.perfil_navegador_dir / "lockfile").write_text("")
    assert "aberta" in perfil(settings).detalhe


class _Responde999(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(999)  # o LinkedIn costuma responder 999 para quem não é navegador
        self.end_headers()

    def log_message(self, *args):
        pass


def test_rede_conta_qualquer_resposta_http_como_ok():
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Responde999)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        resultado = rede(f"http://127.0.0.1:{servidor.server_port}/login", timeout=5)
    finally:
        servidor.shutdown()
    assert resultado.situacao == "ok"
    assert "999" in resultado.detalhe


def test_rede_sem_acesso_e_falha():
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Responde999)
    porta = servidor.server_port
    servidor.server_close()  # porta fechada: ninguém atende
    assert rede(f"http://127.0.0.1:{porta}/login", timeout=2).situacao == "falha"
