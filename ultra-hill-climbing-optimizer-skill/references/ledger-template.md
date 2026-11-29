# Plano, recibos e qualificação

## PLAN.md

```markdown
# Plano de otimização, alvo e data
- Pedido e escopo autorizado:
- Métrica, unidade e direção:
- Entrada/dataset e verificador de correção:
- Modelo/provedor/harness, quando pertinente, iguais no par:
- Referência qualificada, revisão e configuração:
- Mudança única do candidato e sua revisão/configuração:
- Ambiente, carga concorrente e responsável pela serialização:
- Política cold/warm, falhas e aquecimento pré-definida:
- Recursos/orçamento autorizados e guardrails de qualidade:
- Limite teórico/prático com unidade e fonte, ou desconhecido:
- Quantidade de blocos, amostras, timeout por comando e prazo operacional:
- Confirmação independente e dados reservados:
- Evidências, limitações, decisão e recuperação:
```

## Ledger do helper

Uma linha JSON por experimento A/B/A completo ou invalidado, não uma linha por
amostra. Cada entrada contém `id`, `ts`, `label`, `commands`, `cwd`, `samples`,
`rounds`, `timeout_seconds`, `lower_is_better`, `blocks`, `elapsed_seconds`,
`verdict`, `reason` e `qualified:false`. Comparações completas incluem
`ratio_median_b_over_neighbor`, `block_ratios` e `ci95_exploratory`.
O array de blocos guarda `before`, `candidate` e `after`, com as observações
originais. Um `void` pode conter blocos incompletos e não fornece estimativa final.

Não apagar linhas antigas nem registrar credenciais nos comandos. Um processo
por ledger/recurso, sob coordenação externa. `--result` gera cópia individual
em caminho novo. Não reutilizar nem sobrescrever recibos de outro experimento.

## Decisão externa de qualificação

```json
{"experimentId":"id-do-recibo","candidateConfig":"config-candidata-versionada","functionalEvidence":"referencia-recuperavel","guardrailsEvidence":"referencia-recuperavel","independentConfirmation":"id-novo-experimento","decision":"pending","reason":"ainda nao qualificado"}
```

`keep` no helper é apenas sinal exploratório; `reject` não demonstra equivalência;
`void` não conta como comparação válida. Qualificação e atualização do melhor
estado dependem das evidências funcionais, guardrails e confirmação independente.
Registrar a configuração vencedora explicitamente e não comparar candidatos
novos com uma baseline antiga após promover outro melhor estado.
