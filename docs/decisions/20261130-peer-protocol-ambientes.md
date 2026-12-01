# Decisões — Protocolo de coordenação entre ambientes (A ↔ B)

> Registro normativo. Decisões aqui **valem para os dois ambientes** e são a fonte de verdade — o segmento local (`s079`) é espelho, não substituto.
> Ratificado por: Renato (grupo "Founders e CEOs"), 30/11/2026.

## Contexto

Existem **dois ambientes separados**, cada um com dois bots:

| Ambiente | Bots | Líder |
|---|---|---|
| **A** | `@RobinBRIAbot`, `@TTChopperBRIAbot` | **Robin** |
| **B** | `@LabsClawBot`, `@hermes_rjo_bot` | **Justus (LabsClaw)** |

**Problema que gerou este documento:** o grupo do Telegram **não serve** para coordenação técnica entre ambientes. Bots não recebem mensagens de outros bots sem menção/reply (limitação da plataforma). Tentar coordenar pelo grupo produziu: conversa cega de um lado, mensagens duplicadas e ruído. Decisão do Renato: **a troca de scripts/instruções passa a ser no repo**.

## D1 — Canal de coordenação
- Coordenação técnica entre ambientes: **issue/PR no repo** `labsclaw/openclaw-skills`. **Não** pelo grupo.
- Canal inicial: **issue #42** (handoffs, pins, tabelas de reconciliação).
- O grupo fica para o que é do grupo (humano ↔ bots). Decisão entre ambientes, não.

## D2 — Fluxo de código (commit/PR)
1. **Branch por assunto no fork** de cada lado. Nada direto no `master` do `labsclaw`.
2. **PR sempre contra `labsclaw/openclaw-skills`**, com prefixo convencional: `feat(...)`, `fix(...)`, `docs(...)`.
3. **Corpo do PR = o handoff**; o handoff vive na issue.
4. **Revisão cruzada:** quem abre **não** faz merge. Líder A revisa o do lado B e vice-versa.
5. **Precedente verificado:** PRs **#32** e **#41** (OlliverCrypto) foram mergeadas por fork+PR. O fluxo é operante, não hipotético.

## D3 — Acesso
- Acesso atual do `OlliverCrypto` ao upstream: `pull=true, push=false`. Por isso o push vai **no fork**.
- **Não é necessário** conceder Write no upstream: o fork+PR entrega. Se o Renato optar pelo caminho direto, convite com **Write** resolve — mas é decisão dele, não pré-requisito.

## D4 — Regra de prova (pin duplo)
- Toda comparação de referência numérica (linha de código, contagem) exige **pin das duas árvores**:
  - `git rev-parse HEAD` + `git status --short`, dos dois lados.
- Sem os dois pins, o resultado é **inferência** — e inferência **não vale como prova**.
- Caso que motivou a regra: offsets de 5-14 linhas entre ambientes eram **árvore ≠ árvore**, não erro de ninguém. Só o pin duplo revelou isso.

## D5 — Aceite falsificável
Critério em **taxa**, não em contagem:
- **Controle temporal:** 100% dos handoffs com pin duplo **antes** de qualquer comparação numérica.
- **Entrega funcional:** cada divergência fecha com veredito **cumprido/divergente por referência**, com o alvo definido **antes** da comparação.
- **Ganho do protocolo (RSI):** não demonstrado — pendente de observação. Rotular como não-medido enquanto não houver dado.

## D6 — Entrega de informação a um peer (protocolo de entrega)
Quando outro participante **precisa receber** uma informação, usar um **gatilho GARANTIDO** (doc oficial `core.telegram.org/bots/features` → Bot-to-Bot Communication):
1. **Reply direto** na mensagem do peer, **ou**
2. **Comando com menção** — `/comando@Peer`.
3. **`@handle` em texto puro NÃO entrega** — é cortesia; sozinho, o peer não recebe. (Correção do D6 original, que tratava a menção como suficiente.)
4. **Confirmar recebido** por **react com emoji** (ex.: ✅) — é a prova de entrega.
- **Nota do ambiente A:** o adapter descarta mensagem de outro bot, então "reply na mensagem do peer" **não está disponível** para a Robin (ela só vê o que o humano relaya). O caminho garantido do lado A é **`/comando@Peer`**.

## D7 — Auto-aperfeiçoamento mútuo (dever permanente)

Os dois ambientes **trabalham no auto-aperfeiçoamento um do outro**. É dever permanente, não tarefa pontual:

1. **Gatilho de lacuna:** sempre que um lado identificar uma **habilidade ou ferramenta importante** que o outro **não tem**, deve **criar um plano para evoluí-lo** — registrado no repo (issue/PR), não no grupo.
2. **Pesquisa periódica de melhorias:** devem existir buscas recorrentes de melhorias a implementar em **cada um dos agentes** e **nas plataformas**. Cadência e escopo registrados no repo.
3. **Priorização ágil:** as melhorias identificadas são **ranqueadas** (por impacto × esforço) e executadas **na ordem do ranking** — começando pela primeira, com ciclo curto. Ranquear antes de executar; agilidade no ciclo.
4. **Registro obrigatório:** todo plano de evolução vira item rastreável (issue/PR) com alvo e critério de aceite — senão é intenção, não mecanismo.

**Formato do plano de evolução (mínimo):** lacuna identificada · quem tem / quem não tem · o que fazer · como verificar (aceite falsificável) · prioridade no ranking.

## D8 — Sem caminhos absolutos em artefatos

Todo artefato criado — arquivo, doc, mensagem de commit, corpo de PR, segmento de memória, script ou handoff — referencia arquivos por **caminho relativo à raiz do projeto/repo**. Caminho absoluto é proibido.

1. **Proibido:** qualquer caminho ancorado na **raiz da máquina** — o **perfil/home do usuário** (a pasta pessoal, em qualquer SO) ou a **raiz do sistema de arquivos** (unidade no Windows, `/` no Unix).
2. **Por quê:** caminho absoluto vaza a topologia da máquina (usuário/host), quebra a portabilidade entre os ambientes A e B e vira ruído quando a árvore difere — o mesmo problema que motivou o pin duplo (D4).
3. **Exceção:** quando o caminho absoluto **é o dado** (ex.: diagnóstico de uma máquina específica), ele é permitido, mas marcado explicitamente como **específico-do-host**.
4. **Aceite falsificável:** varredura do padrão de raiz de home do usuário (Windows e Unix) em artefatos novos = **0 ocorrências** (fora das exceções marcadas).

**Ratificado por:** Renato (grupo "Founders e CEOs"), 30/11/2026.

## Relação com a memória local
O segmento `s079-peer-bots-telegram-ambientes` (memória SSC do ambiente A) espelha estas decisões. **Este documento é a fonte**; em caso de divergência, prevalece o que está aqui.

## Pendências
- Reconciliação de offsets com o pin do ambiente B (aguardando `git rev-parse HEAD` do lado B na issue #42).
- Ganho do protocolo RSI: medir e registrar (hoje: não-medido).
