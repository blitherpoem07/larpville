# LARPVILLE — Tomorrow's development agenda (December 18, 2026)

Start here when Claude resumes. This folder is the staging area for tomorrow's tasks and new references. The [full design handoff](../CLAUDE_HANDOFF.md) is the source of truth for product direction.

## Priority 1 — Playable core
- [ ] Pull latest GitHub changes, inspect current Studio place and code; back up the place.
- [ ] Implement or verify the InstaLARP photo → post → simulated views/likes/followers → fictional income loop.
- [ ] Connect the HUD, profile and achievements, with verification as a follower milestone.
- [ ] Test persistence, duplicate requests and the first-player experience.

## Priority 2 — Car Index and presentation
- [ ] Plan natural vehicle rarity and discovery; no direct cash rewards for sightings.
- [ ] Review the California vertical slice, original vehicle models, day/night lighting and material quality.
- [ ] Improve phone transitions, audio, camera feedback and the optional action-based tutorial.
- [ ] Use ForgeGUI (10,000 credits reported by user) selectively for original reusable UI; review exports before integration.

## Priority 3 — Local AI development experiment
- [ ] Collect PC GPU model, dedicated VRAM, CPU, RAM and free disk space.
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

No implementation or local AI installation is implied by this agenda. Hardware and tool access are pending verification.
