# CLAUDE.md

Contexto para sessões de código com IA neste repositório.

## O projeto

O Radar LinkedIn é uma ferramenta interna (do Gilvandro e da empresa dele) para encontrar, qualificar e abordar possíveis clientes, com IA e agentes. Ainda não existe plano de venda.

- O **backlog** está em `docs/BACKLOG.md`. Ele é a fonte da verdade do que fazer e em que ordem.
- As **decisões** ficam em `docs/adr/`. A que vale hoje é a [ADR-003](docs/adr/003-modo-copiloto.md): **modo copiloto**. Nenhum código toca a conta do LinkedIn de ninguém. O Radar acha as pessoas por outras fontes, qualifica e escreve com IA, e monta a fila do dia; **uma pessoa envia à mão** no LinkedIn. E-mail pode ser automatizado, com aprovação (Fase 2).
- A [ADR-001](docs/adr/001-acesso-linkedin.md) (Playwright) foi **substituída**. Seu código está congelado.
- [ADR-002](docs/adr/002-stack.md): Python.

## Estado atual

Fase 0 feita (RL-002, 003, 004). O próximo é o **RL-001**, o spike das fontes de dados (Apollo no plano grátis, CNPJ aberto, Brave Search), e o **RL-010** (ICP, tarefa do Gilvandro). Ao concluir um item, marque os checkboxes no backlog.

## Stack e comandos

Python 3.12+, `uv`, Typer, pydantic-settings, Playwright (API síncrona), pytest, ruff.

```bash
uv sync                       # instala
uv run radar --help           # CLI
uv run pytest                 # testes rápidos (sem navegador)
uv run pytest -m navegador    # testes com navegador real contra servidor local
uv run ruff check . && uv run ruff format .
```

O desenvolvimento acontece no **Windows**. Evite comandos e caminhos que só funcionam em Unix, e use `pathlib`.

## Estrutura

```
src/radar/
  cli.py            comandos (Typer)
  config.py         Settings (prefixo RADAR_, lê .env)
  navegador.py, diagnostico.py, linkedin/sessao.py
                    🧊 CONGELADOS (ADR-003): automação de navegador, sem uso. Não ampliar.
tests/
docs/BACKLOG.md, docs/adr/
```

## Regras (não negociáveis)

1. **Nenhum código interage com a conta do LinkedIn de ninguém.** Nada de abrir sessão, clicar, buscar, convidar, mandar mensagem ou ler a caixa. O Radar pode, no máximo, abrir uma URL do LinkedIn no navegador **da pessoa** e copiar texto para a área de transferência (`radar hoje`).
2. **Aprovação humana antes de qualquer abordagem**, em qualquer canal, até a Fase 4 decidir o contrário (e então só e-mail).
3. **Opt-out vale em todos os canais.** A lista de bloqueio (RL-072) é checada antes de qualquer abordagem.
4. **Fontes de dados passam por uma interface** (`FontePessoas`), com uma implementação falsa para testes. Testes não chamam serviços reais nem gastam créditos.
5. **Respeitar o orçamento** (RL-007): consultas pagas e chamadas de IA registram custo e param no limite.
6. **Segredos e dados pessoais nunca entram no repositório.** Chaves só no `.env`; banco em `~/.radar/`; nada disso em log. Fixtures versionadas usam dados inventados.
7. **Dados pessoais são mínimos e profissionais** (LGPD): cargo, empresa, contato de trabalho. Nada de dado sensível.

## Convenções

- Nomes do domínio em **português** (`pessoa`, `empresa`, `buscar_pessoas`). Termos técnicos consagrados podem ficar em inglês.
- Type hints em tudo. Funções pequenas. ruff limpo antes de concluir.
- Mensagens da CLI em português, curtas, dizendo o que fazer a seguir.
- Decisão nova e relevante vira um ADR em `docs/adr/NNN-titulo.md`.
