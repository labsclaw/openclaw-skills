# Third-Party Notices

The root Apache License 2.0 applies to LabsClaw-authored content unless a file
or subtree declares another SPDX identifier or contains its own license file.
The following components retain their original licenses.

## C-level advisor suite

- Scope: `c-level-advisor/`
- Upstream: <https://github.com/alirezarezvani/claude-skills>
- License: MIT
- Copyright: Copyright (c) 2025 Alireza Rezvani
- License copy: `c-level-advisor/LICENSE`

## Ultra Browser Skill

- Scope: `ultra-browser-skill/`
- License: MIT
- Copyright: Copyright (c) 2026 Luna (OpenClaw Agency)
- License copy: `ultra-browser-skill/LICENSE`

The browser skill contains a portable bundle based on
`@agentic-intelligence/dom-engine`, distributed under the MIT License. The
upstream project is <https://github.com/The-Agentic-Intelligence-Co/dom-engine>.
Its copyright notice is preserved in
`ultra-browser-skill/THIRD_PARTY_LICENSES/DOM_ENGINE_LICENSE`.

## Ultra Memory Skill

- Scope: `ultra-memory-skill/`
- License: MIT
- Copyright: Copyright (c) 2026 LabsClaw
- License copy: `ultra-memory-skill/LICENSE`

## Ultra DOM Engine Skill

- Scope: `ultra-dom-engine-skill/`
- Upstream: <https://github.com/The-Agentic-Intelligence-Co/dom-engine>
- License: MIT
- Copyright: Copyright (c) 2024 DOM Engine
- License copy: `ultra-dom-engine-skill/LICENSE`

## Ultra PowerShell Skill

- Scope: `ultra-powershell-skill/`
- Source reference: <https://github.com/aloth/PowerSkills>
- License: MIT
- Copyright: Copyright (c) 2026 Alexander Loth
- License copy: `ultra-powershell-skill/LICENSE`

## Ultra X Stealth Skill

- Scope: `ultra-x-stealth-skill/`
- License: MIT
- Copyright: Copyright (c) 2026 LabsClaw
- License copy: `ultra-x-stealth-skill/LICENSE`

This scope contains a DOM Engine injection bundle. The upstream MIT notice is
preserved in
`ultra-x-stealth-skill/THIRD_PARTY_LICENSES/DOM_ENGINE_LICENSE`.

## Benchmark sources

The Manus Skills documentation and `livekit/agent-skills` were evaluated as
architectural benchmarks for the governance pilot. They are not vendored into
this repository. Benchmark decisions and source revisions are recorded in
`docs/references/skill-library-benchmarks.md`.

## Ultra Browser v2 Skill

- Scope: `ultra-browser-v2-skill/`
- Source: local browser-eval, ef55939; full revisions and payload hashes in `ultra-browser-v2-skill/evidence/manifest.json`.
- License: MIT, preserved from the reviewed source frontmatter.
- Copyright: Copyright (c) 2026 LabsClaw
- License copy: `ultra-browser-v2-skill/LICENSE`
- Original procedure and review: Justus (OpenClaw) and Hermes (CEO-agent).

## Modern Web Guidance OpenClaw adapter

- Scope: `ultra-modern-web-guidance-skill/`
- Upstream: <https://github.com/GoogleChrome/modern-web-guidance>
- Revision: `4dd968349e54ca45a05dd5c818fb035c9054b022`
- License: Apache-2.0 for upstream skill instructions/software and this adaptation.
- License copy: `ultra-modern-web-guidance-skill/LICENSE`
- Changes: Portuguese OpenClaw workflow, pinned CLI, telemetry disabled per command,
  bounded routing and proportional reporting; no other-agent plugin installation.
- Upstream guide corpus is CC-BY-4.0 and is not bundled or relicensed here.
  CLI retrieval remains subject to upstream attribution and compatibility data.
- No upstream NOTICE file was present in the inspected distribution root.

## Hill-climbing optimizer

- Scope: `ultra-hill-climbing-optimizer-skill/`
- Methodology source: <https://github.com/sybil-solutions/inference-optimisation-skill>
- Revision: `fda968e7fc1996aa23c67139c755fe541c9d4be0`, inspected 2026-11-29.
- License: MIT, including this adaptation and locally implemented helper.
- Copyright: Copyright (c) 2026 Sybil Solutions contributors.
- Adaptation/helper: Copyright (c) 2026 LabsClaw.
- License copy: `ultra-hill-climbing-optimizer-skill/LICENSE`
- Changes: general optimization procedure; explicit exploratory statistics and
  independent qualification; command-only scalar A/B/A helper, offline tests and
  bounded timeouts. No upstream executable code is bundled.
