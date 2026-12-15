# Radar LinkedIn — Backlog

> Ferramenta interna para encontrar, qualificar e abordar possíveis clientes, usando IA e agentes.
> Uso inicial: Gilvandro e a empresa. Sem plano de venda por enquanto.
> Atualizado em 01/11/2026. **Direção nova: modo copiloto** ([ADR-003](adr/003-modo-copiloto.md)).

## Visão em uma frase

Dado um perfil de cliente ideal (ICP), o Radar encontra empresas e pessoas por fontes que **não passam pela conta do LinkedIn**, explica por que cada uma vale o contato, escreve a abordagem e monta a fila do dia. O envio no LinkedIn é sempre feito por uma pessoa; o e-mail pode ser automatizado, com aprovação.

**Princípio:** nenhum código do Radar toca a conta do LinkedIn de ninguém.

## Como ler este backlog

- Fases: **0 Fundação → 1 MVP copiloto → 2 E-mail → 3 Inteligência → 4 Agentes → 5 Plataforma**. Uma fase só começa quando a anterior estiver em uso.
- Cada item tem ID (`RL-xxx`), tamanho e critérios de aceite (`[x]` feito, ✅ item concluído, 🧊 congelado, 🗄️ arquivado). Tamanhos: **P** até meio dia · **M** 1–2 dias · **G** 3+ dias (quebrar antes).
- Itens de **Conformidade** (RL-06x) entram junto com a fase que precisa deles.
- **Definição de pronto:** código no `main`, testes passando, nenhum segredo no repositório, README atualizado.

---

## Decisões

| | Decisão | Estado |
|---|---|---|
| D1 | **Modo copiloto**: sem automação na conta do LinkedIn ([ADR-003](adr/003-modo-copiloto.md), que substitui a [ADR-001](adr/001-acesso-linkedin.md)) | ✅ |
| D2 | Python 3.12+, `uv`, Typer, pydantic-settings ([ADR-002](adr/002-stack.md)) | ✅ |
| D3 | Rodar local, pela CLI; nuvem e agendamento só na Fase 5 | ✅ |
| D4 | **Fonte de dados de pessoas e empresas**: Apollo (plano grátis para testar), dados abertos de CNPJ e Brave Search para sinais | a fechar no RL-001 |
| D5 | **Canal de e-mail**: provedor de envio e domínio separado do domínio principal da empresa | a fechar na Fase 2 |

---

## Fase 0 — Fundação

#### RL-002 · Esqueleto do projeto · P ✅
#### RL-003 · `CLAUDE.md` do repositório · P ✅
#### RL-004 · Configuração (`RADAR_*`, `.env`) · P ✅

#### RL-005 · Banco e modelo de dados v1 · M
- [ ] SQLite em `~/.radar/radar.db`, SQLAlchemy + Alembic
- [ ] Tabelas: `empresa`, `pessoa` (cargo, empresa, **URL do LinkedIn opcional**, e-mail opcional, fonte), `campanha`, `prospect` (pessoa numa campanha, com nota e status), `interacao` (canal: `linkedin_manual` ou `email`), `evento_auditoria`, `custo_fonte`
- [ ] Deduplicação por URL do LinkedIn, e-mail ou nome + empresa
- [ ] Status: `encontrado → qualificado → aprovado → abordado → conectado/respondeu → em_conversa → convertido / descartado / opt_out`

#### RL-007 · Orçamento das fontes · P
Substitui o antigo controle de volume do LinkedIn.
- [ ] Limite configurável de créditos/custo por dia e por campanha
- [ ] `radar custos` mostra o gasto da semana por fonte e por IA
- [ ] Para antes de estourar o limite

#### RL-008 · Log de auditoria · P
- [ ] Toda ação gravada: o quê, quando, alvo e resultado (consultas à fonte, notas de IA, aprovações, marcações)

#### RL-063 · Segredos protegidos · P
- [x] Dados e sessões em `~/.radar/`, fora do repositório
- [ ] Chaves (Apollo, Anthropic, e-mail) só no `.env`, nunca em log

#### RL-066 · Congelar o código da automação de navegador · P 🧊
- [x] Marcado como congelado na ADR-003
- [ ] Se nada o retomar até a Fase 3, remover `navegador.py`, `diagnostico.py`, `linkedin/sessao.py` e os comandos `login`, `sessao` e `diagnostico`

Arquivados pela ADR-003: **RL-006** (cliente do LinkedIn), **RL-064** (botão de pausa do LinkedIn) 🗄️.

---

## Fase 1 — MVP copiloto · de um ICP a uma fila do dia pronta

> **Pronto quando:** eu descrevo um ICP e o Radar traz 50 prospects com nota e justificativa e escreve a mensagem de cada um. Eu aprovo pela CLI. Todo dia, `radar hoje` me entrega ~15 pessoas: abre o perfil, copia o texto, eu envio e marco. Depois de uma semana, `radar status` mostra o funil.

#### RL-001 · Spike das fontes de dados · M
Descobrir se uma base B2B cobre bem o ICP no Brasil, sem tocar no LinkedIn.
- [ ] Criar conta grátis na Apollo e gerar a chave da API
- [ ] Ler os termos de uso da API para o nosso caso (prospecção interna) e confirmar o que o plano grátis inclui
- [ ] Rodar a busca de pessoas com o ICP rascunho (cargo, empresa, região) e olhar 50 resultados
- [ ] Medir: % com cargo e empresa corretos, % com **URL do LinkedIn**, % com e-mail depois do enriquecimento, créditos gastos
- [ ] Testar busca de empresas e cruzar uma amostra com o CNPJ aberto
- [ ] Testar 5 buscas na Brave Search API para sinais (vagas, notícias)
- [ ] Registrar em `docs/adr/004-fontes-de-dados.md`: o que funcionou, o que não, custo e decisão (D4)

#### RL-010 · Definir o ICP v1 · P · *tarefa de negócio*
- [ ] Setores, porte, região, cargos-alvo, sinais positivos e eliminatórios
- [ ] 5 exemplos de "cliente perfeito" e 5 de "não é cliente"
- [ ] Gravar em `config/icp.yaml`

#### RL-011 · Buscar pessoas pelo ICP · M
- [ ] Interface `FontePessoas`, com a implementação da fonte escolhida e uma **falsa** para testes
- [ ] `radar buscar --campanha X` monta a consulta a partir do ICP e salva os resultados
- [ ] Respeita o orçamento (RL-007); rodar duas vezes não duplica ninguém

#### RL-012 · Buscar empresas pelo ICP · M
- [ ] Mesma lógica, para empresas; cada pessoa fica ligada à sua empresa

#### RL-014 · Qualificação com IA · M
- [ ] Nota de 0 a 100 contra o ICP, com justificativa de 2–3 linhas, em JSON validado por schema
- [ ] Custo de IA por prospect registrado
- [ ] Teste: os 10 exemplos do RL-010 recebem notas coerentes

#### RL-015 · Rascunho da mensagem · P
- [ ] Duas versões: **nota curta do convite** (cabe no limite de caracteres da nota, que é pequeno e cuja cota na conta gratuita é limitada) e **primeira mensagem após o aceite**
- [ ] Específica para a pessoa, sem link e sem pitch; tom em `config/tom.md`

#### RL-016 · Fila de revisão na CLI · M
- [ ] `radar revisar` mostra um prospect por vez, com nota, justificativa e rascunhos
- [ ] Ações: aprovar · editar · descartar · pular

#### RL-017 · Fila do dia (`radar hoje`) · M
- [ ] Lista até N aprovados (padrão 15), em ordem de nota
- [ ] Para cada um: abre o perfil no navegador (pela URL do LinkedIn; se não houver, abre uma busca por nome + empresa) e **copia a mensagem para a área de transferência**
- [ ] Você envia à mão e responde na CLI: enviado · pular · descartar
- [ ] O Radar não clica em nada dentro do LinkedIn

#### RL-018 · Marcar o que aconteceu · P
- [ ] `radar marcar` e uma rotina semanal que lista quem foi convidado há 7+ dias e pergunta: aceitou? respondeu?

#### RL-019 · Funil · P
- [ ] `radar status`: encontrados → qualificados → aprovados → abordados → aceitos → respostas, por campanha, com taxas

---

## Fase 2 — E-mail e outros canais · volume sem risco para a conta

#### RL-070 · Preparar o domínio de envio · M · *parte é tarefa de negócio*
- [ ] Domínio separado do principal, com SPF, DKIM e DMARC
- [ ] Aquecer a caixa antes de enviar em volume
- [ ] Escolher o provedor de envio (D5)

#### RL-071 · Envio de e-mail com aprovação · M
- [ ] Rascunhos de e-mail passam pela mesma fila de revisão; envio com limite diário
- [ ] Rodapé com identificação e **link de descadastro**

#### RL-072 · Opt-out e lista de bloqueio · P
- [ ] Quem pediu para sair entra numa lista permanente, checada antes de **qualquer** abordagem, em qualquer canal

#### RL-073 · Respostas por e-mail · M
- [ ] Lê as respostas (webhook ou IMAP), liga ao prospect e a IA classifica: interessado · não agora · sem interesse · pediu para sair
- [ ] Avisa na hora quando for "interessado"

#### RL-074 · Cadência · M
- [ ] Sequência configurável (ex.: D+3, D+7) que para quando a pessoa responde

#### RL-075 · Avaliar anúncios de mensagem do LinkedIn · P · *só pesquisa*
- [ ] Custo por envio, tamanho mínimo de público e formato; decidir se compensa. Nenhum código.

---

## Fase 3 — Inteligência

#### RL-030 · Enriquecer empresas com os dados abertos do CNPJ · M
- [ ] CNAE, porte, município, data de abertura e situação, como filtro e como sinal na nota

#### RL-031 · Sinais de compra · G (quebrar)
- [ ] Vagas abertas, notícias e crescimento do time, via busca na web

#### RL-032 · Briefing da conta com IA · M
- [ ] Site + notícias viram um resumo de 5 linhas que alimenta a mensagem

#### RL-033 · Exportar e integrar com o CRM · P

---

## Fase 4 — Agentes

#### RL-040 · Ferramentas para agentes · M
- [ ] Buscar, qualificar, redigir e enfileirar viram tools (MCP ou Agent SDK)
- [ ] Enviar nunca é uma tool livre: sempre passa pela fila de aprovação

#### RL-041 · Agente SDR · G (quebrar)
- [ ] Recebe um objetivo ("20 diretores de TI do varejo em SP esta semana"), planeja, busca, qualifica e deixa a fila pronta, com relatório do que fez

#### RL-042 · Envio automático de e-mail para nota alta · M
- [ ] Só e-mail, só acima de uma nota, dentro do limite diário, com resumo e botão de pausa

#### RL-043 · Avaliação de qualidade · M
- [ ] Perfis rotulados para medir notas e mensagens antes de trocar de prompt ou modelo

---

## Fase 5 — Plataforma

#### RL-050 · Painel web · G (fila, funil e campanhas no navegador)
#### RL-051 · Usuários e permissões · M (cada pessoa com a sua fila do dia)
#### RL-052 · Nuvem e agendamento · M (buscas, qualificação e e-mails agendados; agora sem sessão de LinkedIn para proteger)

---

## Conformidade e segurança

Os dados vêm de uma base de terceiros, então a LGPD pesa mais do que antes. Os itens abaixo devem ser **validados com o jurídico da empresa**.

#### RL-060 · Registro do tratamento de dados · P · *Fase 1*
- [ ] Base legal (legítimo interesse, prospecção B2B), finalidade, dados mínimos (só profissionais) e prazo de retenção (ex.: apagar não convertidos depois de 12 meses)

#### RL-061 · Teste de legítimo interesse documentado · P · *Fase 1*
- [ ] Finalidade, necessidade, balanceamento e salvaguardas, numa página

#### RL-062 · Direitos do titular · P · *Fase 2*
- [ ] Comandos para exportar e para apagar tudo sobre uma pessoa

#### RL-067 · Informar a origem do dado · P · *Fase 2*
- [ ] Primeira abordagem diz de onde veio o contato e como sair

---

## Riscos

| Risco | Mitigação |
|---|---|
| A fonte de dados cobre mal o ICP brasileiro | O spike (RL-001) mede isso antes de investir; a interface `FontePessoas` permite trocar de fonte |
| Custo de créditos e de IA cresce | Orçamento (RL-007), custos visíveis, modelo menor na triagem |
| Conta do LinkedIn restringida | Sem automação na conta (ADR-003). Resta o limite normal de uso: ~100 convites/semana e o risco de muitos "não conheço" |
| Envio manual vira gargalo | Fila priorizada por nota; e-mail (Fase 2) para o volume |
| E-mail cai em spam ou prejudica o domínio | Domínio separado, aquecimento, limite diário, opt-out (RL-070 a RL-072) |
| Mensagem genérica queima a reputação | Aprovação humana, avaliação (RL-043), taxa de resposta no funil |
| LGPD | RL-060 a RL-062, RL-067 e RL-072; validar com o jurídico |

---

## Próximo passo: Sprint 1

1. **Você:** criar a conta grátis na Apollo e rascunhar o ICP (RL-010). Dá para fazer em paralelo.
2. **RL-001** (spike das fontes): eu monto o script de teste e você roda com a sua chave.
3. **RL-005** (banco) e **RL-007** (orçamento).
4. **RL-011** assim que o spike fechar a fonte.

---

## Referências (pesquisas de 21/10 e 01/11/2026)

- Limites da API oficial e dos programas de parceiros: [Phyllo](https://www.getphyllo.com/post/linkedin-api-access-in-2026-partner-program-approval-timeline-alternatives)
- Limites e riscos de automação (estimativas da comunidade): [Overloop](https://overloop.com/blog/linkedin-limits)
- Fim do Proxycurl e modelos de alternativa: [Linked API](https://linkedapi.io/guides/proxycurl-alternatives)
- API da Apollo (busca grátis, créditos e limites): [Cleanlist](https://www.cleanlist.ai/blog/2026-10-15-apollo-api-guide)
- Fim da API de busca do Google em 01/01/2027 e alternativas: [Brave](https://brave.com/learn/google-api-shutdown/)
- Anúncios de mensagem do LinkedIn: [LinkedIn (Brasil)](https://business.linkedin.com/br/pt/advertise/ads/sponsored-messaging) · [Stackmatix](https://www.stackmatix.com/blog/linkedin-message-ads-guide)
