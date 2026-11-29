# Metodologia de medição (genérica)

A maioria dos "ganhos" e "regressões" em otimização é **erro de medição**.
Cada item abaixo já mudou uma conclusão em algum projeto.

## Contagem

- **Conte a unidade certa.** Tokens com o tokenizer/usage stats, não chunks de
  stream; palavras com o tokenizer, não "palavras aleatórias"; requests com
  log de acesso, não com contagem de tentativas.
- **Dimensione entradas com o recurso real.** "Documentos de 32K palavras"
  viraram 58K tokens reais — e o teto estava errado desde o começo.
- **Monte a entrada antes de ligar o cronômetro.** E torne-a única por run
  (prefixo aleatório) para que cache não mascare o resultado — a menos que
  cache-hit seja exatamente o que você quer medir.
- **Cold vs warm são métricas diferentes.** Reporte as duas. Nunca publique
  warm como cold.
- **Concorrência (cN):** some as unidades concluídas nas N streams e divida pelo
  tempo de parede (do primeiro início ao último fim). Somar por stream
  superestima quando as streams não se sobrepõem. Confirme que N realmente
  rodaram juntas.

## Ruído

- Espere **±5–10%** de variação run-a-run. Fontes comuns:
  - temperatura e clock (thermal throttling);
  - fonte de energia (bateria/perfil balanceado roda 8–10% mais lento);
  - carga de CPU de fundo (um job leve derrubou throughput 30%);
  - conteúdo da entrada (aceitação/variação depende do tipo de texto);
  - estado de cache (JIT, page cache, cache de prompt).
- **≥6 amostras** por run e use a **mediana**.
- **Painel fixo e semeado.** Prompts aleatórios mudaram a métrica de 2,4 para
  3,7 e transformaram a comparação em ruído puro.
- **Intercale: controle, candidato, controle.** Compare o candidato só com os
  vizinhos. Deriva ao longo de uma hora pode exceder o efeito medido (o mesmo
  config deu 53,8 e depois 49,5).
- **Compare versões/engines no mesmo dia, na mesma máquina, em sequência.**
  Aceite "B é melhor" só se o **bootstrap 95% CI** da razão
  median(B)/median(A) estiver **acima de 1.0** (ou abaixo, se o objetivo é
  reduzir).
- **Descarte o primeiro run** e o primeiro boot após cache miss (36 vs 90 em
  um boot).
- Microbenchmarks precisam de timing intercalado min-de-N; ramp-up de clock
  fez um kernel parecer 2,5× mais lento do que era.

## Sanidade da saída

Antes de comemorar, descarte:

- **loop de saída** (shingles repetidos, lista numerada infinita);
- **requests que falharam** silenciosamente e não contaram;
- **recurso ocioso** (GPU/CPU < 60% de uso na janela) — o "ganho" pode ser
  menos trabalho feito;
- **trabalho pulado** (etapa removida, cache que não deveria existir);
- **medição dentro da janela errada** (ex.: prefill contado como decode).

Um "recorde" de throughput era um modelo emitindo lista numerada em loop.

## Memória

- Em memória unificada (Apple, iGPU, GB10/Spark), alocações de GPU **não**
  aparecem na contagem de cgroup. Um delta de `MemAvailable` mostrou 14 GiB
  onde o footprint real era 29,4 GiB.
- Some residência do driver + anon do cgroup.
- Amostre o pico a cada 1–5 s e **mate o run no teto**.

## Perfil

- Faça perfil com graphs desligados para o detalhe por kernel, mas lembre que
  graphs mudam o overhead de launch — cronometre o replay para o tempo real.
- Quebre o prefill por estágio antes de escolher a próxima alavanca.
- Builds de debug que removem trabalho (ex.: pular dequantização) mudam geração
  de código e **não** são limite inferior válido.
- Quando um kernel estiver "no limite", leia o ISA/assembly: spills, regiões de
  registrador e caudas serializadas se escondem lá.

## Regra de ouro

**Resultado bom demais é erro de medição até prova em contrário.**
Repita o ganho. Se ele encolher na repetição, era ruído.