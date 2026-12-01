---
name: ultra-peer-agent-bridge-skill
description: "Tunar, diagnosticar e auditar um agente par hospedado em outra máquina: allowlists do gateway de mensageria, visibilidade de grupo no Telegram e entrega bot-a-bot, cadeia de fallback de modelos, arquivos de identidade, autonomia e observabilidade. Usar ao reparar a configuração de outro agente a partir de ambiente remoto, aplicar um checklist de tuning item por item ou coordenar dois agentes por um canal agente-a-agente. Não usar para editar a configuração local deste agente, responder no chat comum ou executar as ferramentas do próprio par neste host."
license: Apache-2.0
---

# Peer Agent Bridge — tuning e QA de agente remoto

Diagnosticar e reparar um agente que roda em **outra** máquina, sem acesso direto ao
host dele. O valor está em separar o que é **portão de acesso** do que é
**comportamento do modelo**: a maior parte dos "ele não responde" é allowlist,
privacy mode ou entrega entre bots — não é o modelo.

Nunca aplicar uma mudança de configuração no par sem antes provar, com evidência
do log dele, que a causa está naquele portão. Silêncio de agente é portão até prova
em contrário.

## Escopo e limites

- **Faz:** revisar config do gateway de mensageria, roteamento de grupo, allowlists,
  cadeia de fallback, arquivos de identidade, autonomia e observabilidade do par;
  produzir um checklist de aceite verificável; entregar os achados como patch.
- **Não faz:** editar a config deste host; publicar no repositório do par; rodar as
  ferramentas/automações do dono; substituir decisão de dono sobre token/credencial.
- Todo segredo do par é do dono dele. Nunca pedir nem transportar chave pelo canal.

## Modelo mental — três planos

Separe sempre, na ordem em que falham:

1. **Transporte** — a mensagem chega ao agente? (privacy mode, entrega bot-a-bot,
   cold boot, menção obrigatória)
2. **Acesso** — quem pode invocar, e com que poder? (allowlists de usuário, de grupo
   e de chat; separação admin vs usuário; pairing)
3. **Comportamento** — o que ele faz depois de autorizado? (modelo e fallback,
   identidade, skills, autonomia, observabilidade)

Um problema só muda de plano quando o plano anterior está provado com evidência.

## Procedimento

1. **Diagnóstico primeiro (sem mexer em nada).** Coletar versão, estado do gateway,
   modelo ativo e o log do gateway do par. Procurar o sinal de rejeição (mensagem
   entregue e recusada) e anotar. Guardar a saída — metade dos sintomas nasce aqui.
2. **Endereçamento em grupo.** Com mais de um bot na sala, menção escrita por outro
   **bot** não é gatilho confiável: endereçar por comando dirigido ao par ou por
   resposta direta à mensagem dele. Para o par ver a conversa comum, ele precisa ser
   admin do grupo ou ter privacy mode desligado; e o modo de comunicação entre bots
   é camada **separada** do privacy mode.
3. **Acesso.** Três escopos que não se misturam: usuário, usuário-em-grupo e chat de
   grupo. ID de chat de grupo é negativo; ID de usuário nunca é. Não abrir exceção
   global em bot com acesso a terminal. Preferir pairing para convidado. Separar
   comandos de admin dos de usuário comum e conferir o tier efetivo no chat.
4. **Modelo e custo.** Garantir cadeia de fallback (um agente sem fallback morre em
   indisponibilidade e o dono acha que "bugou"). Definir slots auxiliares (título,
   visão, compressão, aprovação) quando o principal é caro. Rotacionar credenciais
   em vez de morrer na cota da primeira chave.
5. **Identidade.** O que separa "responde" de "performa": arquivo de alma (postura),
   arquivo do dono (idioma, tom, o que detesta — obrigatório forçar o idioma dele),
   notas do agente (host, caminhos, quirks — manter abaixo do teto de memória),
   skills para o que ele deve saber fazer, e regras de escopo ("ambiguidade →
   perguntar antes"; "ação de risco → analisar antes").
6. **Autonomia e observabilidade.** Rotinas agendadas e delegação em vez de entupir
   a sessão; backend de terminal definido; trilha de tool calls em log sem poluir o
   chat; rodar o gateway como serviço para voltar após reboot; backup antes de mexer
   em automação.
7. **Aceite.** Só declarar pronto depois de ver o comportamento no chat: resposta em
   DM e em grupo com menção; vê sem menção e não responde; par ignorado quando
   mencionam o outro; não autorizado ignorado; tier certo; responde no idioma do
   dono; tarefa difícil vira ferramenta de verdade; fallback trocado com a chave
   primária fora; memória abaixo do teto; gateway volta após reboot.

## Regras de segurança

- Não abrir acesso global em agente com terminal.
- Não reusar o mesmo token de bot em dois gateways em execução (a plataforma recusa
  polling concorrente).
- Não deixar o modo "ver todos os bots" ligado com outro par na sala — laço infinito.
- Silêncio não é modelo ruim; é portão até o log provar o contrário.

## Entrega ao par (contrato de patch)

Achado que vai para o repositório do par sai como patch por agente-a-agente, com:
`ARQUIVO`, `LINHA`, `ANTES`, `DEPOIS`, `MOTIVO` (evidência, não opinião), `RISCO`,
`ROLLBACK`. Quem abre não faz o merge: o merge é do upstream/dono.

## Referências

- `references/hermes-tuning-2026.md` — checklist de tuning/QA item por item
  (handoff, aplicável no host do dono), com o mapa de sintoma → portão.
