"""Linha de comando do Radar: `uv run radar --help`."""

from typing import Annotated, NoReturn

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from radar import __version__
from radar.config import Settings, carregar

app = typer.Typer(
    help="Radar LinkedIn: encontra, qualifica e aborda possíveis clientes no LinkedIn.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()

OpcaoConta = Annotated[
    str | None,
    typer.Option("--conta", "-c", help="Conta do LinkedIn (padrão: RADAR_CONTA ou 'pessoal')."),
]
OpcaoNavegador = Annotated[
    str | None,
    typer.Option(
        "--navegador",
        "-n",
        help="chrome, msedge ou chromium (padrão: RADAR_NAVEGADOR_CANAL ou 'chrome').",
    ),
]


def _dica_diagnostico(settings: Settings) -> str:
    outro = "chrome" if settings.navegador_canal == "msedge" else "msedge"
    return (
        "Rode [bold]uv run radar diagnostico[/bold] para ver qual navegador funciona nesta "
        f"máquina, ou tente [bold]uv run radar login --navegador {outro}[/bold]."
    )


def _carregar(conta: str | None, navegador: str | None = None) -> Settings:
    try:
        return carregar(conta=conta, navegador_canal=navegador)
    except ValueError as erro:
        console.print(f"[red]Configuração inválida:[/red] {escape(str(erro))}")
        raise typer.Exit(2) from erro


def _sair_com_erro(mensagem: str, codigo: int, *, dica: str | None = None) -> NoReturn:
    console.print(f"[red]{escape(mensagem)}[/red]")
    if dica:
        console.print(dica)
    raise typer.Exit(codigo)


@app.command()
def config(conta: OpcaoConta = None, navegador: OpcaoNavegador = None) -> None:
    """Mostra a configuração em uso."""
    settings = _carregar(conta, navegador)
    tabela = Table(title=f"Radar {__version__}", show_header=False)
    tabela.add_row("Conta", escape(settings.conta))
    tabela.add_row("Pasta de dados", escape(str(settings.dados_dir)))
    tabela.add_row("Perfil do navegador", escape(str(settings.perfil_navegador_dir)))
    tabela.add_row("Navegador", settings.navegador_canal)
    if settings.navegador_executavel:
        tabela.add_row("Executável", escape(str(settings.navegador_executavel)))
    tabela.add_row("Navegador visível", "sim" if settings.navegador_visivel else "não")
    tabela.add_row("Tempo para login", f"{settings.login_timeout_min} min")
    console.print(tabela)


def _mostrar_resultado_do_login(estado: str, settings: Settings, *, por_cookie: bool) -> None:
    from radar.linkedin.sessao import EstadoSessao

    if estado == EstadoSessao.ATIVA:
        console.print(
            f"[green]Sessão salva.[/green] Perfil em {escape(str(settings.perfil_navegador_dir))}"
        )
        return
    if estado == EstadoSessao.VERIFICACAO:
        _sair_com_erro(
            "O LinkedIn pediu uma verificação de segurança.",
            2,
            dica="Rode [bold]uv run radar login[/bold] e resolva a verificação na janela. "
            "Depois disso, não rode mais nada no LinkedIn hoje.",
        )
    if por_cookie:
        _sair_com_erro(
            "O LinkedIn não aceitou esse cookie.",
            1,
            dica="Ele pode ter sido copiado pela metade ou já ter expirado. Copie de novo o valor "
            "do li_at (com o LinkedIn aberto e logado) e repita.",
        )
    _sair_com_erro(
        "O login parece ter terminado, mas o feed não abriu.", 1, dica=_dica_diagnostico(settings)
    )


def _login_manual(settings: Settings) -> None:
    from playwright.sync_api import Error as ErroPlaywright

    from radar.linkedin.sessao import (
        LoginCancelado,
        LoginTempoEsgotado,
        fazer_login,
        verificar_sessao,
    )
    from radar.navegador import NavegadorIndisponivel, abrir_navegador, resumir_erro

    console.print(
        f"Abrindo o navegador ({settings.navegador_canal}) da conta "
        f"[bold]{escape(settings.conta)}[/bold]...\n"
        "Entre no LinkedIn normalmente, inclusive na verificação em duas etapas.\n"
        "Quando o login terminar, o Radar salva a sessão e fecha a janela sozinho.\n"
        f"[dim]Você tem {settings.login_timeout_min} min. "
        "O Radar não vê nem guarda a sua senha.[/dim]"
    )
    try:
        with abrir_navegador(settings, visivel=True) as contexto:
            fazer_login(contexto, timeout_ms=settings.login_timeout_min * 60_000)
            estado = verificar_sessao(contexto)
    except NavegadorIndisponivel as erro:
        _sair_com_erro(str(erro), 3, dica=_dica_diagnostico(settings))
    except LoginTempoEsgotado:
        _sair_com_erro(
            "O tempo acabou antes de o login terminar.",
            1,
            dica="Rode de novo, ou entre pelo cookie: [bold]uv run radar login --cookie[/bold]",
        )
    except LoginCancelado:
        _sair_com_erro("A janela foi fechada antes de o login terminar.", 1)
    except ErroPlaywright as erro:
        _sair_com_erro(
            f"Erro no navegador: {resumir_erro(erro)}", 3, dica=_dica_diagnostico(settings)
        )
    _mostrar_resultado_do_login(estado, settings, por_cookie=False)


def _login_por_cookie(settings: Settings) -> None:
    from playwright.sync_api import Error as ErroPlaywright

    from radar.linkedin.sessao import (
        importar_cookie_de_sessao,
        limpar_valor_cookie,
        verificar_sessao,
    )
    from radar.navegador import NavegadorIndisponivel, abrir_navegador, resumir_erro

    console.print(
        "Login pelo cookie: o Radar usa a sessão do navegador em que você [bold]já está "
        "logado[/bold].\n"
        "  1. Abra o LinkedIn nesse navegador e aperte [bold]F12[/bold].\n"
        "  2. Vá em [bold]Application[/bold] (ou Aplicativo) → [bold]Cookies[/bold] → "
        "https://www.linkedin.com\n"
        "  3. Clique na linha [bold]li_at[/bold] e copie o valor inteiro (coluna Value).\n"
        "[dim]Esse valor é como uma senha: não mande para ninguém. Ele não aparece na tela "
        "enquanto você cola.\n"
        "O LinkedIn pode encerrar uma das duas sessões; se acontecer, é só repetir.[/dim]"
    )
    texto = typer.prompt("Cole o valor do li_at e aperte Enter", hide_input=True)
    try:
        valor = limpar_valor_cookie(texto)
    except ValueError as erro:
        _sair_com_erro(f"Não deu: {erro}.", 2)

    try:
        with abrir_navegador(settings) as contexto:
            importar_cookie_de_sessao(contexto, valor)
            estado = verificar_sessao(contexto)
    except NavegadorIndisponivel as erro:
        _sair_com_erro(str(erro), 3, dica=_dica_diagnostico(settings))
    except ErroPlaywright as erro:
        _sair_com_erro(
            f"Erro no navegador: {resumir_erro(erro)}", 3, dica=_dica_diagnostico(settings)
        )
    _mostrar_resultado_do_login(estado, settings, por_cookie=True)


@app.command()
def login(
    conta: OpcaoConta = None,
    navegador: OpcaoNavegador = None,
    cookie: Annotated[
        bool,
        typer.Option(
            "--cookie",
            help="Em vez de entrar pela tela de login, usa o cookie li_at do navegador em que "
            "você já está logado.",
        ),
    ] = False,
) -> None:
    """Entra no LinkedIn e salva a sessão no perfil do Radar (feito uma vez só)."""
    settings = _carregar(conta, navegador)
    if cookie:
        _login_por_cookie(settings)
    else:
        _login_manual(settings)


@app.command()
def sessao(conta: OpcaoConta = None, navegador: OpcaoNavegador = None) -> None:
    """Confere se a sessão do LinkedIn continua ativa.

    Código de saída: 0 ativa, 1 sem login, 2 verificação pendente, 3 erro ao abrir.
    """
    from playwright.sync_api import Error as ErroPlaywright

    from radar.linkedin.sessao import EstadoSessao, verificar_sessao
    from radar.navegador import NavegadorIndisponivel, abrir_navegador, resumir_erro

    settings = _carregar(conta, navegador)
    try:
        with abrir_navegador(settings) as contexto:
            estado = verificar_sessao(contexto)
    except NavegadorIndisponivel as erro:
        _sair_com_erro(str(erro), 3, dica=_dica_diagnostico(settings))
    except ErroPlaywright as erro:
        _sair_com_erro(f"Não consegui abrir o LinkedIn: {resumir_erro(erro)}", 3)

    if estado is EstadoSessao.ATIVA:
        console.print(
            f"[green]Sessão ativa[/green] na conta [bold]{escape(settings.conta)}[/bold] "
            f"({settings.navegador_canal})."
        )
        return
    if estado is EstadoSessao.VERIFICACAO:
        _sair_com_erro(
            "O LinkedIn está pedindo uma verificação de segurança.",
            2,
            dica="Rode [bold]uv run radar login[/bold], resolva a verificação e não rode mais "
            "nada no LinkedIn hoje.",
        )
    _sair_com_erro(
        "Sem sessão.",
        1,
        dica="Rode [bold]uv run radar login[/bold] (ou [bold]uv run radar login --cookie[/bold]).",
    )


@app.command()
def diagnostico(conta: OpcaoConta = None, navegador: OpcaoNavegador = None) -> None:
    """Testa pasta, rede e navegadores (Chrome, Edge, Chromium) e diz o que usar."""
    from radar.diagnostico import recomendacao, rodar

    settings = _carregar(conta, navegador)
    console.print("Testando o ambiente. Cada navegador abre escondido; leva até 1 minuto...")
    resultados = rodar(settings)

    cores = {"ok": "green", "aviso": "yellow", "falha": "red"}
    tabela = Table(title=f"Diagnóstico do Radar {__version__}")
    tabela.add_column("", no_wrap=True)
    tabela.add_column("Verificação", no_wrap=True)
    tabela.add_column("Detalhe")
    for item in resultados:
        cor = cores[item.situacao]
        tabela.add_row(
            f"[{cor}]{item.situacao.upper()}[/{cor}]", escape(item.nome), escape(item.detalhe)
        )
    console.print(tabela)

    deu_certo, proximo_passo = recomendacao(resultados, settings)
    console.print(f"[{'green' if deu_certo else 'red'}]{escape(proximo_passo)}[/]")
    if not deu_certo:
        raise typer.Exit(1)
