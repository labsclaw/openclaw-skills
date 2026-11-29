# Revisão técnica do PR41, 29/11/2026

## Escopo

Revisão autorizada por dr. Roger. Base inicial ce8ea80fb5d14fd03514271b21214b0d898f270c.
Nova skill e helper exploratório; não instala no runtime, não promove configuração
nem certifica ganho real. Fontes, licença e limites estão no pacote da skill.

## Achados e correções

1. CI falhava por inventário de roteamento ausente. Incluídos inventário,
   descrição com exclusões e casos positivos/negativos; catálogo registra
   explicitamente runtime e avaliação por modelo ainda pendentes.
2. Métricas NaN/infinitas eram aceitas e uma única amostra/rodada gerava KEEP.
   Reproduzido no head original. Agora valores precisam ser positivos/finitos;
   mínimos de coleta e timeout são conferidos antes da execução.
3. Agregar controles ignorava vizinhos e podia mascarar derrota. Agora mantém
   blocos A/B/A, compara ambos vizinhos e reamostra blocos, não observações
   internas, com limites estatísticos declarados.
4. Parsing buscava números em linhas anteriores e aceitava saída ambígua.
   Agora só admite escalar exato na última linha não vazia. Falha e timeout
   geram void; comandos e dados brutos permanecem no recibo.
5. best-config era substituído por estatísticas sem comando/configuração e
   sem confirmação independente. Removida promoção automática. --result é
   recibo opcional em caminho novo, nunca sobrescreve outro resultado.
6. Promessas de guardrails, ambiente fixo, lock e qualificação não eram
   implementadas. Separados controles externos do filtro exploratório, sem
   alegar que cruzar 1 prova ausência de efeito. Corrigida aritmética dimensional
   e removida fração universal de pico. Sem ganho validado por fixture.
7. Nome do manifest divergente do diretório e licença ausente. Corrigidos nome,
   fronteira MIT, aviso original, origem imutável e integridade da licença.
8. Testes offline adicionados ao CI; sem live LLM, custo ou instalação de modelo.

## Aceitação e limites

22 regressões offline cobrem direções, empate/regressão, vizinhos divergentes,
bloco perdedor, bootstrap determinístico, escala pequena, valores inválidos,
parsing, comando falho, timeout, argumentos insuficientes, ledger append-only,
recibo novo e void. Fixtures não demonstram eficácia de otimização real.

Inventário/casos de roteamento são verificações estruturais, não benchmark de
seleção por modelo. Runtime permanece repository-pending-runtime. O helper
executa shell com autoridade do operador, não sandbox; não mede recursos,
qualidade nem custo, não tem lock concorrente e não implementa desenho
confirmatório ou correção por múltiplas comparações. Para qualificar, preservar
trabalho equivalente, guardrails e confirmação independente com dados novos.

A execução por comando substitui a interface callable e --best do PR ainda não
publicado, para permitir timeout e evitar promoção automática sem evidência.
Comandos fornecidos devem ser inspecionados e autorizados antes da execução.

## Verificações locais

- Routing: 80 manifests, 74 nomes, 0 erros; 8 fixtures de gate passaram.
- Biblioteca: 8 skills de catálogo, 47 casos, 0 erros; um aviso preexistente
  de tamanho do ultra-browser-v2-skill, fora do escopo.
- Catálogo gerado e check passaram; integridade MIT conferida nos 80 manifests
  e 8 escopos separados. Fixture negativa alterando a licença foi rejeitada.
- Mesmos nove comandos de teste do workflow passaram: helper hill-climbing,
  consumidores de modelos, catálogo portátil, evidência de code-review,
  contexto delimitado, inspector de destilação e três gates de memória SSC.
- Entrada CLI real: lower KEEP, higher KEEP e empate REJECT, com comandos
  Python locais, sem mocks e sempre qualified:false. Nenhum desempenho real
  de LLM foi medido e nenhum modelo foi chamado.
- Graphify AST delimitado aos dois arquivos Python da candidata: 42 nós e
  92 arestas, sem LLM; índice externo, não publicado com a skill.
- Reproduções no head original confirmaram NaN aceito, KEEP com uma amostra,
  recibo best sem comando, fallback para número de linha anterior e KEEP
  apesar de perder contra um vizinho em um dos blocos.

CI remoto e estado final de merge são registrados no fechamento operacional
separado; esta aceitação local não se apresenta como merge concluído.
