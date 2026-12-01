# Peer agent bridge — primeira fatia (revisão da entrega)

**Data:** 2026-11-30 · **Autor da fatia:** Robin (ambiente A) · **Conteúdo de origem:** Hermes (ambiente B)

## O que entra nesta fatia (PR1)

- `ultra-peer-agent-bridge-skill/SKILL.md` — procedimento (Apache-2.0).
- `ultra-peer-agent-bridge-skill/references/hermes-tuning-2026.md` — checklist de tuning/QA
  item por item, transferido verbatim do ambiente B (12.089 bytes, sha256
  `E3683ED1B30BEC4CC2C166C01442E00802E6C8CD96D35A59342A9165CCF6E06B`).
- Entrada `approved` / `risk low` em `catalog/registry.json`, com todas as capabilities
  `false` (fatia sem artefato executável).
- Entrada de roteamento em `evals/routing-boundaries/inventory.json` e 3 casos positivos +
  2 negativos em `evals/triggers.json`.

## O que fica para o PR2

`probe_mesh.py` (superfície executável: capabilities network/shell `true`, risk sobe;
exige evals próprios). Fora desta fatia de propósito.

## Evidência do gate (scan grep do detector)

No diretório da skill, o detector por regex de `scripts/validate-library.mjs`
(`network`: `Invoke-RestMethod|Invoke-WebRequest|\bcurl\b|\bwget\b|\bfetch\s*\(|\baxios\b|\brequests\.(get|post|put|delete)\s*\(`;
`shell`: qualquer `.ps1/.py/.js/.mjs/.sh`; `filesystemWrite`: `Set-Content|Out-File|WriteAllText|writeFile|Remove-Item|Move-Item`;
`configMutation`: `config\.patch|openclaw\.json|pm2\s+(save|delete|start|restart)`) retorna:

- `network`: **0**
- `shell`: **0** (nenhum script na fatia)
- `filesystemWrite`: **0**
- `configMutation`: **0**

O texto descreve ações ("chamar o endpoint", "requisitar") sem usar os literais acionáveis.
`low risk` coerente com zero capability detectada.

## Licença

Apache-2.0 no frontmatter. Sem atribuição a fonte não licenciada (proibido "Rigor Pack" /
Anthropic). Nenhum terceiro embutido nesta fatia.
