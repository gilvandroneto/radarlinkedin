from typer.testing import CliRunner

from radar.cli import app

runner = CliRunner()


def test_help_lista_os_comandos():
    resultado = runner.invoke(app, ["--help"])
    assert resultado.exit_code == 0
    for comando in ("config", "login", "sessao", "diagnostico"):
        assert comando in resultado.output


def test_login_cookie_recusa_valor_invalido_sem_abrir_navegador(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RADAR_DADOS_DIR", str(tmp_path))
    resultado = runner.invoke(app, ["login", "--cookie"], input="curto\n")
    assert resultado.exit_code == 2, resultado.output
    assert "li_at" in resultado.output
    assert not (tmp_path / "navegador").exists()


def test_navegador_invalido_na_cli(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    resultado = runner.invoke(app, ["config", "--navegador", "firefox"])
    assert resultado.exit_code == 2


def test_config_mostra_pasta_e_conta(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RADAR_DADOS_DIR", str(tmp_path))
    resultado = runner.invoke(app, ["config", "--conta", "empresa"])
    assert resultado.exit_code == 0, resultado.output
    assert "empresa" in resultado.output


def test_config_rejeita_conta_invalida(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    resultado = runner.invoke(app, ["config", "--conta", "../fora"])
    assert resultado.exit_code == 2
