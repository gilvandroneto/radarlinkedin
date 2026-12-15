import pytest

from radar.linkedin.sessao import EstadoSessao, classificar_url, limpar_valor_cookie


@pytest.mark.parametrize(
    ("url", "esperado"),
    [
        ("https://www.linkedin.com/feed/", EstadoSessao.ATIVA),
        ("https://www.linkedin.com/feed/?trk=guest_homepage", EstadoSessao.ATIVA),
        ("https://www.linkedin.com/login", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/login?session_redirect=%2Ffeed%2F", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/uas/login?trk=x", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/authwall?trk=bf", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/signup", EstadoSessao.SEM_LOGIN),
        ("https://www.linkedin.com/checkpoint/challenge/AgF...", EstadoSessao.VERIFICACAO),
        ("https://www.linkedin.com/checkpoint/lg/login-submit", EstadoSessao.VERIFICACAO),
        ("about:blank", EstadoSessao.SEM_LOGIN),
    ],
)
def test_classificar_url(url, esperado):
    assert classificar_url(url) is esperado


VALOR = "AQEDAR" + "x" * 40


@pytest.mark.parametrize(
    "colado",
    [
        VALOR,
        f"  {VALOR}  \n",
        f"li_at={VALOR}",
        f"li_at={VALOR};",
        f'"{VALOR}"',
        f"LI_AT={VALOR}",
    ],
)
def test_limpar_valor_cookie_aceita_formatos_comuns(colado):
    assert limpar_valor_cookie(colado) == VALOR


@pytest.mark.parametrize(
    "colado", ["", "   ", "li_at=", "curto", "tem espaco no meio de um valor longo"]
)
def test_limpar_valor_cookie_recusa_o_que_nao_e_cookie(colado):
    with pytest.raises(ValueError):
        limpar_valor_cookie(colado)
