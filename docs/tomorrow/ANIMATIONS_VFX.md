# LARPVILLE — Animation, VFX and sound checklist
December 17, 2026. Proposed launch art/interaction requirements; not an implementation report. Current repo checklist reports phone shell, viewfinder/shutter interaction, location/discovery and rank-up notifications. Actual animations/VFX in Studio require an audit; Rojo owns code only.

## P0 — first playable loop
- Phone: avatar pulls out/puts away phone, UI enters/exits smoothly, opens apps with short easing transitions, responsive buttons, camera viewfinder and quick shutter flash (optional/reduced flashing), post confirmation, likes/views/follower counters and cash/min update smoothly without constant intrusive effects.
- Tutorial: NPC idle and simple gestures, brief contextual waypoint, progress by actual player actions, skip/retry.
- Achievements: tasteful Car Index discovery card, achievement unlock, verification earned once. Use short fades/slides and restrained original audio. No cash reward for spotting alone.
- Join: cinematic camera establishing shots, logo and loading progress tied to actual readiness; skip/reduced-motion option; return camera control safely.

## P1 — vehicles and world
- Cars: smooth wheel rotation and steering, suspension motion, doors and seat entry/exit, working headlights/brakes/indicators, subtle original exhaust flame effects on suitable fictional sports cars during acceleration/gear shifts, and restrained exhaust/tire/road effects consistent with weather/conditions. Luxury SUV suspension feature is a possible later animation prototype.
- Ambient: naturally moving palms, fountains/water, local mist or leaves where motivated, day/night lighting, illuminated store interiors and vehicle reflections. Avoid excessive global particles and bloom.
- Jobs: valet key handoff, cleaning/detailing, watch presentation and restaurant hosting interactions, short purposeful gestures and prop alignment.

## P2 — later
- Housing door interactions and sit animations; travel transitions for future destinations; appropriate premium vehicle interior features.
- More cinematic and social animations only after existing playable systems work.

## Shared implementation standard
Use original animations/assets; do not copy proprietary game clips or exact assets. Reuse one client-side animation/VFX/audio controller or shared utilities where appropriate, not dozens of independent loops. Server owns game actions/earnings; only visual presentation is client-side. Use small particle budgets and distance limits, no constant particle spam, respect reduced motion/flashing and volume controls. Test on mobile/gamepad and desktop; verify actual Studio state and compare screenshots/videos before marking complete. Document references, animation timings, assets and results in Obsidian.
