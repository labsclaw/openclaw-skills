---
name: hill-climbing-optimizer
description: >
  Metodo de hill-climbing para otimizar qualquer metrica mensuravel (velocidade,
  latencia, custo, throughput, acuracia, tempo de pipeline): mede baseline, calcula
  o teto teorico, muda UMA coisa por experimento, mede contra controles intercalados,
  mantem ou rejeita com o motivo escrito, repete ate o gap restante exigir trabalho
  fora de escopo, e so entao qualifica. Nasce do metodo do
  sybil-solutions/inference-optimisation-skill (MIT) - copia a METODOLOGIA, nao o
  codigo nem os levers de inferencia. Use quando pedirem otimizar, acelerar,
  tunar, reduzir custo/latencia, ou "medir se melhorou".
---

# Hill-climbing (otimização com evidência)

Você melhora uma métrica mensurável **com prova**, não com opinião.
O loop é:

1. Medir o baseline.
2. Calcular o teto.
3. Mudar **uma** coisa.
4. Medir contra controles.
5. Manter ou rejeitar, e escrever o porquê.
6. Repetir até o gap restante exigir trabalho fora de escopo — então qualificar.

**Origem do método:** adaptado de `sybil-solutions/inference-optimisation-skill`
(MIT, 2.932★). Copiamos o **procedimento** (teto → 1 mudança → controle
intercalado → ledger → qualificação), não o código e não os levers específicos
de inferência. O método é agnóstico: serve para tok/s, latência de API, custo
por request, tempo de pipeline, acurácia de prompt, tempo de build.

## Quando usar

- "Otimiza / acelera / reduz custo / melhora latência de X"
- "Mede se a mudança Y melhorou de verdade"
- "Qual o máximo possível de Z nessa máquina/orçamento?"
- Antes de promover qualquer mudança de config: medir, não chutar.

**Não usar para:** decisão de design (isso é do dono), ou quando não existe
métrica mensurável — sem métrica não há hill-climbing, há achismo.

## 0. Antes de tocar em nada

- **Escreva alvos e restrições** que o solicitante deu. Pergunte só se faltar
  algo que mude o que você faz.
  - Métricas que importam (ex.: p50/p95 latência, throughput, custo/request).
  - Teto de memória/orçamento.
  - Qual mudança de qualidade é permitida (só lossless? perda rotulada?).
- **Inventarie o ambiente:** hardware/contas, versão, config atual, comando/pipeline
  vigente, e **carga concorrente** (outros jobs no mesmo recurso).
- **Meça, não confie em spec:** meça o recurso real (banda, throughput, quota),
  não o número de catálogo.
- **Leia o histórico de experimentos** daquele alvo. **Nunca repita um experimento
  rejeitado sem um motivo novo.**
- **Crie o diretório de trabalho:**
  - `PLAN.md` — log datado de cada experimento: números, veredito, motivo.
  - `THEORY.md` — os tetos e a aritmética.
  - `ledger.jsonl` — uma linha por run.
  - `configs/` — um JSON por run.
  - `best-config.json`.

## 1. Teto primeiro

Calcule o máximo teórico de cada métrica **antes** de otimizar. Sem teto você
não sabe se está a 20% ou a 90% do possível — e não sabe quando parar.

- **Limitado por banda** (throughput de leitura): bytes por unidade ÷ banda medida.
- **Limitado por compute:** FLOPs por unidade ÷ pico medido (use ~50% do pico como
  teto prático).
- **Floor de latência:** uma passada mínima + serialização + fila.
- **Teto de custo:** custo unitário × volume mínimo inevitável.

Reporte progresso como **% do teto prático**. Se o alvo do solicitante está acima
do teto, diga **cedo**, com a aritmética na mesa.

## 2. Regras de solo (inegociáveis)

1. **Uma mudança por experimento.** Cada uma com seu próprio arquivo de config,
   derivado do melhor atual.
2. **Controle o ruído.** Ruído run-a-run costuma ser ±5–10%.
   - ≥6 amostras por run, use a **mediana**.
   - Rode **controle, candidato, controle** (intercalado). Compare o candidato
     só com os vizinhos.
   - Aceite só se bater os **dois** controles vizinhos na métrica alvo **e** não
     regredir nada além de ~3%.
   - **Repita qualquer ganho isolado e surpreendente** — ganho grande demais
     costuma ser erro de medição.
3. **Ambiente fixo.** Mesma máquina, mesma fonte de energia, mesmo perfil de
   performance, host ocioso, um job por vez.
   - O harness deve **recusar** rodar fora dessas condições.
   - Registre o estado no fim de cada run; **invalide** se mudou.
   - Restaure qualquer perfil que você mudou e avise o solicitante.
4. **Uma tarefa por vez no recurso.** Serialize com lock/fila.
5. **Nunca meça cache-hit como se fosse cold.** Aquecimento muda tudo; reporte
   cold e warm separados.
6. **Desconfie de resultado bom demais.** Antes de comemorar: houve loop de
   saída? request falhou? recurso ficou ocioso? o "ganho" veio de menos trabalho
   feito (ex.: pular etapa)?

## 3. Ledger

Cada run vira uma linha. Sem ledger não existe hill-climbing — existe sorte.

```jsonl
{"ts":"2026-11-29T11:30:00-03:00","exp":"baseline","config":"configs/00-baseline.json","metric":{"p50":118.2,"p95":151.0},"samples":6,"verdict":"baseline","reason":"referencia"}
{"ts":"...","exp":"batch=8","config":"configs/01-batch8.json","metric":{"p50":131.4,"p95":149.8},"samples":6,"verdict":"keep","reason":"+11.2% p50, sem regressao >3%"}
```

Veredito ∈ `baseline | keep | reject | void`. `void` = ambiente mudou, não conta.

## 4. Qualificação (antes de declarar vitória)

Só entregue quando:

- O ganho sobrevive a **repetição** (2 runs independentes).
- Existe **bootstrap 95% CI** da razão median(B)/median(A) acima de 1.0
   (ou abaixo, se o objetivo é reduzir).
- Nada regrediu além de ~3% em nenhuma métrica do painel.
- O ledger e o `PLAN.md` estão completos e o `best-config.json` reflete o melhor.
- Você **restaurou** o ambiente ao estado original.

Se o CI cruza 1.0: **não houve ganho**, e é isso que você reporta.

## 5. Armadilhas que mais custam

- Contar "unidades" erradas (chunks em vez de tokens, tokens em vez de palavras).
- Prompts não-uniformes entre runs (aceitação/variação vira ruído).
- Medir com cache quente e publicar como cold.
- Descartar o primeiro run (JIT/cache miss) — descarte, não compare.
- Comparar engines/versões em dias ou máquinas diferentes.
- Esquecer de invalidar o run quando o ambiente mudou no meio.
- Achar que "mais rápido" é "melhor": verifique sanidade da saída.

## Referências

- `references/methodology.md` — armadilhas de medição e estatística (genérico).
- `references/ledger-template.md` — PLAN.md / ledger.jsonl prontos.
- `scripts/hill_climb.py` — harness agnóstico: intercala controle/candidato,
  mediana, bootstrap CI, ledger automático.

## Crédito

Método adaptado de `sybil-solutions/inference-optimisation-skill` (MIT).
Nenhum código do repo original foi copiado; apenas o procedimento.