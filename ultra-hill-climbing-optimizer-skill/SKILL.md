---
name: ultra-hill-climbing-optimizer-skill
description: "Planejar e comparar otimizações mensuráveis com baseline, uma mudança por experimento, controles intercalados e registro de evidências. Usar para reduzir latência/custo, aumentar throughput ou avaliar uma mudança. Não usar para correção simples, decisões de design sem métrica ou promoção automática de configuração."
license: MIT
---

# Hill-climbing com evidências

Otimizar dentro do escopo autorizado, preservando correção e qualidade. Um sinal
estatístico não substitui aceitação funcional nem autoriza implantação.

## Procedimento

1. Registrar em `PLAN.md` o objetivo, unidade, direção da métrica, tarefa/dataset,
   restrições de custo/recursos e critérios de qualidade. Identificar versões,
   hardware/serviço, carga concorrente, cache e configuração de referência.
   Preferir ferramentas nativas existentes. Não mudar modelo/provedor/orçamento
   nem remover etapas da baseline para fabricar vantagem.
2. Medir a referência e estimar um limite quando houver fundamento. Bytes por
   unidade divididos por bytes/s são um **piso de tempo**; banda dividida por
   bytes/unidade é um teto de throughput. FLOPs/unidade divididos por FLOPs/s
   também dão tempo. Custo mínimo depende do preço e trabalho inevitável.
   Não usar uma fração universal do pico. Se o limite for desconhecido, registrar
   a lacuna, sem inventar percentual de proximidade nem bloquear toda pesquisa.
3. Alterar uma variável por experimento a partir do melhor estado já qualificado.
   Guardar versões/configurações e explicar o motivo de retestar algo rejeitado.
4. Intercalar controle A, candidato B, controle A, repetindo blocos comparáveis.
   Comparar B com **ambos os controles vizinhos**, não apenas agregados distantes.
   Definir aquecimento e tratamento de falhas antes de ver resultados. Registrar
   cold/warm separadamente; não descartar seletivamente uma tentativa ruim.
5. Preservar resultados, falhas e controles no ledger. Um `keep` exploratório
   significa candidato para confirmação, não configuração promovida.
6. Qualificar em execução independente, com tarefa e condições preservadas,
   verificação funcional e guardrails aprovados. Medir custo/tempo total,
   tentativas, intervenções e consumo por papel quando aplicável. Para modelos
   gratuitos, tokens são telemetria, não teto artificial de admissão.
7. Reportar o que foi implementado, medido e não verificado, restaurando somente
   alterações de ambiente feitas por esta tarefa. Publicar/adotar apenas dentro
   da autorização vigente. Não prometer ganho com base nos testes do helper.

## Helper opcional e limitado

Requer Python 3.10+; só biblioteca padrão. Não instala dependências ou chama um
LLM por conta própria. Executa **comandos shell fornecidos pelo operador**, com
os privilégios do processo: inspecionar os comandos, seus efeitos e custos antes.
Não incluir credenciais no comando, porque ele é registrado no recibo.

```text
python scripts/hill_climb.py --baseline "python bench.py --config base" --candidate "python bench.py --config candidate" --lower-is-better --samples 6 --rounds 3 --timeout 60 --ledger ledger.jsonl --result candidate-result.json
```

Executar a partir do diretório de trabalho do benchmark, usando o caminho real
do helper. Cada comando retorna um único número na última linha não vazia.
Somente escalares finitos **estritamente positivos**, com unidade, trabalho e
qualidade equivalentes. Valores zero/negativos, acurácia com zero ou comparações
por contagens/binômios requerem avaliação apropriada de diferenças/proporções,
não ajuste artificial com epsilon para satisfazer razões.

- Coleta no mínimo 6 observações por grupo e 3 blocos A/B/A; cada observação é
  uma execução do comando. Timeout é por comando, não prazo global da tarefa.
- Mantém os blocos brutos e calcula a razão B/controle mais difícil de superar.
  `keep` exige vantagem estrita contra ambos vizinhos em **todos os blocos** e
  intervalo bootstrap favorável. `reject` significa ganho não demonstrado por
  esse critério; intervalo cruzando 1 não prova equivalência nem ausência de ganho.
- Reamostra razões de blocos completos para um intervalo percentil aproximado de
  95%, não trata observações internas como repetições independentes. Poucos blocos,
  autocorrelação, ordem fixa A/B/A e seleção repetida limitam a inferência. Coletar
  mais blocos independentes e confirmar candidatos em dados novos; não é teste
  confirmatório com cobertura garantida nem correção para múltiplas comparações.
- Falha/timeout/saída inválida invalida o experimento (`void`, exit 3); erro de
  argumentos sai com 2; comparação concluída sai com 0, mesmo em `reject`.
- Ledger append-only recebe um registro por experimento. `--result` é opcional,
  exige caminho novo e não sobrescreve. Registra comandos, cwd, parâmetros,
  blocos e tempo. Nunca aplica configuração nem grava `best-config.json`.
- Não monitora hardware, cache, qualidade, quotas, custo ou ambiente. Não impõe
  lock entre processos nem guardrails de métricas secundárias. O operador deve
  serializar o recurso e conferir esses critérios; sem evidência, não qualificar.

## Referências

- [Metodologia](references/methodology.md): desenho, ruído e limites estatísticos.
- [Plano e ledger](references/ledger-template.md): registro e qualificação.
- Testes offline: `python scripts/test_hill_climb.py`, a partir desta skill.

## Proveniência

Método inspirado em [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill),
revisão `fda968e7fc1996aa23c67139c755fe541c9d4be0`, consultada em 29/11/2026.
Licença MIT e aviso original preservados em [LICENSE](LICENSE). A adaptação
separa metodologia geral de detalhes de inferência; o helper foi implementado
localmente, sem incorporar código executável upstream. Popularidade não é
critério de aceitação. Atribuição detalhada em `THIRD_PARTY_NOTICES.md` do repositório.
