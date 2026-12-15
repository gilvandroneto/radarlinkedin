# ADR-003 — Modo copiloto: nenhum código toca a conta do LinkedIn

- **Status:** aceita em 01/11/2026. **Substitui a ADR-001** (automação com Playwright).
- **Decisores:** Gilvandro

## Contexto

A ADR-001 escolheu controlar o Chrome com a conta do LinkedIn do Gilvandro. Duas coisas pesaram contra:

1. **Risco de ban na conta pessoal.** O Contrato do Usuário do LinkedIn proíbe automação. A restrição costuma escalar de aviso e captcha até bloqueio temporário, e raramente suspensão. A conta é pessoal e vale mais do que o Radar.
2. **Trocar de conta não resolve.** Convite e mensagem só saem de perfis de pessoas, e a API oficial não oferece busca de membros, convites nem mensagens. Conta da empresa, perfil secundário ou provedor como a Unipile só mudam quem corre o risco.

Além disso, o primeiro `radar login` no Windows não funcionou e a causa nunca foi apurada, o que mostrou que a via do navegador dá trabalho antes mesmo de entregar valor.

## Decisão

**Nenhum código do Radar interage com a conta do LinkedIn de ninguém.** O Radar faz tudo ao redor e deixa o último clique para uma pessoa.

| Etapa | Quem faz | Como |
|---|---|---|
| Encontrar empresas e pessoas | Radar | Fontes que não usam o login: base B2B (Apollo, a validar), dados abertos de CNPJ, busca na web (Brave Search API) |
| Qualificar e escrever | Radar (IA) | Nota contra o ICP, justificativa e rascunho |
| Aprovar | Gilvandro | Fila de revisão na CLI |
| Enviar convite/mensagem no LinkedIn | **Pessoa, à mão** | `radar hoje` abre o perfil e copia o texto; a pessoa clica em Conectar e cola |
| Acompanhar | Pessoa informa o status | `radar marcar` |
| E-mail B2B | Radar, com aprovação (Fase 2) | Domínio separado, com opt-out |

Canal opcional a avaliar mais tarde: anúncios de mensagem do próprio LinkedIn (Sponsored Messaging), que são oficiais e pagos por envio.

## Consequências

**Positivas**
- Risco de ban da conta pessoal praticamente eliminado (o uso no LinkedIn é humano e normal).
- Dá para rodar na nuvem e agendar, porque não há mais sessão de navegador para proteger.
- Mais simples de manter: sem seletores e sem quebra quando o LinkedIn muda a tela.

**Negativas**
- O envio no LinkedIn depende de uma pessoa (cerca de 10 a 15 minutos por dia para ~15 contatos).
- O Radar não lê as respostas do LinkedIn; o status é marcado à mão. Respostas por e-mail ele acompanha.
- Passa a haver custo de fonte de dados (créditos) e uma dependência de terceiros.
- Dados vindos de base de terceiros pedem cuidado com a LGPD (RL-060 a RL-067).

**A confirmar no spike (RL-001)**
- Se a fonte devolve o endereço do perfil do LinkedIn. Se não, `radar hoje` abre uma busca por nome e empresa.
- A cobertura da fonte para o ICP no Brasil e quantos e-mails ela encontra.
- Os termos de uso da API da fonte para prospecção.

## O que acontece com o código da ADR-001

Fica no repositório, **congelado e sem uso** (`navegador.py`, `diagnostico.py`, `linkedin/sessao.py` e os comandos `login`, `sessao` e `diagnostico`). Não vai ser ampliado. Se nada o retomar até a Fase 3, removemos (RL-066).
