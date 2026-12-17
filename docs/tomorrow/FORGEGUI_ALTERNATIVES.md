# ForgeGUI alternatives — research candidates
December 17, 2026. Research only; none installed or audited yet.

ForgeGUI reference: https://forgegui.com/ — prompt-driven asset generation, visual reference consistency, image and model export. We have reported free credits, so reserve them for assets where they add value.

## Candidates in recommended review order

1. SyphoDev Roblox UI skill: https://github.com/SyphoDev-yt/roblox-ai-skills/tree/main/skills/roblox-ui
   - JSON UI spec produces a preview PNG, Rojo model JSON and Luau builder from a single layout tree. Includes icon workflow and layout checks for text, touch targets and responsive design. Closest match for repeatable native game UI, but not an identical replacement for ForgeGUI's image generation.
   - Inspect LICENSE.txt, third-party notices, LOCAL instructions, Python dependencies and all scripts before installation. Start with an isolated test screen. Don't use deprecated Kaggle workflow or run bulk install blindly.
2. Roblox UI skill from grok-studio: https://github.com/brain-xiang/grok-studio/tree/main/skills/roblox-ui
   - Native Roblox GUI workflow via Studio MCP, optional Figma-based design, scaled layouts and UIKit helpers. Figma canvas write access can depend on subscription. Verify license and dependencies independently.
3. Anthropic frontend-design: https://github.com/anthropics/skills/tree/main/skills/frontend-design
   - Art direction, typography, deliberate color, composition and avoiding generic aesthetics. Web-oriented, so adapt its principles to Roblox rather than using HTML output. Read the license.
4. figrbx: https://github.com/thynomex/figrbx
   - MIT-licensed Figma-to-native-Roblox converter (not itself an AI skill). Local bridge/static JSON path; useful for editable mockups. Review plugins and image-upload permissions before use.
5. Roblox Studio Claude skill: https://github.com/scadavide55/roblox-studio-claude-skill
   - Unofficial MIT candidate for live Studio inspection, cautious edits, Rojo ownership awareness and playtest verification. Review before use.

## Proposed original LARPVILLE UI workflow
- Define a reusable visual theme, typography, spacing, controls, UI motion and sound guidance; use original references with permission.
- Generate a visual mockup and native UI from a shared specification using the first candidate or custom tooling.
- Inspect at desktop and mobile sizes; fix text contrast, clipping, touch targets and input navigation.
- Integrate with current client controllers through Rojo; preserve the existing theme and code-only mapping.
- Use ForgeGUI or original local art tools for bespoke icons/textures where needed, not for an entire static screenshot pretending to be functional UI.
- Verify in a backup Studio place, test UI actions and animations, and compare screenshots to the intended visual direction.
- Pilot the LARPVILLE phone/profile and Car Index, not every screen simultaneously.

No external skill or plugin should be enabled until its license, code, dependencies, network access, commands, credentials requests and version have been reviewed. Seek approval before installation. These are candidate tools, not guarantees of quality or compatibility.
