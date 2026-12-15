"""Configuração do Radar, lida de variáveis de ambiente com prefixo RADAR_ e do arquivo .env."""

from pathlib import Path
from typing import Literal, get_args

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Canal = Literal["chrome", "msedge", "chromium"]
CANAIS: tuple[str, ...] = get_args(Canal)


def _dados_dir_padrao() -> Path:
    return Path.home() / ".radar"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RADAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    dados_dir: Path = Field(
        default_factory=_dados_dir_padrao,
        description="Pasta da sessão do navegador e do banco. Fica fora do repositório.",
    )
    conta: str = Field(
        default="pessoal",
        pattern=r"^[a-z0-9_-]+$",
        description="Conta do LinkedIn em uso. Cada conta tem o seu próprio perfil de navegador.",
    )
    navegador_canal: Canal = Field(
        default="chrome",
        description="chrome ou msedge (instalados) ou chromium (baixado pelo Playwright).",
    )
    navegador_executavel: Path | None = None
    navegador_visivel: bool = True
    login_timeout_min: int = Field(default=10, ge=1, le=60)

    @field_validator("dados_dir", "navegador_executavel", mode="after")
    @classmethod
    def _expandir_usuario(cls, valor: Path | None) -> Path | None:
        return valor.expanduser() if valor is not None else None

    @property
    def perfil_navegador_dir(self) -> Path:
        """Perfil de navegador dedicado da conta e do navegador atuais (guarda a sessão)."""
        navegador = "executavel" if self.navegador_executavel else self.navegador_canal
        return self.dados_dir / "navegador" / self.conta / navegador


def carregar(**sobrescritas: object) -> Settings:
    """Carrega a configuração; valores passados aqui (ex.: vindos da CLI) têm prioridade."""
    valores = {chave: valor for chave, valor in sobrescritas.items() if valor is not None}
    return Settings(**valores)
