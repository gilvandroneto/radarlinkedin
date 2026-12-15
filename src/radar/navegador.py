"""Abre o navegador do Radar: o Chrome (ou Edge) instalado, com um perfil dedicado.

Cada conta e cada navegador têm o seu próprio perfil, que guarda a sessão (cookies) entre
execuções. Assim o login é feito uma vez só.
Não há nenhuma técnica de disfarce aqui, de propósito (veja docs/adr/001-acesso-linkedin.md).
"""

from collections.abc import Iterator
from contextlib import contextmanager, suppress
from typing import Any

from playwright.sync_api import BrowserContext, sync_playwright
from playwright.sync_api import Error as ErroPlaywright

from radar.config import CANAIS, Settings

_VIEWPORT_INVISIVEL = {"width": 1366, "height": 900}
_TIMEOUT_ABERTURA_MS = 60_000

__all__ = ["CANAIS", "NavegadorIndisponivel", "abrir_navegador", "resumir_erro"]

# Trechos de mensagens de erro do Playwright/Chrome e o que eles querem dizer, em ordem.
_CAUSAS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("is not found at", "executable doesn't exist", "executable does not exist"),
        "o navegador não está instalado nesta máquina",
    ),
    (
        ("existing browser session", "processsingleton", "already in use", "profile in use"),
        "o perfil do Radar já está aberto em outra janela; feche essa janela e tente de novo",
    ),
    (
        ("eacces", "eperm", "spawn", "access is denied", "acesso negado"),
        "o Windows ou o antivírus impediu o Playwright de abrir o navegador",
    ),
    (
        ("has been closed", "browser closed", "has disconnected", "exited", "crashed"),
        "o navegador fechou logo depois de abrir (pode ser uma política da empresa "
        "bloqueando automação nesse navegador)",
    ),
    (
        ("timeout",),
        "o navegador demorou demais para responder",
    ),
)


class NavegadorIndisponivel(RuntimeError):
    """Não foi possível abrir o navegador escolhido."""

    def __init__(self, navegador: str, motivo: str) -> None:
        super().__init__(f"Não consegui abrir o navegador '{navegador}': {motivo}")
        self.navegador = navegador
        self.motivo = motivo


def resumir_erro(erro: BaseException) -> str:
    """Traduz um erro do Playwright para uma causa provável, mantendo a 1ª linha original."""
    texto = str(erro).strip()
    primeira_linha = texto.splitlines()[0][:200] if texto else type(erro).__name__
    minusculo = texto.lower()
    for trechos, causa in _CAUSAS:
        if any(trecho in minusculo for trecho in trechos):
            return f"{causa} [{primeira_linha}]"
    return primeira_linha


def nome_do_navegador(settings: Settings) -> str:
    if settings.navegador_executavel is not None:
        return str(settings.navegador_executavel)
    return settings.navegador_canal


def opcoes_do_contexto(settings: Settings, *, visivel: bool | None = None) -> dict[str, Any]:
    """Monta os argumentos de launch_persistent_context a partir da configuração."""
    mostrar = settings.navegador_visivel if visivel is None else visivel
    opcoes: dict[str, Any] = {
        "user_data_dir": str(settings.perfil_navegador_dir),
        "headless": not mostrar,
        "timeout": _TIMEOUT_ABERTURA_MS,
    }
    if mostrar:
        opcoes["no_viewport"] = True  # usa o tamanho da janela, como um navegador normal
    else:
        opcoes["viewport"] = _VIEWPORT_INVISIVEL
    if settings.navegador_executavel is not None:
        opcoes["executable_path"] = str(settings.navegador_executavel)
    elif settings.navegador_canal != "chromium":
        opcoes["channel"] = settings.navegador_canal
    return opcoes


@contextmanager
def abrir_navegador(settings: Settings, *, visivel: bool | None = None) -> Iterator[BrowserContext]:
    """Abre o navegador com o perfil da conta e fecha ao sair do bloco `with`.

    Levanta NavegadorIndisponivel, com a causa provável, se o navegador não abrir.
    """
    settings.perfil_navegador_dir.mkdir(parents=True, exist_ok=True)
    opcoes = opcoes_do_contexto(settings, visivel=visivel)

    try:
        playwright = sync_playwright().start()
    except (ErroPlaywright, OSError) as erro:
        raise NavegadorIndisponivel("playwright", resumir_erro(erro)) from erro

    try:
        try:
            contexto = playwright.chromium.launch_persistent_context(**opcoes)
        except ErroPlaywright as erro:
            raise NavegadorIndisponivel(nome_do_navegador(settings), resumir_erro(erro)) from erro
        try:
            yield contexto
        finally:
            with suppress(ErroPlaywright):  # a janela pode já ter sido fechada por você
                contexto.close()
    finally:
        with suppress(ErroPlaywright):
            playwright.stop()
