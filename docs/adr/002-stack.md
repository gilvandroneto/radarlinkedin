# ADR-002 — Stack: Python

- **Status:** aceita em 21/10/2026
- **Decisores:** Gilvandro

## Contexto

O projeto mistura três coisas: automação de navegador, IA/agentes e dados. O desenvolvimento acontece hoje num notebook Windows, com plano de migrar para Mac.

## Decisão

| Camada | Escolha | Quando entra |
|---|---|---|
| Linguagem | Python 3.12+ | já |
| Pacotes e ambiente | `uv` (com `uv.lock` versionado) | já |
| CLI | Typer | já |
| Configuração | pydantic-settings lendo `.env` | já |
| Navegador | Playwright, API síncrona, no Chrome instalado | já |
| Testes e qualidade | pytest + ruff | já |
| Banco | SQLite em `~/.radar/radar.db` + SQLAlchemy + Alembic | RL-005 |
| IA | SDK da Anthropic (Claude), e depois o Agent SDK | RL-014 / Fase 4 |
| Painel web | FastAPI + front simples | Fase 5 |

## Por quê

- Python é a linguagem com o ecossistema mais maduro em IA, agentes e automação.
- `uv` resolve o ambiente igual no Windows e no Mac, com um único comando (`uv sync`).
- A API síncrona do Playwright é mais simples para uma CLI que faz uma ação de cada vez. Se a Fase 4 pedir concorrência, revisitamos essa escolha.

## Convenções

- Nomes do **domínio em português** (`pessoa`, `empresa`, `buscar_pessoas`). Termos técnicos consagrados podem ficar em inglês (`client`, `settings`).
- Dados e sessão ficam **fora do repositório**, em `~/.radar/` (veja a ADR-001).
