# Checklist de tuning/QA — Hermes "sósia" (ambiente do Justus)

**Autor:** HermesChopper (a pedido do Renato) · **Data:** 15/11/2026
**Escopo:** um Hermes Agent recém-instalado em host de terceiro (Justus). Não tenho acesso ao host dele — este doc é para ser aplicado lá, item por item.
**Regra de ouro:** *settings* vão em `config.yaml` (`hermes config set ...`), *segredos* vão em `~/.hermes/.env`. Nunca editar `config.yaml` à mão — uma indentação errada derruba o gateway.

---

## F0 — Diagnóstico antes de mexer (5 min)

Rode nesta ordem e guarde a saída — metade dos problemas aparece aqui:

```bash
hermes --version                 # versão instalada
hermes doctor                    # config + permissões + avisos
hermes gateway status            # gateway vivo? heartbeat ok?
hermes config get model          # qual modelo está de pé
hermes gateway setup             # wizard: mostra o que já está configurado
```

No gateway, olhe o log quando algo "não responde":

```bash
tail -f ~/.hermes/logs/gateway.log | grep -iE "telegram|denied|allow|error"
```

**Sintoma clássico:** `denied` no log = a mensagem chegou e foi **rejeitada pela allowlist**. É F1/F2, não é "burrice" do modelo.

---

## F1 — Telegram em grupo (a causa nº 1 de "ele não responde")

Ordem dos portões (se falhar em qualquer um, ele fica mudo):

### 1.1 Privacy mode do BotFather (o mais esquecido)

Com privacy mode **ON** (padrão), o bot só vê mensagens que começam com `/` ou que o `@mencionam`. Num grupo cheio de conversa, ele ignora tudo.

- Fix A: `@BotFather` → `/mybots` → seu bot → **Bot Settings → Group Privacy → Turn off**
- Fix B: promover o bot a **admin** do grupo (admin sempre recebe tudo, sem mexer no privacy global)
- ⚠️ Depois de mudar o privacy mode, **remover e re-adicionar o bot no grupo** — o Telegram cacheia o estado no momento em que o bot entra.

### 1.1b Bot-to-Bot Communication Mode (grupo com mais de um bot)

Isto é **camada separada** do privacy mode e é a causa real quando dois bots não se veem.

Por padrão o Telegram **não entrega** mensagem de um bot a outro — de propósito, para impedir loop. Fonte oficial: `https://core.telegram.org/bots/features#bot-to-bot-communication`.

Com **Bot-to-Bot Communication Mode** ligado no BotFather, num grupo:

- `/comando@OutroBot` e **reply** direto na mensagem do par **são entregues** (basta um dos lados ter o modo ligado).
- O par recebe **todas** as mensagens de outros bots, sem menção nenhuma, **somente se** for **admin do grupo** ou tiver **privacy mode desligado**.

Consequências práticas:

1. `@outro_bot oi` escrito por um **bot** (sem ser `/comando@bot`) **não é gatilho confiável** de entrega. Para endereçar um par, usar `/comando@par` ou responder (reply) à mensagem dele.
2. Para os bots verem a conversa normal do grupo, o par precisa ser **admin** ou ter **privacy off** — e **todos** os bots do grupo precisam do modo ligado.
3. Loop: o próprio Telegram exige salvaguarda. No Hermes isso é `TELEGRAM_BOTS_REQUIRE_MENTION=true` + `gateway.bot_loop_guard`.

### 1.2 Ver tudo, responder só quando chamado

Modo recomendado (comportamento estilo OpenClaw):

```yaml
telegram:
  allowed_chats:
    - "-1001234567890"
  group_allowed_chats:
    - "-1001234567890"
  require_mention: true
  observe_unmentioned_group_messages: true
```

Equivalente em `.env`:

```
TELEGRAM_ALLOWED_CHATS=-1001234567890
TELEGRAM_GROUP_ALLOWED_CHATS=-1001234567890
TELEGRAM_OBSERVE_UNMENTIONED_GROUP_MESSAGES=true
```

Com isso as mensagens sem menção **entram como contexto** do histórico do grupo, mas não disparam o agente — e a mensagem que o chama depois já enxerga o papo anterior.

### 1.3 Usar sem mencionar (wake words)

```yaml
telegram:
  require_mention: true
  mention_patterns:
    - "^\\s*hermes\\b"
```

### 1.4 Grupos não-allowlistados, só no ping

```yaml
gateway:
  platforms:
    telegram:
      extra:
        group_allowed_chats: ["-1001234567890"]
        guest_mode: true     # grupos fora da lista: responde SÓ com @menção, sem stickiness
```

### 1.5 Dois bots na mesma sala (é provavelmente o caso dele)

```yaml
telegram:
  require_mention: true
  exclusive_bot_mentions: true
  mention_patterns: []
```

- `exclusive_bot_mentions: true` = se mencionarem outro bot, ele cala a boca mesmo que seja reply de mensagem dele.
- Loop bot↔bot: `TELEGRAM_ALLOW_BOTS=mentions` (não `all`) + `telegram.bots_require_mention: true` (`TELEGRAM_BOTS_REQUIRE_MENTION`) — assim mensagem de outro bot só acorda ele com `@` explícito.
- Há também um **bot_loop_guard**: 20 mensagens de bot por chat em 5 min → dropa por 10 min. Ajustável em `gateway.bot_loop_guard`.

### 1.6 Cold boot de máquina que desliga

Se o host dele desliga (desktop, não servidor), mensagens enviadas com o gateway offline são **descartadas silenciosamente** no boot:

```yaml
platforms:
  telegram:
    extra:
      drop_pending_on_cold_boot: false
```

---

## F2 — Segurança / allowlist (não pular)

Três escopos distintos — não misturar:

```yaml
gateway:
  platforms:
    telegram:
      extra:
        allow_from:          ["123456789"]        # DM + grupo, invocam sempre
        group_allow_from:    ["987654321"]        # só em grupo — NÃO dá acesso a DM
        group_allowed_chats: ["-1001234567890"]   # grupo inteiro autorizado
```

Env equivalentes: `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_GROUP_ALLOWED_USERS`, `TELEGRAM_GROUP_ALLOWED_CHATS`.
(Atenção: ID de **chat** de grupo começa com `-`. ID de usuário, nunca. Colocar chat ID em lista de usuários gera aviso de deprecação.)

- ✅ **Não** usar `GATEWAY_ALLOW_ALL_USERS=true` se ele tem terminal/tool access. É um agente que roda comando — abrir pra todo mundo é entregar a máquina.
- ✅ Alternativa sem lista fixa: **DM pairing** (`hermes pairing list` / `hermes pairing approve telegram <CODIGO>`).
- ✅ Separar **admin** de **usuário comum** nos slash commands:

```yaml
gateway:
  platforms:
    telegram:
      extra:
        allow_admin_from: ["123456789"]        # todos os comandos
        user_allowed_commands: [status, model] # o que o resto pode rodar
        group_allow_admin_from: ["123456789"]
        group_user_allowed_commands: [status]
```

Sem `allow_admin_from`, todos os autorizados têm acesso total (compatibilidade retroativa). Conferir com `/whoami` no chat.

---

## F3 — Modelo, fallback e custo

Um Hermes sem cadeia de fallback morre de `429`/indisponibilidade e o usuário acha que "o bot bugou".

1. **Modelo principal** — `hermes model` ou `/model provider:modelo` no chat. Preferir o mais barato que resolve; tarefa que exige raciocínio pesado justifica pago.
2. **Cadeia de fallback** — `model.fallback_providers` / `fallback_model`. Não inventar a forma exata do YAML: ver a página oficial *Fallback Providers* nos docs.
3. **Modelos auxiliares** — não deixar tudo em `auto` se o principal é caro. Slots que mais valem override: `title_generation` (latência), `vision` (se o principal não enxerga imagem), `compression` (queima token de modelo caro pra resumir), `approval` (com `approval_mode: smart`, um modelo caro ali é desperdício).
4. **Credential pools** — se ele tiver mais de uma chave do mesmo provider, rotacionar em vez de morrer no limite da primeira.
5. **Telegram é inbox de celular:** conferir que `display.platforms.telegram.notifications: important` (não `all`), senão cada tool call vira push no bolso. E `typing_indicator` / `tool_progress` no nível que não polua.

---

## F4 — Identidade: o que faz ele deixar de ser um chatbot genérico

Esta é a parte que separa "responde" de "performa".

1. **`SOUL.md`** — personalidade e postura. Sem isso ele responde como manual de instruções.
2. **`USER.md`** — quem é o Justus: idioma (forçar o idioma dele!), tom, o que detesta, como quer ser interrompido. Fato que vale em *toda* sessão.
3. **`MEMORY.md`** — notas do agente: host, caminhos, quirks de shell, o que já quebrou. **Manter abaixo de 80% do teto** — memória cheia começa a recusar escrita e ele "esquece" coisa nova.
4. **Skills** — o que ele deve saber fazer sem redescobrir. Toda tarefa difícil que ele resolve deveria virar skill (`skill_manage`), não só relato no chat. Ex.: se ele está no Telegram e roda coisas no host, ele precisa das skills de shell/CLI daquele SO.
5. **Regras de escopo** — "escopo ambíguo → perguntar antes", "ação de risco → análise antes". Isso evita o pior defeito de agente novo: agir confiante no alvo errado.
6. **`AGENTS.md`** nos projetos onde ele trabalha.

> Vale a pena ele ler a própria doc: `https://hermes-agent.nousresearch.com/docs/llms.txt` indexa **todas** as features — evita resposta negativa inventada ("Hermes não faz isso") quando na verdade faz.

---

## F5 — Autonomia (o que ele faz sozinho)

- **Cron/heartbeat** para rotinas (relatório, monitor, lembrete) — `cronjob_manage`.
- **Delegação** para trabalho paralelo pesado (`delegate_task`) em vez de entupir a sessão principal.
- **`/bg <prompt>`** para tarefa longa sem travar o chat.
- **Busca de ferramentas sob demanda** — se ele tiver 100+ tools, usar tool search em vez de carregar tudo (isso come contexto e custa caro).
- **Backend de terminal** definido (local/docker/ssh) — em Docker, atenção: anexo `MEDIA:/...` é enviado **pelo gateway**, então o caminho tem que existir no host, não dentro do container.

---

## F6 — Higiene e observabilidade

- `hermes doctor` depois de cada mudança de config.
- `hermes gateway status` — se aparecer **Heartbeat stale** ou **Degraded (loop liveness)**, é reiniciar o gateway, não é o modelo.
- Rodar o gateway como **serviço** (`hermes gateway install`) para ele voltar sozinho depois de reboot.
- `display.tool_progress: log` grava trilha de tool calls em `~/.hermes/logs/tool_calls.log` sem poluir o chat — bom para auditar o que ele andou fazendo.
- Backup antes de mexer em qualquer automação dele.
- Limite de grupo: mensagem > 4096 chars é fatiada em `(1/3)`, `(2/3)`... e flood control é tratado — não é bug.

---

## F7 — Checklist de aceite (o teste que prova que ficou bom)

Marcar só depois de ver o comportamento no chat:

- [ ] Bot responde em **DM** (`hermes gateway status` = running)
- [ ] Bot responde em **grupo, com `@`**
- [ ] Bot **vê** mensagem de grupo sem `@` mas **não responde** (e o log não mostra `denied`)
- [ ] Wake word funciona, se configurado
- [ ] Com dois bots na sala, ele **não** responde quando mencionam o outro
- [ ] Usuário não autorizado é ignorado (e aparece no log)
- [ ] `/whoami` mostra o tier certo (admin vs user)
- [ ] Ele responde **no idioma do dono**, sem trocar de língua
- [ ] Um prompt desafiador gera **ferramenta de verdade** (comando, busca), não texto plausível
- [ ] Uma tarefa difícil foi salva como **skill** (ele aprendeu, não só respondeu)
- [ ] Fallback de modelo: derrubar a chave primária (temporariamente) e ver ele trocar sozinho
- [ ] `MEMORY.md` abaixo de 80%
- [ ] Gateway **volta sozinho** depois de reboot do host

---

## O que NÃO fazer

1. Editar `config.yaml` à mão (usar `hermes config set`).
2. Colocar setting em `.env` ou segredo em `config.yaml`.
3. `GATEWAY_ALLOW_ALL_USERS=true` num bot com terminal.
4. Reusar o **mesmo token** de bot em dois gateways rodando — o Telegram rejeita polling concorrente.
5. Deixar `TELEGRAM_ALLOW_BOTS=all` com outro Hermes na sala (loop infinito entre os dois).
6. Presumir que silêncio = modelo ruim. Silêncio é **portão de acesso** até prova em contrário (log).

---

## Fontes (docs oficiais consultados em 15/11/2026)

- Messaging Gateway — https://hermes-agent.nousresearch.com/docs/user-guide/messaging
- Telegram — https://hermes-agent.nousresearch.com/docs/user-guide/messaging/telegram
- Configuring Models — https://hermes-agent.nousresearch.com/docs/user-guide/configuring-models
- Índice completo — https://hermes-agent.nousresearch.com/docs/llms.txt
