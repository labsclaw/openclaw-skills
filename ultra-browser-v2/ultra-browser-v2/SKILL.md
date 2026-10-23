---
name: ultra-browser-v2
description: "Visible-browser navigation with indexed action space, explicit element state, free-model decision heads, independent verification, stealth layering, and recording-first evidence. Use for web navigation, form fill, scraping, and anti-bot-sensitive flows."
version: 2.2.0
license: MIT
---

# Ultra Browser v2

Navegação de alta confiabilidade em **browser visível** (Chrome real do usuário via CDP), com gravação de evidência de cada execução, decisões por modelos baratos/free, e verificação independente de resultados.

Síntese validada empiricamente (ver `references/eval-results.md`): browser-harness (CDP+recording) + jev-ultrafast (action space indexado, estado explícito, uma decisão por ciclo) + jev-browser-use (handoff decide/verifica) + stealth-navigator (Chrome real) + stealth-timing (delays humanos) + dom-engine (IDs estáveis).

## Quando usar

| Situação | Modo |
|---|---|
| Navegação/form/scraping padrão | **LOOP** (abaixo) |
| Página com Cloudflare/DataDome | LOOP + **STEALTH** (timing humano; esperar passivo) |
| Sessão logada do usuário (X, Gmail, etc.) | LOOP no Chrome real (perfil herdado) |
| Extração simples de dados | `js()` direto + verifier (sem loop de modelo) |
| Teste de webapp local | Playwright/webapp-testing (determinístico, fora desta skill) |

## Requisitos

- `browser-harness` no PATH (vem no venv Hermes) — `browser-harness --doctor` deve dar `[ok] daemon alive`
- Chrome com remote debugging permitido (uma vez: diálogo "Permitir")
- Para decisões por modelo: `opencode` CLI (free) ou TypeSafe JEV API (pago, ~10-30x mais rápido)

## O Loop v2.2 — dois modos

**BATCH (default recomendado — padrão OpenGCUA code-execution adaptado):**
```
┌─────────────────────────────────────────────────────────────────────┐
│ 1. SNAPSHOT ATÔMICO (tabela indexada + ESTADO EXPLÍCITO + pageText)  │
│ 2. PLANO em UMA request:                                             │
│    - JEV: N pares especulativos op_k/tgt_k (fan-out multi-passo)     │
│    - LLM free: array JSON de ações + asserts terminando em done      │
│ 3. EXECUÇÃO EM LOTE (1 eval JS): type/select/click/assert_text...    │
│    assert falho → para o lote no ponto exato → re-planeja            │
│ 4. VERIFIER independente por código → DONE-VERIFIED-BATCH           │
└─────────────────────────────────────────────────────────────────────┘
Resultado T4: 7 requests (v2.1) → 1 request; minimax free 25s → 4.3s
```

**SINGLE (v2.1, para tarefas não-determinísticas / re-planejamento por observação):**
snapshot → 1 ação JSON → executa → re-snapshot → ... (loop guard + verifier-on-abort).

| Quando usar | Modo |
|---|---|
| Formulários, fluxos determinísticos, extração | **batch** |
| Navegação dinâmica (resultados mudam a cada ação, SPAs, busca com espera) | single |
| Assert falhou no batch | re-planeja automaticamente (próximo ciclo) |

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

| Tier | Motor | Latência/decisão | Custo | Estado (2026-10-22) |
|---|---|---|---|---|
| 1 (default) | **JEV TypeSafe** (`TYPESAFE_API_KEY`) — batch: N heads especulativos/request | ~0.4-0.5s | $0.042/1M input | ✅ |
| 2 | **AMD Radeon** (MiMo-V2.6-Flash 11.2s, DeepSeek-V4/V4.1-Flash 20-32s) — batch T4 1 ciclo | 11-32s | $0 (reporta usage.cost ~$0.0001/tarefa) | ✅ |
| 2 | **kilocode `:free`** (nemotron-3-ultra:free; minimax-m3.1:free ENCERROU Oct 2) | 4-8s | $0 | ✅ (só nemotron) |
| 2 | **openrouter `:free`** (nemotron-3-ultra 1.7s, lightning, laguna-s) | 1-2s | $0 | ✅ (excluído da Fase 8 a pedido) |
| 2 | **NIM nvidia** (glm-5.3 9.4s; deepseek-v4.1 instável; minimax-m3 410 Gone) | 9-85s | $0 | ⚠️ parcial |
| 2 | opencode CLI free | 25-55s | $0 | ❌ key expirada 2026-10-19 |
| 3 | Modelo caro (fallback) | varia | $$ | não necessário até agora |

Regras: `--mode batch` é o default recomendado (padrão OpenGCUA code-execution: plano multi-ação + asserts em 1 request — ver `results/phase7-v22-batch.md`). `--mode single` para navegação dinâmica onde cada ação muda o que vem depois. Free models em batch: se o parse do array falhar 2x, re-prompt "ONLY the JSON array"; 3x → trocar motor. JEV: confidence < ~0.4 no target → re-decisão sem queimar execução.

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
