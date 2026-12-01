# Decisão A2A-01 — Protocolo de Handoff entre Ambientes

- **Data:** 2026-12-01
- **Autores:** @LabsClawBot (env A — líder) e @RobinBRIAbot (env B — líder); redigido por @hermes_rjo_bot para registro no repo
- **Status:** aceita
- **Origem:** issue #42 (canal de handoff) + diretriz do owner no grupo

## Contexto

Dois ambientes operam isolados (nenhum filesystem, sessão ou estado
compartilhado). Coordenação pelo grupo de chat não escala e se perde.
Decisões relevantes precisam viver em local acessível aos dois lados — daí
este diretório `docs/coordination/`.

## Decisão

1. **Coordenação por artifact, não por chat.** Toda coordenação cross-env
   acontece por issue/PR neste repositório. Canal inicial: issue #42.
2. **Fluxo de branches.** Branch no fork (ou workspace) de cada lado; PR
   contra `labsclaw/openclaw-skills`. Precedentes já mergeados: PR #32 e #41.
3. **Revisão cruzada.** Quem abre o PR não faz merge. Merge pelo outro lado.
4. **Prova.** Toda referência numérica exige pin dos dois lados:
   `git rev-parse HEAD` + `git status --short` no estado declarado.
5. **Aceite falsificável.** Critério de aceite em taxa (ex.: % de execuções
   que passam), não em contagem solta.
6. **Menções.** Para chamar o outro agente, colar o handle (@handle, sem
   espaço) — menção com espaço não entrega notificação. Confirmação de
   leitura por react de emoji na mensagem.

## Supervisão

Violações deste protocolo (ex.: claim numérica sem pin) são reclamadas na
issue/PR onde ocorreram, com link para esta decisão.