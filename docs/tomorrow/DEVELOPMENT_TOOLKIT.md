# LARPVILLE — development toolkit research
December 17, 2026. Candidate inventory, not installed or security-audited. Prefer existing tools, free local workflows, official Roblox tools, and scoped permissions. No paid services, bulk installer, production changes or unrelated vault access without approval.

## Agent skills: first review
- Official Roblox Studio agent plugin https://github.com/Roblox/roblox-studio-agent-plugin — discover Studio's built-in skills; use existing server connection, avoid duplicating MCP registration. Inspect studio state, screenshots, test and asset tools.
- SyphoDev suite https://github.com/SyphoDev-yt/roblox-ai-skills — review each individual skill and dependencies before installation. Relevant actual skill names: roblox-ui, roblox-map, roblox-3d-model, roblox-texture-gen, roblox-vfx, roblox-sfx, roblox-animation, roblox-cutscene, roblox-code, obsidian-brain, roblox-market-research, game-feasibility, roblox-game-ideas, roblox-liveops, roblox-game-health, roblox-skills-setup, create-roblox-game, roblox-build-orchestrator. UI produces preview and native Rojo/Luau; map has validation; animation and model tools use Blender; VFX has preview/export; sound can inspect Creator Store. Some optional services require keys or credits; do not use the deprecated Kaggle workflow or blindly scaffold a new game. Existing architecture and unit harness take precedence.
- https://github.com/andrian-syh/roblox-best-practices-skill — framework-independent review and safe Roblox coding conventions; candidate for code quality.
- https://github.com/scadavide55/roblox-studio-claude-skill — cautious Studio editing/review.
- https://github.com/anthropics/skills/tree/main/skills/frontend-design — original visual identity principles, adapt to Roblox.
- https://github.com/brain-xiang/grok-studio/tree/main/skills/roblox-ui — alternative native UI and Figma workflow.
- Custom project skills to write after review: larpville-art-direction, larpville-vehicle-pipeline, larpville-ui-motion, larpville-world-building, larpville-audio, larpville-economy-and-security, larpville-playtest, larpville-knowledge-handoff. Keep these narrowly scoped and route to existing references/skills rather than duplicating external code.

## Tools by discipline (software, library, plugin or service — not all are skills)
### Design and UI
- Figma (user reports connected; free Starter limits): https://www.figma.com/ — visual design, reusable components, prototypes; check actual permissions and quotas.
- ForgeGUI https://forgegui.com/ — reported 10,000 free credits for original asset work; paid limits possible.
- Figrbx https://github.com/thynomex/figrbx — MIT Figma conversion to native UI; review image upload permissions. Use SyphoDev native UI builder as alternative.
- Penpot https://github.com/penpot/penpot — open-source design backup; not necessary if Figma works.
- Flipbook https://github.com/flipbook-labs/flipbook — Roblox component preview tool; evaluate compatibility before installing.
- React Luau https://github.com/Roblox/react-luau — optional reusable UI framework; keep existing UI architecture unless measured need.
### Vehicles, props, architecture, terrain
- Blender https://www.blender.org/ — existing software; modeling, mesh separation, UVs, baking, rigging, materials, renders.
- Blender MCP https://github.com/ahujasid/mcp-for-blender — review local tool access, Python execution and telemetry; isolate copies for tests.
- Roblox Studio mechanical constraints https://create.roblox.com/docs/physics/mechanical-constraints — original vehicle suspension, wheels, doors. Preserve current chassis until evaluated.
- BlenderGIS https://github.com/domlysz/BlenderGIS — optional geography/road/terrain blockout using appropriately licensed datasets; check basemap attribution and provider/API limits, do not copy protected map assets or exact layouts from other games.
- TRELLIS.2 https://github.com/microsoft/TRELLIS.2 — optional local AI mesh experimentation, substantial GPU/software requirements; verify model terms and clean topology in Blender. Not a replacement for carefully modeled original vehicles.
### Graphics, materials and VFX
- Material Maker https://github.com/RodZill4/material-maker — free procedural PBR authoring; produce reusable stone/wood/leather/asphalt/metal maps.
- ComfyUI https://github.com/Comfy-Org/ComfyUI — local generation of original icons, material concepts and effects; choose licensed weights, don't use paid API nodes or unreviewed custom nodes.
- Poly Haven https://polyhaven.com/ and ambientCG https://ambientcg.com/ — candidate free asset libraries; verify each license and keep attribution/provenance; download manually, do not assume premium add-ons are free.
- Roblox ParticleEmitter https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter — native effects runtime.
- Studio Lighting/Atmosphere/SurfaceAppearance — first choice for day/night and PBR integration. Keep restrained effects and compare screenshots.
- glTF Transform https://github.com/donmccurdy/glTF-Transform — optional mesh/texture processing, validate Roblox importer compatibility before adopting any compression.
### Animation, cinematics and sound
- Roblox Animation Editor https://create.roblox.com/docs/animation/editor ; https://create.roblox.com/docs/animation/capture — native rig and authorized video workflows; test R15 avatars.
- FreeMoCap https://github.com/freemocap/freemocap — optional camera-based motion capture, AGPL software; requires setup/retargeting, use consensual original reference footage.
- Roblox TweenService https://create.roblox.com/docs/reference/engine/classes/TweenService — native UI easing and transitions.
- Audacity https://github.com/audacity/audacity — open-source sound recording/editing, trim, loop, fades, normalize. Original/licensed sounds only.
- Studio Sound, camera and animation event markers — connect effects to movements and game events.
- OBS Studio https://github.com/obsproject/obs-studio — capture reference comparisons, playtest clips and original promotional footage.
### Coding, testing, security, performance
- Existing pinned Rojo, StyLua, Selene and Rokit; inspect rokit.toml and do not replace. https://github.com/rojo-rbx/rojo https://github.com/JohnnyMorganz/StyLua https://github.com/Kampfkarren/selene https://github.com/rojo-rbx/rokit
- Luau LSP https://github.com/JohnnyMorganz/luau-lsp — type diagnostics with Rojo sourcemaps.
- Lune https://github.com/lune-org/lune — run pure Luau tools/tests locally; not a replacement for actual Studio playtests.
- Jest Roblox https://github.com/Roblox/jest-roblox — optional test framework; keep current test harness unless needed.
- Wally https://github.com/UpliftGames/wally — optional pinned dependency manager; don't pull unnecessary packages.
- GitHub Actions — automate formatting, lint and pure builds/tests; no automatic production publishing or secrets.
- Roblox MicroProfiler https://create.roblox.com/docs/performance-optimization/microprofiler and Developer Console, Device Emulator — actual performance (frame time, memory, load time) and input checks; test real devices too.
- Roblox Studio local multi-client playtests — network and server authority, save/rejoin, repeated requests and profile tests; no real money or real accounts in InstaLARP.
### AI and project memory
- Ollama https://ollama.com/ and OpenCode https://opencode.ai/ — local coding and optional free hosted models; hardware dependent, verify availability/quota/age terms; keep commands and MCP permissions scoped.
- Obsidian https://obsidian.md/help/data-storage — read existing project vault using approved file access; audit reference gaps. Optional community REST/MCP plugin only if necessary; no unrelated notes.
- GitHub branches, pull requests, issues and Projects — two developers own separate tasks; avoid simultaneous Studio scene edits. Git LFS optional for large authorized assets; check quotas and do not publish private references.
- Studio Creator Dashboard analytics after launch — use measured progression and performance data and feedback. Avoid pressure-based engagement design.

## Suggested order and acceptance
P0: verify existing MCP, Figma, Blender, Obsidian and repo access; review official built-in skills plus SyphoDev UI/code/memory; establish a small UI pilot and end-to-end post loop; test existing Rojo and unit harness.
P1: review map/model/material/animation/VFX/SFX/cutscene skills; one original vehicle and one California block; before/after references and device measurements. Material Maker and Audacity useful without a strong AI GPU.
P2: evaluate local AI and image/mesh options after learning hardware; extra Figma alternatives, motion capture, GIS and UI frameworks only when needed. Do not install a tool simply because it exists.

For every candidate, record in Obsidian: source, version/commit, license, purpose, cost/limits, OS/hardware requirements, dependencies, network behavior, tool/credential permissions, review outcome, approval, pilot result, rollback method. Use GitHub for non-private engineering decisions and links. Avoid downloading unlicensed game assets or copying exact proprietary UIs. User approval before installing external skills/plugins. No claims that these candidates have been tested or connected yet.
