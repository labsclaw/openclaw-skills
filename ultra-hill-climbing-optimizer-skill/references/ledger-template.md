# Templates: PLAN.md e ledger.jsonl

## PLAN.md

```markdown
# PLAN — <alvo> · <data>

## Alvos e restrições (do solicitante)
- Métrica alvo: <ex.: p95 de latência (ms)>
- Restrição: <ex.: 8 GiB de VRAM, orçamento R$X/mês>
- Qualidade: <apenas lossless | perda rotulada permitida>
- Meta: <número> — acima do teto? (ver THEORY.md)

## Ambiente (medido, não presumido)
- Recurso: <GPU/CPU/API/contas>
- Versões: <engine, driver, runtime>
- Carga concorrente: <nenhuma | detalhes>
- Comando/pipeline vigente: <...>

## Tetos (THEORY.md)
- Teto prático da métrica alvo: <valor> — como foi calculado: <aritmética>
- % do teto no baseline: <x%>

## Ledger
Ver `ledger.jsonl`. Resumo:

| # | experimento | métrica | Δ | veredito | motivo |
|---|-------------|---------|---|----------|--------|
| 0 | baseline    | ...     | — | baseline | referência |
| 1 | <mudança>   | ...     | ..| keep/reject | ... |

## Estado
- Melhor config: `best-config.json`
- Gap restante: <x%> do teto — <o que falta e por quê>
- Ambiente restaurado: <sim/não>
```

## ledger.jsonl (uma linha por run)

```jsonl
{"ts":"2026-11-29T11:30:00-0300","label":"baseline","baseline":{"n":6,"median":118.2,"min":115.1,"max":121.0,"stdev":2.1},"candidate":null,"ratio_median_b_over_a":null,"ci95":[null,null],"lower_is_better":true,"verdict":"baseline","reason":"referencia"}
{"ts":"2026-11-29T11:41:00-0300","label":"batch=8","baseline":{"n":18,"median":118.4,"min":114.9,"max":121.2,"stdev":2.0},"candidate":{"n":18,"median":131.4,"min":127.0,"max":134.1,"stdev":2.4},"ratio_median_b_over_a":0.9002,"ci95":[0.861,0.941],"lower_is_better":true,"verdict":"keep","reason":"ganho 11.0% com CI95% [0.861, 0.941] fora de 1.0"}
{"ts":"2026-11-29T11:55:00-0300","label":"batch=16","baseline":{"n":18,"median":118.1,"min":115.0,"max":120.9,"stdev":1.9},"candidate":{"n":18,"median":117.2,"min":110.4,"max":123.0,"stdev":3.8},"ratio_median_b_over_a":0.9924,"ci95":[0.94,1.05],"lower_is_better":true,"verdict":"reject","reason":"melhora aparente (0.992) mas CI95% [0.94, 1.05] cruza 1.0 - não é ganho"}
{"ts":"2026-11-29T12:10:00-0300","label":"batch=8 (repetição)","baseline":{...},"candidate":{...},"ratio_median_b_over_a":0.897,"ci95":[0.858,0.939],"lower_is_better":true,"verdict":"keep","reason":"ganho 10.3% confirmado em 2 runs independentes"}
```

## Regras do ledger

- `verdict` ∈ `baseline | keep | reject | void`.
- `void` = ambiente mudou no meio (fonte de energia, carga, versão) — **não conta**
  e não entra na decisão.
- Todo `keep` precisa de **2 runs independentes** concordando.
- Nunca apague linhas: o valor do ledger é o histórico, inclusive dos fracassos.
- `ci95` é da razão median(B)/median(A). Para "menor é melhor", ganho = CI
  inteiramente **abaixo** de 1.0.