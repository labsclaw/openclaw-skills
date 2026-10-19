---
name: ultra-browser-v2
description: "Visible-browser navigation with indexed action space, explicit element state, free-model decision heads, independent verification, stealth layering, and recording-first evidence. Use for web navigation, form fill, scraping, and anti-bot-sensitive flows."
version: 1.0.0
license: MIT
---

# Ultra Browser v2

Navegação de alta confiabilidade em **browser visível** (Chrome real do usuário via CDP), com gravação de evidência de cada execução, decisões por modelos baratos/free, e verificação independente de resultados.

Síntese validada empiricamente (ver `references/eval-results.md`): browser-harness (CDP+recording) + jev-ultrafast (action space indexado, estado explícito, uma decisão por ciclo) + jev-browser-use (handoff decide/verifica) + stealth-navigator (Chrome real) + stealth-timing (delays humanos) + dom-engine (IDs estáveis).

## Quando usar

| Situação                       | Modo                                                         |
|--------------------------------|--------------------------------------------------------------|
| Navegação/form/scraping padrão | **LOOP** (abaixo)                                            |
| Página com Cloudflare/DataDome | LOOP + **STEALTH** (timing humano; esperar passivo)          |
| Sessão logada do usuário (X, Gmail, etc.) | LOOP no Chrome real (perfil herdado)              |
| Extração simples de dados      | `js()` direto + verifier (sem loop de modelo)                |
| Teste de webapp local          | Playwright/webapp-testing (determinístico, fora desta skill) |

## Requisitos

- `browser-harness` no PATH (vem no venv Hermes) — `browser-harness --doctor` deve dar `[ok] daemon alive`
- Chrome com remote debugging permitido (uma vez: diálogo "Permitir")
- Para decisões por modelo: `opencode` CLI (free) ou TypeSafe JEV API (pago, ~10-30x mais rápido)

## O Loop (uma decisão por ciclo)

```
┌──────────────────────────────────────────────────────────────┐
│ 1. SNAPSHOT ATÔMICO (js) — tabela indexada + ESTADO EXPLÍCITO│
│    [1] input · name · value="Roger Oliveira" · placeholder   │
│    [2] select · plan · current=Pro                           │
│    [3] input checkbox · terms · checked=false                │
│    + pageText (primeiros ~1200 chars)                        │
├──────────────────────────────────────────────────────────────┤
│ 2. DECIDIR (UMA chamada de modelo)                           │
│    {"action":"click|type|select|done|blocked",               │
│     "element": <idx>, "value": "<...>", "reason":"..."}      │
├──────────────────────────────────────────────────────────────┤
│ 3. EXECUTAR (js) — guards: elemento existe? visível?         │
│    select: resolver option TEXT -> option VALUE              │
├──────────────────────────────────────────────────────────────┤
│ 4. RE-SNAPSHOT — estado mudou como esperado?                 │
│    (guard de loop: mesma ação 3x = ABORT + diagnosticar)     │
└──────────────────────────────────────────────────────────────┘
DONE do modelo NÃO encerra: só após VERIFIER independente (código).
```

### Regras do snapshot (as 3 que fizeram 3/3 free models passarem)

1. **Estado explícito por elemento** — inputs: `value="..."` ou `value=(empty)` + `placeholder="..."`; select: `current=<texto da opção>`; checkbox: `checked=true/false`. NUNCA mostrar só placeholder/label (modelos pequenos redigitam em loop).
2. **Índices estáveis por ciclo** — `[1]..[N]` na ordem do DOM (incluindo shadow roots); re-indexar a cada snapshot.
3. **pageText incluído** — modelos respondem perguntas sobre conteúdo sem precisar de cliques extra.

### Regras do executor

- `select`: resolver **texto da opção → value real** (`o.text === want || o.value === want`, fallback `includes`) — sem isso o select nunca muda e o modelo entra em loop.
- `type`: focus → set value → dispatch `input` + `change` (React/Vue pegam).
- `click`: elemento visível? (`getBoundingClientRect`) senão re-snapshot.
- **Guard de loop**: mesma ação+elemento 3x seguidas → abortar e diagnosticar (estado do snapshot vs resultado do exec).

### Regras do modelo (prompt de decisão)

- Uma ação JSON por vez, sem markdown.
- **Near-match > bloqueio**: "click the closest match instead of blocking" (big-pickle/deepseek bloqueiam por literalismo sem isso).
- `done` inclui a informação pedida no `reason`.
- `blocked` só quando genuinamente impossível.

### Regras do verifier (independente)

Após `done`, confirmar por **código** (não modelo): URL esperada? texto/resultante presente? valor do campo correto? Sem PASS do verifier, o loop continua (máx +3 ciclos) ou escala.

## Stealth em camadas (escala progressiva)

1. **Base** (sempre): Chrome real do usuário via CDP — perfil logado, fingerprint genuíno. Elimina 90% dos sinais de bot.
2. **Timing humano** (site público): delays variáveis 300ms–2.5s entre ações (nunca fixo); hover antes de click importante; scroll em passos; typing char-a-char só em campos sensíveis (login).
3. **Challenge**: Cloudflare Turnstile → **esperar passivamente** 5-15s, NUNCA clicar no checkbox. Persistiu >15s → notificar usuário p/ resolução manual única.
4. **Nunca**: headless; múltiplas tabs do mesmo domínio; teleporte de mouse.

## Recording-first (evidência por padrão)

Toda execução de tarefa grava:
```python
start_recording(name="<task>-<timestamp>", title="<objetivo>")
# ... loop ...
stop_recording()
# → ~/.config/browser-harness/agent-workspace/recordings/<name>/
#   NNNN.jpg + events.jsonl (URLs, cliques, latências) + meta.json
# Pós: browser-harness video init <dir>   → summary + video.html (replay)
#       browser-harness video export <dir> --reviewed → MP4
```
- Frames CDP JPEG (leve), replay interativo em `video.html` (play/pause/velocidade/scrubber).
- Auditoria: events.jsonl é a fonte de verdade do que aconteceu.
- Cap ~10min/tarefa; exportar MP4 só para demonstração.

## Model routing (decisão por orçamento)

|Tier| Motor                                                                         | Latência/decisão | Custo           |
|---|--------------------------------------------------------------------------------|------------------|-----------------|
| 1 | TypeSafe JEV API (`TYPESAFE_API_KEY`)                                          | ~1-3s            | $0.042/1M input |
| 2 | opencode CLI free (mimo/big-pickle/deepseek/nemotron/beam/space-bunny `-free`) | 25-55s           | $0              |
| 3 | Modelo caro (fallback, só se 1+2 falharem)                                     | varia            | $$              |

Regras: 
- Tarefas de leitura (KPI, título, snippet) → tier 2 basta. 
- Fluxos multi-step em produção → tier 1. 
- Se o modelo errar o JSON 2x, re-prompt com "ONLY the JSON object"; 3x → descer de tier.

**Opencode CLI pitfall**: `opencode run --model X "message" --file prompt.txt` — a mensagem vem ANTES de `--file` (yargs array), senão "You must provide a message or a command".

## Guardrails de segurança

- Nunca submeter pagamentos/transações irreversíveis sem review humano.
- Nunca digitar credenciais em páginas não-confiadas; desafios de autenticação → usuário.
- 1 aba ativa por domínio; não abrir paralelo.
- Dados sensíveis vistos no snapshot não viram logs externos.

## Limitações conhecidas (herdadas do MVP jev + nossas)

- Walker cobre HTML/ARIA comum + shadow DOM aberto; frames aninhados, canvas e widgets de teclado arbitrários ficam fora do loop automático (JS direto caso a caso).
- aria-labels dinâmicos (Google Flights muda "Where from?" → "Where else?") exigem near-match.
- Sites Enterprise-bot-walls podem exigir resolução manual única (o resto da sessão fica confiável).

## Estrutura da skill

- `scripts/snapshot.js` — snapshot atômico indexado com estado explícito (usar via `js()`)
- `scripts/agent_loop.py` — loop completo (snapshot→decide→exec→verify) com opencode CLI/TypeSafe
- `scripts/verifier.py` — verificadores comuns (url_contains, text_contains, field_value, kpi_value)
- `references/eval-results.md` — evidência da avaliação (por que cada regra existe)
- `references/jev-patterns.md` — padrões herdados do jev-ultrafast/jev-browser-use com fonte
- `templates/task-log.json` — schema de log por tentativa (métricas comparáveis)
