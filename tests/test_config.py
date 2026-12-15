import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from radar.config import Settings, carregar


@pytest.fixture(autouse=True)
def _sem_env(monkeypatch, tmp_path):
    """Isola os testes do .env e das variáveis RADAR_ da máquina."""
    monkeypatch.chdir(tmp_path)
    for chave in list(os.environ):
        if chave.startswith("RADAR_"):
            monkeypatch.delenv(chave)


def test_padroes_ficam_fora_do_repositorio():
    settings = Settings()
    assert settings.dados_dir == Path.home() / ".radar"
    assert settings.conta == "pessoal"
    assert settings.navegador_canal == "chrome"
    assert settings.navegador_visivel is True


def test_perfil_do_navegador_e_separado_por_conta_e_navegador(tmp_path):
    pessoal = Settings(dados_dir=tmp_path)
    empresa = Settings(dados_dir=tmp_path, conta="empresa")
    edge = Settings(dados_dir=tmp_path, navegador_canal="msedge")
    proprio = Settings(dados_dir=tmp_path, navegador_executavel=tmp_path / "chrome.exe")
    assert pessoal.perfil_navegador_dir == tmp_path / "navegador" / "pessoal" / "chrome"
    assert empresa.perfil_navegador_dir == tmp_path / "navegador" / "empresa" / "chrome"
    assert edge.perfil_navegador_dir == tmp_path / "navegador" / "pessoal" / "msedge"
    assert proprio.perfil_navegador_dir == tmp_path / "navegador" / "pessoal" / "executavel"


def test_navegador_invalido():
    with pytest.raises(ValidationError):
        Settings(navegador_canal="firefox")


def test_variaveis_de_ambiente(monkeypatch, tmp_path):
    monkeypatch.setenv("RADAR_DADOS_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("RADAR_NAVEGADOR_VISIVEL", "false")
    monkeypatch.setenv("RADAR_NAVEGADOR_CANAL", "chromium")
    settings = Settings()
    assert settings.dados_dir == tmp_path / "dados"
    assert settings.navegador_visivel is False
    assert settings.navegador_canal == "chromium"


def test_arquivo_env(tmp_path):
    (tmp_path / ".env").write_text("RADAR_CONTA=empresa\n", encoding="utf-8")
    assert Settings().conta == "empresa"


def test_til_e_expandido(monkeypatch):
    monkeypatch.setenv("RADAR_DADOS_DIR", "~/outra-pasta")
    assert Settings().dados_dir == Path.home() / "outra-pasta"


def test_cli_tem_prioridade_e_none_e_ignorado(monkeypatch):
    monkeypatch.setenv("RADAR_CONTA", "empresa")
    assert carregar(conta=None).conta == "empresa"
    assert carregar(conta="teste").conta == "teste"


@pytest.mark.parametrize("conta", ["Com Espaço", "../fora", "a/b", ""])
def test_conta_invalida_nao_vira_caminho(conta):
    with pytest.raises(ValidationError):
        Settings(conta=conta)
