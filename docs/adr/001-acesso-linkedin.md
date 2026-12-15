# ADR-001 — Acesso ao LinkedIn por automação própria (Playwright)

- **Status:** ~~aceita em 21/10/2026~~ **substituída pela [ADR-003](003-modo-copiloto.md) em 01/11/2026** (risco de ban da conta pessoal). Mantida como histórico; o código dela está congelado.
- **Decisores:** Gilvandro

## Contexto

O Radar precisa buscar pessoas e empresas, ler perfis, enviar convites e mensagens e acompanhar respostas.

A API oficial do LinkedIn não cobre esse caso. Ela não busca membros, não envia convites e não envia mensagens entre membros. O programa de parceiros do Sales Navigator (SNAP) também não está aceitando novos parceiros.

### Opções avaliadas

| Caminho | Como funciona | Custo | Prós | Contras |
|---|---|---|---|---|
| A. API "por conta" (Unipile, Linked API) | Um provedor opera a sua conta do LinkedIn em seu nome | ~€49/mês até 10 contas (Unipile) ou ~US$49/conta/mês (Linked API) | Pronto em horas, pouca manutenção | Custo mensal e dependência de fornecedor |
| **B. Automação própria (Playwright)** | Um script controla um Chrome logado na conta | Zero em licença | Controle total, sem fornecedor | Manutenção quando a tela muda e risco de detecção |
| C. Bases de terceiros (Coresignal, PDL, Apollo…) | Consulta uma base já coletada | Cobrança por registro | Enriquecimento em volume | Dados velhos e não envia nada |

## Decisão

**Caminho B**: automação própria com Playwright (Python), controlando o **Chrome instalado** na máquina com um **perfil de navegador dedicado** ao Radar.

- **Login manual, uma vez só** (`radar login`). O Radar nunca guarda a senha. Ele reaproveita a sessão que fica no perfil dedicado, e assim a verificação em duas etapas funciona normalmente.
  - O login é detectado pelo cookie de sessão `li_at`, não pela URL. Assim, telas intermediárias depois do login não atrapalham.
  - **Alternativa** (adicionada em 22/10/2026, depois que o primeiro `radar login` falhou no Windows): `radar login --cookie`. Você cola o `li_at` do navegador em que já está logado. Risco: o LinkedIn pode encerrar uma das duas sessões.
  - O navegador é configurável (`chrome`, `msedge`, `chromium`), com um perfil por conta e por navegador. O `radar diagnostico` mostra qual funciona na máquina.
- **O perfil e o banco ficam fora do repositório**, em `~/.radar/`. Os cookies de sessão são segredo, e a pasta Documentos pode estar sincronizada com a nuvem (OneDrive).
- **Navegador visível** por padrão, rodando na máquina local, uma ação de cada vez.
- **Tudo o que toca o LinkedIn fica em `src/radar/linkedin/`** (RL-006), por trás da interface `LinkedInClient`. Se um dia mudarmos para o caminho A, só esse módulo muda.
- **Sem técnicas de disfarce** (plugins "stealth", proxies, falsificação de impressão digital do navegador). A proteção da conta vem do volume baixo e do ritmo humano (governor, RL-007), não de esconder a automação.

## Consequências

**Positivas**
- Nenhum custo de licença e nenhuma dependência de fornecedor.
- Tudo o que a conta enxerga no navegador fica acessível.

**Negativas e como lidamos com elas**
- **Mudanças de layout quebram a extração.** Os seletores ficam num lugar só, e o comando `radar sessao` (e um diagnóstico futuro) avisa cedo quando algo quebra. No spike, testamos duas formas de extração:
  1. **DOM**: seletores e papéis de acessibilidade (ARIA) na página.
  2. **Rede**: ler as respostas JSON que a própria página do LinkedIn recebe enquanto carrega, que costumam ser mais estáveis que o HTML.

  Se as duas falharem num perfil, a IA extrai os campos do texto da página (é mais caro, mas resiste a mudanças de layout).
- **Risco de restrição da conta**, porque o Contrato do Usuário proíbe automação. Para reduzir:
  - limites conservadores (RL-007);
  - aprovação humana antes de cada envio (RL-016);
  - pausa automática e manual (RL-064);
  - começar com uma conta só e em volume baixo.
- **Precisa da máquina ligada** para rodar. Isso é aceitável enquanto o uso for interno. A ida para a nuvem fica na Fase 5 (RL-053), com cuidado com mudanças de IP e localização.

## Conta

- **Agora:** a conta pessoal do Gilvandro (gratuita). Ela tem limite de uso comercial na busca e uma cota pequena de convites com nota. O spike vai levantar os números reais.
- **Depois:** a conta Premium da empresa (RL-025), com perfil de navegador e limites próprios.

## Validação (preencher no RL-001)

| Item | Resultado |
|---|---|
| `radar login` e `radar sessao` funcionam; a sessão continua depois de fechar o navegador | |
| Busca de pessoas: resultados por página e quantas páginas a conta gratuita mostra | |
| Busca de empresas: idem | |
| Leitura de perfil: DOM ou rede, qual foi mais estável | |
| Lista de convites pendentes (página "Gerenciar convites") | |
| Cota de convites com nota e limite de caracteres da conta gratuita | |
| Algum aviso, captcha ou verificação durante o spike? | |
| **Decisão final** (manter B ou rever) | |
