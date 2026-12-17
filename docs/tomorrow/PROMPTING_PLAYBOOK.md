# LARPVILLE — AI prompting playbook
December 17, 2026. Source: user-supplied 164-second video v12044gd0000db6qv7vog65h3vi6roig.mp4, titled How to Structure Claude Prompts. Sampled visuals and visible captions across the clip; audio and small on-screen prompt text not independently transcribed.

## Reference takeaways
- Provide visual references, even simple annotated sketches/wireframes, to reduce ambiguity. The example shows a mobile control layout.
- Explain desired appearance, placement, behavior and small details rather than asking for generic improvement.
- Group related requests with clear scope and context. Avoid repeatedly sending huge unrelated prompts; keep one coherent deliverable at a time.
- Explain the project's existing visual standard and desired target, both when improving assets and when creating something new.
- Define quality in concrete terms (animation, functionality, visual consistency) and review results.
- Assign appropriate model capability/effort for each task: routine scripts vs. complex server logic. Actual usage savings must be measured.

## Reusable prompt template
1. Goal: one deliverable and what player problem it solves.
2. Current state: inspect source, live dev place and Obsidian notes; identify what already works.
3. References: include 3–5 relevant original/permitted references or a Figma wireframe; annotate what each demonstrates, not exact-copy instructions.
4. Visual requirements: dimensions/relative positions, hierarchy, typography, color, materials, lighting, transition timing, input behavior; give only relevant details.
5. Functional requirements: what actions must work, edge cases, security, persistence, input types.
6. Constraints: preserve existing systems; native Roblox UI, approved integrations, Rojo-owned scripts vs Studio-owned assets; don't invent unavailable tools or silently use paid services.
7. Acceptance: actual screenshots/playtests, mobile and desktop checks, no broken interactions, no errors, report remaining defects. Save relevant evidence and decisions to Obsidian and GitHub.

## Example: InstaLARP phone
Goal: improve existing phone into a premium functional original interface. Inspect current phone controllers first. Use existing Obsidian phone references and Figma (user reports connected); design original home, camera, profile and post confirmation. Use a compact approved visual palette, readable type, aligned spacing, avatar portrait, followers/likes/views and gallery. Keep the cash HUD visible when appropriate. Specify opening, app switching and closing animations and restrained audio. Support touch, keyboard and gamepad. Preserve server-owned post and cash logic. Pilot one flow, show before/after screenshots, test posting and navigation, fix clipping and report what remains. Do not reproduce Instagram or another game's exact proprietary UI.

## Collaboration and usage
- Each developer's agent takes a separate task and branch; avoid concurrent edits to the same Studio scene.
- Put a short summary and links in each prompt, not the full vault. Ask the agent to read relevant notes only.
- Batch closely related changes, save progress and test before proceeding. Do not spend usage on recreating already-working features.
- Update Obsidian with approved references and outcomes, GitHub with focused changes and tests. Review rather than equating lengthy prompts with quality.
