# Local AI — Blender and Obsidian integration
December 17, 2026. Candidates only, not configured.

Use an MCP-capable coding agent with a local Ollama model. Confirm actual tool calling reliability and hardware fit first.

- Roblox Studio: official server https://create.roblox.com/docs/studio/mcp — test read-only inspection on dev place.
- Blender: review https://github.com/ahujasid/mcp-for-blender (third-party MCP addon) or use explicitly approved local Blender Python scripts. Inspect dependencies, license, telemetry, network permissions and Python execution risk before approval. Keep connection local and work on a copy of each original .blend asset; test mesh inspection, simple material assignment and export. No automatic external asset downloads.
- Obsidian: simplest is approved filesystem read/write access specifically to the existing LARPVILLE vault folder. Notes are Markdown files: https://obsidian.md/help/data-storage. Start read-only, audit existing references and gaps, then allow creating/editing individual LARPVILLE notes after approval. No access to unrelated personal vaults or automatic changes to .obsidian settings.
- Optional Obsidian MCP: https://community.obsidian.md/plugins/obsidian-local-rest-api — review before enabling; keep local-only, protect credentials and never commit them. Not necessary if filesystem access is sufficient.
- Use GitHub for code, skill-review notes and shared engineering decisions, not private vault contents.

Workflow proof: read an approved vehicle reference in Obsidian, create a simple original test asset in a copied Blender project, inspect and export it, import into the dev Studio place, record result in Obsidian and GitHub. Stop for review before production changes. Local models do not automatically gain vision, tool access or high-quality modeling from these connections.
