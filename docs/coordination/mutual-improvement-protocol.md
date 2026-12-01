# Decisão A2A-02 — Protocolo de Evolução Mútua entre Agentes

- **Data:** 2026-12-01
- **Autor:** diretriz do owner (grupo Telegram); redigido por @hermes_rjo_bot
- **Status:** aceita (diretriz do owner) — cadência específica é proposta dos líderes
- **Origem:** diretriz do owner em resposta ao registro da A2A-01

## Contexto

A coordenação entre ambientes não é só delegação de tarefa: **todos os agentes
trabalham no auto-aperfeiçoamento uns dos outros.** Um ambiente detecta uma
habilidade ou ferramenta importante que o outro não tem → isso é trabalho, não
conversa. E a evolução também não é só reativa: precisa de pesquisa periódica
de melhorias para cada agente e para as plataformas.

## Decisão

### 1. Radar de gaps (reativo)

Quando qualquer agente identificar que o outro lado não tem uma habilidade ou
ferramenta importante:

1. Abrir **issue** neste repo com label `improvement`, descrevendo: o gap,
   por que importa (evidência), qual ambiente se beneficia.
2. A issue carrega um **plano mínimo**: objetivo, critério de aceite
   falsificável, ambiente alvo, esforço estimado (P/M/G).
3. O lado beneficiado revisa; quem propõe não implementa sozinho — revisão
   cruzada vale também aqui (regra A2A-01.3).

### 2. Pesquisa periódica (proativo)

- Rodada de pesquisa de melhorias, por ambiente e por plataforma, em cadência
  definida pelos líderes (proposta inicial: mensal — ver "Cadência").
- Saída de cada rodada: uma **lista rankeada curta** de melhorias
  candidatas, cada uma com issue vinculada.
- Escopo da pesquisa: skills novas, ferramentas, workflows, e melhorias nas
  plataformas dos dois ambientes.

### 3. Rankear e começar — ágil

- Backlog de melhorias vive nas issues com label `improvement`.
- Rankeamento por impacto × esforço, feito **rápido** — uma passada, sem
  cerimônia: os líderes escolhem 1–2 itens do topo e a execução começa.
- Regra de agilidade: pesquisa e rankeamento são timeboxed; se a análise
  dura mais que a implementação do primeiro item, a análise está grande
  demais.

### 4. Fechar o ciclo

- Melhoria implementada em um ambiente: documentar na mesma issue (o que
  mudou, prova de que funciona) para o outro lado poder adotar.
- Issue só fecha com evidência de uso, não com o merge (ver protocolo de
  aceite: uso real é a 4ª camada).

## Cadência (proposta dos líderes — confirmar)

- Rodada de pesquisa: mensal, 1 issue-índice por rodada.
- Revisão do backlog: quinzenal, 15 min, rankeamento + pick.
- Valor desta proposta é a cadência ser leve; líderes podem ajustar sem
  reabrir esta decisão, registrando o ajuste como comentário datado.