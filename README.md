# Radar LinkedIn

Ferramenta interna para encontrar, qualificar e abordar possíveis clientes no LinkedIn, com IA e agentes.

**Estado:** Fase 0 concluída. O próximo passo é o spike das fontes de dados (RL-001). Veja o [backlog](docs/BACKLOG.md).

**Direção ([ADR-003](docs/adr/003-modo-copiloto.md)):** modo copiloto. O Radar não automatiza nada dentro da conta do LinkedIn: ele encontra e qualifica as pessoas por outras fontes, escreve as mensagens e monta a fila do dia; quem envia no LinkedIn é uma pessoa. Os comandos `login`, `sessao` e `diagnostico` abaixo são da abordagem anterior e estão congelados.

## Como rodar (Windows)

1. Instale o [uv](https://docs.astral.sh/uv/) (uma vez só), no PowerShell:
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
2. Na pasta do projeto, instale tudo. O uv baixa o Python 3.12 se faltar:
   ```powershell
   uv sync
   ```
3. Se quiser mudar algum padrão, crie o `.env` a partir do exemplo (é opcional):
   ```powershell
   copy .env.example .env
   ```
4. Entre no LinkedIn. O Chrome abre com um perfil só do Radar: faça o login normalmente e, quando o feed aparecer, a janela fecha sozinha.
   ```powershell
   uv run radar login
   ```
5. Confirme que a sessão ficou salva:
   ```powershell
   uv run radar sessao
   ```

> O Radar usa o **Chrome instalado**. Sem Chrome, rode `uv run playwright install chromium` e defina `RADAR_NAVEGADOR_CANAL=chromium` no `.env`.

## Comandos

| Comando | O que faz |
|---|---|
| `uv run radar config` | Mostra a configuração em uso |
| `uv run radar login` | Abre o navegador para você entrar no LinkedIn (é feito uma vez só) |
| `uv run radar login --cookie` | Entra usando o cookie `li_at` do navegador em que você já está logado |
| `uv run radar sessao` | Confere se a sessão continua ativa |
| `uv run radar diagnostico` | Testa pasta, rede e navegadores, e diz qual usar |

Todos aceitam `--conta X` e `--navegador chrome|msedge|chromium`.

## Se o login não funcionar

1. Rode `uv run radar diagnostico`. Ele testa o Chrome, o Edge e o Chromium, diz qual abre nesta máquina e o que fazer em seguida.
2. Tente outro navegador. O Edge já vem no Windows: `uv run radar login --navegador msedge`.
3. Entre pelo cookie: `uv run radar login --cookie`. Você copia o `li_at` do navegador em que já usa o LinkedIn (o passo a passo aparece na tela), sem passar pela tela de login.
4. Se o Windows bloquear o comando `radar`, rode pelo Python: `uv run python -m radar login`.

## Onde ficam os dados

Tudo fica **fora do repositório**, em `~/.radar/` (no Windows, `C:\Users\<você>\.radar\`):

- `navegador/<conta>/<navegador>/`: o perfil do navegador com a sessão (cookies). É segredo, então não compartilhe.
- Depois, `radar.db`: o banco com os prospects (dados pessoais, sujeitos à LGPD).

O Radar **nunca** guarda a sua senha do LinkedIn.

## Desenvolvimento

```powershell
uv run pytest                 # testes rápidos
uv run pytest -m navegador    # testes que abrem o Chrome (contra um LinkedIn falso local)
uv run ruff check .           # lint
uv run ruff format .          # formatação
```

## Documentação

- [Backlog](docs/BACKLOG.md)
- [ADR-003: modo copiloto](docs/adr/003-modo-copiloto.md) (vale hoje)
- [ADR-001: automação por navegador](docs/adr/001-acesso-linkedin.md) (substituída)
- [ADR-002: stack](docs/adr/002-stack.md)
- [CLAUDE.md](CLAUDE.md): contexto para as sessões de código com IA

## Aviso

O Radar é de uso interno e não automatiza ações no LinkedIn. Os dados de pessoas vêm de fontes de terceiros e estão sujeitos à LGPD; veja o backlog (RL-060 a RL-067).
