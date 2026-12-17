# LARPVILLE — Development agenda

**Start with [MASTER_SESSION_CHECKLIST.md](MASTER_SESSION_CHECKLIST.md) for the latest priorities, reference-first plan, new player research and asset pipeline.** Start here when development resumes. This folder is the staging area for tomorrow's tasks and new references. The [full design handoff](../CLAUDE_HANDOFF.md) is the source of truth for product direction.

## Latest session decision — reviewed tools permitted, Sculta deferred
The developer now wants to try the previously discussed tools except Sculta. Keep Sculta out of this session; do not install, invoke, configure or benchmark it. Prioritize reference organization and the playable core. Then, where useful, evaluate YaeSkills Auto-Baker, the Roblox UI and feature-specific skills, official setup recommendations, Ponytail, Unslop, Elephant Goldfish Model, Agent Reach, ComfyUI, Material Maker, Figrbx and compatible local AI integrations. Reuse existing installed tools first; review exact revisions, dependencies, licenses and permissions per tool, test individually in isolation, and ask before privileged changes, paid services, credentials or production publication. Agent Reach remains public-source-only, optional and low priority. No blind bulk installation; preserve Studio place and existing code. This supersedes the prior across-the-board postponement; individual test results and local installation status are still unverified.

## Priority 1 — Playable core
- [ ] Pull latest GitHub changes, inspect current Studio place and code; back up the place.
- [ ] Implement or verify the InstaLARP photo → post → simulated views/likes/followers → fictional income loop.
- [ ] Connect the HUD, profile and achievements, with verification as a follower milestone.
- [ ] Test persistence, duplicate requests and the first-player experience.

## Priority 2 — Car Index and presentation
- [ ] Plan natural vehicle rarity and discovery; no direct cash rewards for sightings.
- [ ] Review the California vertical slice, original vehicle models, day/night lighting and material quality.
- [ ] Improve phone transitions, audio, camera feedback and the optional action-based tutorial.
- [ ] ForgeGUI free credits are exhausted per user; prioritize Figma, reviewed skills and native UI. Existing approved image import may still work; verify. No paid generations.

## Optional local AI development experiment
- [ ] User reports RTX 4070, Ryzen 9 and 32 GB RAM; verify desktop VRAM and free disk space.
- [ ] Choose an appropriate local model and runtime (e.g. Ollama), based on measured hardware.
- [ ] Evaluate a compatible coding agent (Claude Code CLI or OpenCode) with local-model support and MCP tools.
- [ ] Connect only approved Roblox Studio MCP tools; start with read-only inspection on a backup/dev place. Confirm Rojo and Studio ownership boundaries.
- [ ] Give the agent the existing repository and design handoff, then test a small isolated Luau change on a separate Git branch.
- [ ] Check tool-call reliability, code quality, tests, speed and resource use before expanding permissions. No secrets, production publishing or unrestricted command execution.
- [ ] Keep Claude for complex architecture; use local AI for routine tasks only where quality is sufficient.

Official references:
- Roblox Studio MCP: https://create.roblox.com/docs/studio/mcp
- Ollama coding integrations: https://ollama.com/blog/launch

## Collaboration rules
- Keep Claude and local AI changes isolated by branch; review and test before merging.
- Preserve existing code and Studio assets. No copying proprietary game assets or exact interfaces.
- Add future video/image reference observations in this folder, with a short actionable takeaway.
- Confirm what actually works in Studio instead of assuming generated code is complete.
- Report completed tasks, failures and next steps here or in focused follow-up documents.

No implementation or local AI installation is implied by this agenda. Hardware was reported; VRAM, local tool access and current Studio state remain pending verification.

## Required reading before implementation — external UI skills and Obsidian
- [ ] Read [ForgeGUI alternatives and skill candidates](FORGEGUI_ALTERNATIVES.md). Review SyphoDev's Roblox UI skill first, then the grok-studio Roblox UI skill, Anthropic frontend-design, figrbx and the Roblox Studio Claude skill. Inspect licenses, dependencies, scripts and permissions, and request approval before installation. These are candidates, not yet approved or installed.
- [ ] **Open the existing LARPVILLE Obsidian vault before designing or changing the game.** The user says it already contains references. Ask for the vault path if it is not known, or use an already approved connection. Do not create a competing vault or overwrite existing notes.
- [ ] Review existing reference images/videos, notes and design decisions in Obsidian. Record which references were actually accessible, and ask for missing files if needed rather than inventing their contents.
- [ ] Use Obsidian as the project's living design knowledge base: store reference links and local attachments, observations, visual direction, gameplay decisions, UI guidelines, asset specifications, skill reviews, playtest findings and daily developer notes. Link related notes with Obsidian links; reuse existing organization.
- [ ] Keep GitHub as the shared source code and approved engineering-handoff record. Link/summarize relevant Obsidian decisions in GitHub docs; do not commit private vault contents, credentials, or large reference videos to the public repo without approval.
- [ ] For each new reference, note source, intended feature, key visual/interaction details, and how LARPVILLE should implement its own original version. Consult these notes before generating assets or UI.
- [ ] After each development session update both the relevant Obsidian notes and GitHub task status, separating confirmed decisions, proposals, and Studio-verified results.

Suggested Obsidian sections if absent: Game Design, References (Vehicles / Environment / UI / Audio / Cinematics), Art Direction, Technical Architecture, AI Skills & Tools, Playtests, and Development Log. Adapt to the existing vault rather than moving files automatically.

## Figma connection — confirmed by user
- [ ] User reports Figma is now connected. Claude should check available Figma tools and permissions before UI work; do not reinstall or reconnect unnecessarily.
- [ ] Use Figma alongside the existing Obsidian references to design original LARPVILLE phone, InstaLARP profile, Car Index, HUD, dealership and job menus. Begin with phone/profile and Car Index; create desktop/mobile variants and reusable components.
- [ ] Confirm actual read/write and export capabilities; conserve any plan quotas and avoid paid upgrades without permission. If direct Figma write tools are unavailable, use manual design or approved native Roblox UI tooling.
- [ ] Evaluate Figrbx and SyphoDev Roblox UI skill as translation/export options (see [skill review candidates](FORGEGUI_ALTERNATIVES.md)). Review plugins before installation. Ensure output is editable/native GUI, not only static images, and wire controls to existing game systems.
- [ ] Save approved Figma file links, design decisions and before/after screenshots in the existing Obsidian vault; document implementation in GitHub. Do not publish private design references or overwrite existing work.

## Complete tool and skill inventory
- [ ] Read [Development Toolkit](DEVELOPMENT_TOOLKIT.md) before selecting external tools. Prioritize the official Studio skills and existing workflow, then evaluate reviewed feature-specific skills. Record approvals, versions, costs, license checks and pilot results in existing Obsidian vault. Do not run bulk installers.
- [ ] Read [Prompting Playbook](PROMPTING_PLAYBOOK.md), [Animations and VFX](ANIMATIONS_VFX.md), [Atmosphere Reference](ATMOSPHERE_REFERENCE.md) and [Local AI Integrations](LOCAL_AI_INTEGRATIONS.md) before relevant implementation work.
