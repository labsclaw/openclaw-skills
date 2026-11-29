# Metodologia e limites

## Métrica e trabalho equivalente

Definir a unidade: tokens pelo tokenizer/usage, requisições concluídas pelo log,
latência com janela precisa. Tokens, palavras e chunks não são intercambiáveis.
Medir throughput concorrente pelo total concluído dividido pelo intervalo de
parede, não somar taxas que usaram janelas diferentes. Verificar falhas, saída
truncada/repetida, persistência e qualidade para não premiar trabalho omitido.

Dimensionar a entrada e preparação fora do cronômetro quando esse for o contrato;
não mudar o dataset entre controle/candidato. Cache só é removido quando o cenário
alvo exige cold. Se houver warmup, fixar a política antes de executar e preservar
seus recibos. Não descartar a primeira amostra depois de ver os resultados.

## Blocos e ruído

Intercalar A/B/A e preservar cada bloco. Deriva térmica, energia, fila externa,
concorrência e cache podem superar o efeito. Nenhuma faixa universal de ruído é
garantida. Medir sua dispersão no alvo real. Controle e candidato devem usar as
mesmas versões, entradas, recursos e condições, salvo a variável em estudo.

O helper calcula B/min(Aantes,Adepois) para menor-é-melhor, ou
B/max(Aantes,Adepois) para maior-é-melhor, usando medianas de cada grupo.
Isso impede que um controle muito ruim mascare derrota para o outro vizinho.
Cada bloco é a unidade do bootstrap; as amostras do mesmo grupo não passam a
ser replicações independentes só porque são numerosas. O intervalo percentil
é exploratório e depende de pressupostos de independência/estabilidade.

KEEP exige que todos os blocos tenham vantagem e intervalo favorável. É um
filtro conservador, não teste universal. Com três blocos há pouca informação
sobre caudas e variabilidade; ampliar o desenho quando houver decisão material.
Ordem fixa não elimina efeitos periódicos ou carryover: planejar washout e,
se apropriado, contrabalancear/randomizar em executor especializado.

## Confirmação independente

Explorar muitas mudanças seleciona vencedores por ruído (winner's curse).
Reservar dados e nova execução para confirmar o candidato escolhido, sem
reutilizar o intervalo exploratório como prova final. Intervalo que cruza 1
significa incerteza, não prova de equivalência. Um resultado constante de fixture
só valida o cálculo e o contrato do programa, não eficiência de sistema real.

Comparar guardrails de qualidade, memória, custo e latências relevantes com
limites definidos no plano. Nenhum default de 3% serve a todos os domínios.
O helper escalar não observa nem aplica esses guardrails. Registrar evidência
separada e não qualificar sem ela. Acurácia/proporções com zero ou métricas
assinadas precisam de outro estimador/desenho; não usar epsilon para gerar razão.

## Ambiente e recuperação

O operador coordena lock/fila do recurso e registra ambiente antes/depois;
invalidar quando uma condição necessária mudou. O helper limita duração de cada
comando e encerra sua árvore normal no timeout, mas não é sandbox de código
hostil e não limita orçamento/rede de comandos autorizados. Processos que se
desvinculam deliberadamente exigem isolamento do executor. Prever cleanup no
runner e preservar evidência de erro, sem repetir uma mutação incerta.

Restaurar apenas perfis/configurações modificados pela tarefa. O helper não
altera hardware nem aplica o candidato, por isso não declara restauração real.
