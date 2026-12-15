"""Testes com navegador de verdade, contra um "LinkedIn de mentira" local.

Não tocam o LinkedIn real. Rode com: uv run pytest -m navegador
No Windows usam o Chrome instalado. Para usar outro, defina RADAR_NAVEGADOR_CANAL
ou RADAR_NAVEGADOR_EXECUTAVEL antes de rodar.
"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from radar.config import Settings
from radar.diagnostico import navegadores
from radar.linkedin.sessao import (
    EstadoSessao,
    LoginTempoEsgotado,
    fazer_login,
    importar_cookie_de_sessao,
    tem_cookie_de_sessao,
    verificar_sessao,
)
from radar.navegador import NavegadorIndisponivel, abrir_navegador

pytestmark = pytest.mark.navegador

VALIDO = "AQEvalido" + "x" * 30
EXPIRADO = "AQEexpirado" + "x" * 30


def _pagina_que_loga(destino: str) -> bytes:
    """Imita a tela de login: meio segundo depois, grava o cookie e segue para `destino`."""
    return f"""<!doctype html><title>login</title>
<script>
setTimeout(() => {{
  document.cookie = "li_at={VALIDO}; max-age=3600; path=/";
  location.href = "{destino}";
}}, 500);
</script>""".encode()


class _FalsoLinkedIn(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 (nome exigido pelo http.server)
        logado = f"li_at={VALIDO}" in (self.headers.get("Cookie") or "")
        if self.path.startswith("/feed"):
            if logado:
                return self._responder(b"<!doctype html><title>feed</title>")
            return self._redirecionar("/authwall?trk=teste")
        if self.path.startswith("/login-intersticial"):
            return self._responder(_pagina_que_loga("/check/add-phone"))
        if self.path.startswith("/login-nunca"):
            return self._responder(b"<!doctype html><title>login parado</title>")
        if self.path.startswith("/login"):
            return self._responder(_pagina_que_loga("/feed/"))
        return self._responder(b"<!doctype html><title>outra</title>")

    def _responder(self, corpo):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(corpo)

    def _redirecionar(self, destino):
        self.send_response(302)
        self.send_header("Location", destino)
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture
def site():
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _FalsoLinkedIn)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()


@pytest.fixture
def settings(tmp_path):
    return Settings(dados_dir=tmp_path, navegador_visivel=False)


def test_login_manual_fica_salvo_entre_execucoes(settings, site):
    feed = f"{site}/feed/"
    with abrir_navegador(settings) as contexto:
        assert verificar_sessao(contexto, url_feed=feed) is EstadoSessao.SEM_LOGIN
        estado = fazer_login(contexto, timeout_ms=10_000, url_feed=feed, url_login=f"{site}/login")
        assert estado is EstadoSessao.ATIVA

    with abrir_navegador(settings) as contexto:  # abre de novo, do zero
        assert verificar_sessao(contexto, url_feed=feed) is EstadoSessao.ATIVA


def test_login_percebido_mesmo_sem_chegar_ao_feed(settings, site):
    with abrir_navegador(settings) as contexto:
        estado = fazer_login(
            contexto,
            timeout_ms=10_000,
            url_feed=f"{site}/feed/",
            url_login=f"{site}/login-intersticial",
        )
        assert estado is EstadoSessao.ATIVA
        assert contexto.pages[0].url.endswith("/check/add-phone")


def test_login_ja_ativo_retorna_na_hora(settings, site):
    urls = {"url_feed": f"{site}/feed/", "url_login": f"{site}/login"}
    with abrir_navegador(settings) as contexto:
        fazer_login(contexto, timeout_ms=10_000, **urls)
        assert fazer_login(contexto, timeout_ms=1, **urls) is EstadoSessao.ATIVA


def test_login_tempo_esgotado(settings, site):
    with abrir_navegador(settings) as contexto, pytest.raises(LoginTempoEsgotado):
        fazer_login(
            contexto,
            timeout_ms=1_500,
            url_feed=f"{site}/feed/",
            url_login=f"{site}/login-nunca",
            intervalo_ms=200,
        )


def test_cookie_importado_vira_sessao_salva(settings, site):
    feed = f"{site}/feed/"
    with abrir_navegador(settings) as contexto:
        importar_cookie_de_sessao(contexto, VALIDO, url_feed=feed)
        assert tem_cookie_de_sessao(contexto, url_feed=feed)
        assert verificar_sessao(contexto, url_feed=feed) is EstadoSessao.ATIVA

    with abrir_navegador(settings) as contexto:
        assert verificar_sessao(contexto, url_feed=feed) is EstadoSessao.ATIVA


def test_cookie_expirado_nao_vira_sessao(settings, site):
    feed = f"{site}/feed/"
    with abrir_navegador(settings) as contexto:
        importar_cookie_de_sessao(contexto, EXPIRADO, url_feed=feed)
        assert verificar_sessao(contexto, url_feed=feed) is EstadoSessao.SEM_LOGIN


def test_navegador_inexistente_da_erro_claro(tmp_path):
    settings = Settings(dados_dir=tmp_path, navegador_executavel=tmp_path / "nao-existe.exe")
    with pytest.raises(NavegadorIndisponivel) as erro, abrir_navegador(settings):
        pass
    assert "não está instalado" in str(erro.value)


def test_diagnostico_acha_ao_menos_um_navegador(settings, site):
    resultados = navegadores(settings, url=f"{site}/login")
    assert resultados[0].situacao == "ok"  # o Playwright iniciou
    abertos = [r for r in resultados if r.nome.startswith("Navegador") and r.situacao == "ok"]
    assert abertos, [(r.nome, r.situacao, r.detalhe) for r in resultados]
    assert "HTTP 200" in abertos[0].detalhe
