"""Login e verificação de sessão no LinkedIn.

Há duas formas de entrar, e o Radar nunca vê nem guarda a sua senha em nenhuma delas:

1. **Manual** (`radar login`): o Radar abre a tela de login e espera você entrar, inclusive
   na verificação em duas etapas. Ele percebe o login pelo cookie de sessão (`li_at`).
2. **Por cookie** (`radar login --cookie`): você copia o `li_at` do navegador em que já está
   logado e o Radar grava esse cookie no perfil dele.

Nos dois casos, a sessão fica salva no perfil de navegador do Radar.
"""

import time
from enum import StrEnum
from urllib.parse import urlparse

from playwright.sync_api import BrowserContext, Page
from playwright.sync_api import Error as ErroPlaywright

URL_FEED = "https://www.linkedin.com/feed/"
URL_LOGIN = "https://www.linkedin.com/login"
COOKIE_SESSAO = "li_at"

_UM_ANO_EM_SEGUNDOS = 365 * 24 * 3600
_ERROS_SEGUIDOS_TOLERADOS = 3


class EstadoSessao(StrEnum):
    ATIVA = "ativa"
    SEM_LOGIN = "sem_login"
    VERIFICACAO = "verificacao"  # o LinkedIn pediu captcha ou checagem de segurança


class LoginCancelado(Exception):
    """A janela do navegador foi fechada antes de o login terminar."""


class LoginTempoEsgotado(Exception):
    """O tempo para concluir o login acabou."""


def classificar_url(url: str) -> EstadoSessao:
    """Diz em que estado a sessão está, olhando para onde o LinkedIn levou o navegador.

    Só conta como ATIVA quem chegou ao feed. Tela de login, authwall, a home de visitante
    ou qualquer outra coisa contam como SEM_LOGIN.
    """
    caminho = urlparse(url).path
    if caminho.startswith("/checkpoint"):
        return EstadoSessao.VERIFICACAO
    if caminho.startswith("/feed"):
        return EstadoSessao.ATIVA
    return EstadoSessao.SEM_LOGIN


def limpar_valor_cookie(texto: str) -> str:
    """Aceita o valor do li_at colado de vários jeitos e devolve só o valor.

    Funciona com o valor puro, com `li_at=...`, com aspas ou com `;` no fim.
    Levanta ValueError se o texto não tiver cara de cookie de sessão.
    """
    valor = texto.strip().rstrip(";").strip()
    if valor.lower().startswith(f"{COOKIE_SESSAO}="):
        valor = valor[len(COOKIE_SESSAO) + 1 :]
    valor = valor.strip().strip("\"'").strip()
    if len(valor) < 20 or any(caractere.isspace() for caractere in valor):
        raise ValueError(
            "isso não parece o valor do cookie li_at, que é um texto longo e sem espaços"
        )
    return valor


def _pagina(contexto: BrowserContext) -> Page:
    return contexto.pages[0] if contexto.pages else contexto.new_page()


def _valor_cookie_sessao(contexto: BrowserContext, url_feed: str) -> str | None:
    for cookie in contexto.cookies(url_feed):
        if cookie.get("name") == COOKIE_SESSAO and cookie.get("value"):
            return cookie["value"]
    return None


def tem_cookie_de_sessao(contexto: BrowserContext, *, url_feed: str = URL_FEED) -> bool:
    return _valor_cookie_sessao(contexto, url_feed) is not None


def _em_verificacao(contexto: BrowserContext) -> bool:
    return any(classificar_url(pagina.url) is EstadoSessao.VERIFICACAO for pagina in contexto.pages)


def verificar_sessao(contexto: BrowserContext, *, url_feed: str = URL_FEED) -> EstadoSessao:
    """Abre o feed e diz se a sessão está ativa, se falta login ou se há verificação pendente."""
    pagina = _pagina(contexto)
    pagina.goto(url_feed, wait_until="domcontentloaded")
    return classificar_url(pagina.url)


def fazer_login(
    contexto: BrowserContext,
    *,
    timeout_ms: int,
    url_feed: str = URL_FEED,
    url_login: str = URL_LOGIN,
    intervalo_ms: int = 1000,
) -> EstadoSessao:
    """Leva o navegador até a tela de login e espera você entrar.

    O login conta como feito quando aparece um cookie de sessão novo e nenhuma aba está numa
    verificação de segurança. Não precisa chegar ao feed: telas intermediárias depois do login
    ("adicione seu telefone", "lembrar este navegador?") não atrapalham.

    Levanta LoginTempoEsgotado se o tempo acabar e LoginCancelado se a janela for fechada.
    """
    pagina = _pagina(contexto)
    pagina.goto(url_feed, wait_until="domcontentloaded")
    if classificar_url(pagina.url) is EstadoSessao.ATIVA:
        return EstadoSessao.ATIVA

    # Um cookie que já existia (de uma sessão vencida, por exemplo) não conta como login novo.
    cookie_antes = _valor_cookie_sessao(contexto, url_feed)
    if urlparse(pagina.url).path != urlparse(url_login).path:
        pagina.goto(url_login, wait_until="domcontentloaded")

    limite = time.monotonic() + timeout_ms / 1000
    erros_seguidos = 0
    while time.monotonic() < limite:
        if not contexto.pages:
            raise LoginCancelado
        try:
            contexto.pages[0].wait_for_timeout(intervalo_ms)
            cookie_agora = _valor_cookie_sessao(contexto, url_feed)
            erros_seguidos = 0
        except ErroPlaywright as erro:
            # Uma aba fechada no meio da espera é normal; o navegador inteiro fechado, não.
            erros_seguidos += 1
            if erros_seguidos >= _ERROS_SEGUIDOS_TOLERADOS:
                raise LoginCancelado from erro
            continue
        if cookie_agora and cookie_agora != cookie_antes and not _em_verificacao(contexto):
            return EstadoSessao.ATIVA
    raise LoginTempoEsgotado


def importar_cookie_de_sessao(
    contexto: BrowserContext, valor: str, *, url_feed: str = URL_FEED
) -> None:
    """Grava o cookie li_at no perfil do Radar, como se o login tivesse sido feito ali."""
    partes = urlparse(url_feed)
    host = partes.hostname or ""
    seguro = partes.scheme == "https"
    eh_local = host == "localhost" or host.replace(".", "").isdigit()
    contexto.add_cookies(
        [
            {
                "name": COOKIE_SESSAO,
                "value": valor,
                # O LinkedIn usa o domínio ".www.linkedin.com"; em testes locais, o próprio host.
                "domain": host if eh_local else f".{host}",
                "path": "/",
                "httpOnly": True,
                "secure": seguro,
                "sameSite": "None" if seguro else "Lax",
                "expires": time.time() + _UM_ANO_EM_SEGUNDOS,
            }
        ]
    )
