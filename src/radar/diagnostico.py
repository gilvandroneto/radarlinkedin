"""Diagnóstico do ambiente: descobre por que o navegador ou o login não funcionam.

Cada navegador é testado escondido e com um perfil temporário, sem tocar na sessão do Radar.
"""

import platform
import re
import tempfile
import urllib.error
import urllib.request
from contextlib import suppress
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from playwright.sync_api import Error as ErroPlaywright
from playwright.sync_api import Playwright, sync_playwright

from radar import __version__
from radar.config import CANAIS, Settings
from radar.linkedin.sessao import URL_LOGIN
from radar.navegador import resumir_erro

Situacao = Literal["ok", "aviso", "falha"]

_PREFIXO_NAVEGADOR = "Navegador "
_ARQUIVOS_DE_TRAVA = ("lockfile", "SingletonLock")


@dataclass(frozen=True)
class Verificacao:
    nome: str
    situacao: Situacao
    detalhe: str


def _versao(pacote: str) -> str:
    try:
        return version(pacote)
    except PackageNotFoundError:
        return "?"


def ambiente() -> Verificacao:
    return Verificacao(
        "Ambiente",
        "ok",
        f"Radar {__version__} · Python {platform.python_version()} · "
        f"Playwright {_versao('playwright')} · {platform.system()} {platform.release()}",
    )


def pasta_de_dados(settings: Settings) -> Verificacao:
    try:
        settings.dados_dir.mkdir(parents=True, exist_ok=True)
        teste = settings.dados_dir / ".teste-escrita"
        teste.write_text("ok", encoding="utf-8")
        teste.unlink()
    except OSError as erro:
        return Verificacao("Pasta de dados", "falha", f"{settings.dados_dir}: {erro}")
    return Verificacao("Pasta de dados", "ok", str(settings.dados_dir))


def perfil(settings: Settings) -> Verificacao:
    pasta = settings.perfil_navegador_dir
    if not pasta.exists():
        return Verificacao(
            "Perfil do Radar", "aviso", f"ainda não existe; é criado no 1º login ({pasta})"
        )
    if any((pasta / nome).exists() for nome in _ARQUIVOS_DE_TRAVA):
        return Verificacao(
            "Perfil do Radar",
            "aviso",
            f"parece haver uma janela do Radar aberta com este perfil; feche-a ({pasta})",
        )
    return Verificacao("Perfil do Radar", "ok", str(pasta))


def rede(url: str = URL_LOGIN, *, timeout: float = 10.0) -> Verificacao:
    """Confere se esta rede chega ao LinkedIn (qualquer resposta HTTP serve)."""
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resposta:
            codigo = resposta.status
    except urllib.error.HTTPError as erro:
        codigo = erro.code  # o servidor respondeu, só não gostou do pedido: a rede está ok
    except (urllib.error.URLError, OSError) as erro:
        motivo = getattr(erro, "reason", erro)
        return Verificacao("Rede até o LinkedIn", "falha", f"sem acesso por esta rede: {motivo}")
    return Verificacao("Rede até o LinkedIn", "ok", f"o LinkedIn respondeu (HTTP {codigo})")


def _versao_pelo_user_agent(user_agent: str) -> str:
    achado = re.search(r"(Edg|HeadlessChrome|Chrome)/([\d.]+)", user_agent)
    if not achado:
        return "?"
    nome = "Edge" if achado.group(1) == "Edg" else "Chrome"
    return f"{nome} {achado.group(2)}"


def testar_navegador(
    playwright: Playwright,
    canal: str,
    *,
    executavel: Path | None = None,
    url: str = URL_LOGIN,
) -> Verificacao:
    """Abre o navegador escondido, com perfil temporário, e tenta carregar o LinkedIn."""
    nome = f"{_PREFIXO_NAVEGADOR}{canal}"
    with tempfile.TemporaryDirectory(prefix="radar-diag-", ignore_cleanup_errors=True) as pasta:
        opcoes: dict[str, Any] = {"user_data_dir": pasta, "headless": True, "timeout": 45_000}
        if executavel is not None:
            opcoes["executable_path"] = str(executavel)
        elif canal != "chromium":
            opcoes["channel"] = canal
        try:
            contexto = playwright.chromium.launch_persistent_context(**opcoes)
        except ErroPlaywright as erro:
            causa = resumir_erro(erro)
            if canal == "chromium" and "não está instalado" in causa:
                return Verificacao(
                    nome, "aviso", "não instalado (opcional: uv run playwright install chromium)"
                )
            return Verificacao(nome, "falha", causa)

        try:
            pagina = contexto.pages[0] if contexto.pages else contexto.new_page()
            versao = _versao_pelo_user_agent(pagina.evaluate("navigator.userAgent"))
            try:
                resposta = pagina.goto(url, wait_until="domcontentloaded", timeout=30_000)
            except ErroPlaywright as erro:
                return Verificacao(
                    nome,
                    "aviso",
                    f"abre ({versao}), mas não carregou o LinkedIn: {resumir_erro(erro)}",
                )
            codigo = resposta.status if resposta else "?"
            destino = urlparse(pagina.url).path or "/"
            return Verificacao(
                nome, "ok", f"abre ({versao}); o LinkedIn respondeu HTTP {codigo} em {destino}"
            )
        finally:
            with suppress(ErroPlaywright):
                contexto.close()


def navegadores(settings: Settings, *, url: str = URL_LOGIN) -> list[Verificacao]:
    try:
        playwright = sync_playwright().start()
    except (ErroPlaywright, OSError) as erro:
        return [Verificacao("Playwright", "falha", resumir_erro(erro))]

    resultados = [Verificacao("Playwright", "ok", "o componente que controla o navegador iniciou")]
    try:
        for canal in CANAIS:
            resultados.append(testar_navegador(playwright, canal, url=url))
        if settings.navegador_executavel is not None:
            resultados.append(
                testar_navegador(
                    playwright, "executavel", executavel=settings.navegador_executavel, url=url
                )
            )
    finally:
        with suppress(ErroPlaywright):
            playwright.stop()
    return resultados


def rodar(settings: Settings, *, url: str = URL_LOGIN) -> list[Verificacao]:
    return [
        ambiente(),
        pasta_de_dados(settings),
        perfil(settings),
        rede(url),
        *navegadores(settings, url=url),
    ]


def navegadores_que_abrem(resultados: list[Verificacao]) -> list[str]:
    return [
        r.nome.removeprefix(_PREFIXO_NAVEGADOR)
        for r in resultados
        if r.nome.startswith(_PREFIXO_NAVEGADOR) and r.situacao == "ok"
    ]


def recomendacao(resultados: list[Verificacao], settings: Settings) -> tuple[bool, str]:
    """Devolve (deu certo?, o que fazer agora)."""
    configurado = "executavel" if settings.navegador_executavel else settings.navegador_canal
    funcionam = navegadores_que_abrem(resultados)
    rede_ok = all(r.situacao != "falha" for r in resultados if r.nome == "Rede até o LinkedIn")

    if configurado in funcionam:
        return True, (
            f"O navegador configurado ({configurado}) funciona. Rode: uv run radar login\n"
            "Se o login mesmo assim não terminar, tente: uv run radar login --cookie"
        )
    if funcionam:
        outro = funcionam[0]
        return True, (
            f"O navegador configurado ({configurado}) não funcionou, mas o {outro} sim. Rode:\n"
            f"  uv run radar login --navegador {outro}\n"
            f"Para usar sempre esse, coloque RADAR_NAVEGADOR_CANAL={outro} no arquivo .env"
        )
    if not rede_ok:
        return False, (
            "Esta rede não chega ao LinkedIn. Teste em outra rede (fora da VPN da empresa, "
            "por exemplo) e rode o diagnóstico de novo."
        )
    abrem_sem_carregar = [
        r.nome.removeprefix(_PREFIXO_NAVEGADOR)
        for r in resultados
        if r.nome.startswith(_PREFIXO_NAVEGADOR) and r.detalhe.startswith("abre (")
    ]
    if abrem_sem_carregar:
        return False, (
            f"O navegador abre ({', '.join(abrem_sem_carregar)}), mas não carrega o LinkedIn "
            "quando controlado pelo Radar. Pode ser proxy ou firewall da empresa. Copie esta "
            "saída inteira e mande na conversa."
        )
    return False, (
        "Nenhum navegador abriu pelo Playwright nesta máquina. Copie esta saída inteira e "
        "mande na conversa para escolhermos o próximo caminho."
    )
