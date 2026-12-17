# LARPVILLE — design handoff for Claude
Updated: December 17, 2026

## Purpose and priority
LARPVILLE (formerly MAYBACHS BOUNCING) is an original Roblox luxury-lifestyle satire and exploration game. The joke is that a player can stage a glamorous lifestyle before actually owning the objects in their pictures. The player explores, photographs interesting things, builds an in-game creator profile, earns fictional currency, and eventually buys vehicles and unlocks new destinations.

Target a handcrafted, semi-realistic, premium Roblox experience. Greenville is a quality benchmark for vehicle presentation and driving feel, not a source of assets, exact designs, or code. Do not expand a weak prototype into a huge map; make the first playable block excellent. Use original vehicle designs and fictional branding; do not assume replacing a logo alone makes a design safe to copy.

## Latest product decisions (supersede older conflicting planning)
- Official player-facing game name: **LARPVILLE**. Keep existing internal identifiers until a migration is planned.
- InstaLARP is the primary earning loop. Views and likes on in-game posts drive fictional cash income; jobs provide access to interesting photo opportunities, rather than being the main grind.
- A player does not need to own a vehicle or object to photograph it. Avoid splitting posts into actual-owned vs. fake-owned categories.
- Spotting a car or collectible does not directly award cash. Discoveries fill the index and unlock achievements; posting a picture can earn income through the post system.
- Content in a photo is what matters for post performance. Do not principally score image resolution, filter choice, or photographic skill.
- Show persistent cash balance and live income such as +$100/min (illustrative, not a locked balance value).
- Profile: player's Roblox avatar portrait, posts, followers, total likes, views and a photo gallery. Replace the Following counter with Likes. Design a distinct premium interface, not a pixel-for-pixel Instagram copy.
- An in-game verification badge is an achievement earned at a follower milestone, not a purchased badge. Exact threshold pending playtesting.
- Achievements feature photo subjects, discovery milestones, followers, likes and views. Keep them meaningful and visible.
- All profiles, posts, metrics and earnings are fictional and contained within the game; no real social accounts or real-money payouts.

## Core loop
Spawn in Beverly Hills -> explore -> find interesting subjects -> open phone -> capture an in-game photo -> publish -> earn simulated views/likes/followers -> earn fictional currency over time -> purchase vehicles and unlock places -> discover new subjects.

Optional jobs create access and variety: valet (cars), dealership detailing (showroom vehicles), watch boutique assistant (displays), restaurant host (premium dining scenes), photography assistant (events). Each job should have a distinct photo opportunity and a legitimate interactive task. Existing job code should be reused; reconcile direct pay with the new primary earning model rather than deleting systems blindly.

## InstaLARP algorithm (proposed initial implementation, tune in playtests)
1. Server validates the capture: authenticated player, location, allowed subject ID, plausible distance and visibility, rate limit and unique photo ID. Do not trust a client-provided subject rarity, ownership, payout or follower count.
2. Assign a deterministic content score from the highest-value visible subject plus relevant location and novelty bonuses, with capped supporting-subject bonuses. Examples: ordinary street car < premium showroom car < uncommon exotic < exceptional vehicle encounter. Ordinary content still progresses.
3. Reduce copy-paste farming: repeated captures of the same subject/location within a configurable window have diminishing returns. A genuinely different subject or location restores novelty. Show helpful in-game feedback rather than hidden punishment.
4. A published post has an initial reach budget based on content and modest account reach; distribute it gradually in a finite post lifecycle. Views generate simulated likes and followers using bounded, configurable rates. New players must be able to progress without an existing following.
5. Convert eligible views/likes to fictional currency through one server-owned economy calculation. Show aggregated cash/min for active posts. Use integer accounting and idempotent updates; prevent double claims on reconnect or duplicate requests.
6. Use finite post lifetimes and caps to prevent endless exponential inflation. No mandatory daily login or penalty for leaving; do not make progress depend on staying online overnight. Initial recommendation: income accrues during normal play, with offline behavior to be decided separately.
7. Keep constants in existing shared Config modules. Start with a small, transparent starter balance and test time to first vehicle. All thresholds, earnings, caps and vehicle prices remain proposals until measured.

Test cases: a rare subject outperforms an ordinary one; duplicate capture spam is limited; a new user can earn from a basic scene; a forged subject/amount is rejected; reconnect cannot duplicate income; followers and likes are persisted; verification unlocks only once.

## Car Index and vehicles
- A catalog of vehicle models, silhouettes for undiscovered entries, rarity, discovery location, progress, and an original model preview. Spotting/capturing a confirmed vehicle marks it discovered once.
- Ambient traffic has region-specific weighted vehicle availability: common sedans/SUVs, premium vehicles, uncommon exotics, very rare hypercars. Natural world encounters only: no paid rolls, purchasable chances, or cash awards for a sighting.
- Server owns vehicle spawn assignments; keep traffic density and rare vehicle presence capped. Despawn only when safely out of view; never remove a nearby occupied vehicle. Tune rates after measuring actual encounters.
- Give rare discoveries tasteful feedback: shutter, brief index card, subtle sound, achievement if appropriate.
- Ownership is separate from spotting. Dealerships let players browse, test a preview, buy with fictional earned cash, store/spawn owned cars and customize them within the game's rules.
- Vehicle targets: believable proportions, clean curved bodywork, distinct original silhouettes, modeled lights, wheels/tires, interiors where visible, physically convincing materials, responsive steering and suspension. No rectangular placeholder cars. Original sports/exotic vehicle exhaust VFX on appropriate acceleration/gear shifts, tuned for performance. Keep assets modular, optimized and visually distinct from real branded vehicles.

## World and destinations
- California/Beverly Hills is the launch map and spawn: luxury retail street, restaurant, dealership, watch shop, residences, valet, photo opportunities, scenic streets and recognizable fictional landmarks.
- Miami: waterfront, promenades, marina, recreational watercraft gameplay and new photo subjects.
- Saint Barts: island resort, marina, executive aircraft/private aviation scenery and premium travel photo subjects.
- Future candidates: NYC, Aspen, Turks and Caicos. Housing later: industrial lofts, luxury apartments, homes and shared social spaces where friends can visit. Do not build future destinations before the California core loop works.

## Environmental art direction
Start with one exceptional luxury shopping block. Daytime: cream stone, individually designed facades, deep storefront displays, reflective glazing, varied palms, planter beds, sidewalk seams, curb and road markings, clean California daylight. Night: warm facade lighting, illuminated storefronts, palm accent lighting, street signals, headlights and reflected vehicle paint, contrasting sky and interior depth. Make separate intentional lighting treatments, not merely lower daytime brightness.

Interiors: wood grain, stone variation, believable material scale, fabric, metal fixtures, trims, furniture detail and purposeful composition. Use subtle material texture and surface roughness; avoid noise, excessive polygons or uniformly shiny plastic. Create original storefront brands and graphics. 
Build actual geometry for visible depth, use texture/material detail where geometry is unnecessary, and test on lower-end devices.

## Phone, HUD and joining experience
- Original premium phone design and original UI system. A quick animated phone pull-out, responsive app launch/close, camera viewfinder, post confirmation, profile, feed, Car Index, achievements, wallet and jobs.
- Camera shutter, gentle interface audio, layered transition sounds, optional mute/reduced motion. Notification feedback should be useful, not constant noise.
- HUD: cash balance, income/min, and only necessary location/progression information. Keep the main screen clean.
- Join sequence: cinematic establishing shots of the city, original logo, functional loading indicator, smooth transition into the player's avatar. Offer skip once ready; don't artificially delay joining.
- ForgeGUI: user reports 10,000 free credits available. Use selectively for reusable original UI components; review exports in Studio for mobile scaling, input, layout, performance and consistency. Don't spend credits automatically or assume an export is production-ready.

## Reference clips reviewed December 17 — onboarding and polish
The first reference recommends immersive, short, skippable tutorials with NPCs and actual player actions instead of long written tutorials. The second highlights readable game feedback, purposeful UI, clear action guidance, animation/sound and avoiding clutter or excessive tutorial text. Treat these as general design principles, not templates to copy.

Proposed first 60–90 seconds:
1. Spawn in Beverly Hills after a brief cinematic.
2. A concierge NPC offers an optional tutorial.
3. A subtle waypoint directs the player to a nearby car.
4. Teach the phone by opening Camera and actually capturing the subject.
5. Publish the first InstaLARP post.
6. Show believable initial post activity, earnings and index discovery.
7. Release the player to explore; introduce jobs and dealerships contextually later.

Use a skip button, compact prompts, progress by action completion, keyboard/gamepad/touch support, and a safe retry if the target disappears. Prioritize smooth transitions, shutter audio, clear achievement cards and readable income updates. Keep the first five minutes polished instead of overwhelming players.

## Engineering handoff
Available tools reported by user: Claude Code, Roblox Studio, Blender, Rojo, GitHub, ForgeGUI, Obsidian and MCP integrations. Use Blender for original optimized meshes, UVs and material preparation; Studio for scene placement, lighting, import and real playtests; Rojo for code sync; GitHub for game source and collaboration; Obsidian for design decisions and reference notes if useful. Review any external skills/integrations before installing; use appropriate existing skills, not arbitrary downloads.

Existing repo README and docs/CHECKLIST.md report a working foundation: profiles, server security, progression, Beverly Hills generator, zone discovery, valet, opportunity framework, phone shell and camera; InstaLARP was listed as pending. These are reported checklist statuses, not independently re-tested for this handoff. Preserve the code-only Rojo mapping and Studio-owned world, data schema safety, existing dev place lock and server-owned data. Do not wipe existing Studio assets. Inspect live branch, changes and actual Studio state before editing.

## Implementation order / acceptance criteria
- [ ] Audit current code and Studio place, retain working systems, reconcile conflicting older design notes and document migrations.
- [ ] Implement the end-to-end capture -> post -> profile metrics -> cash/min loop, with tests and persistence.
- [ ] Connect real Car Index discoveries and natural vehicle encounters; proof of no duplicate rewards.
- [ ] Build polished original phone/profile UI and the optional action-based tutorial.
- [ ] Complete the small California vertical slice, including strong daytime and nighttime art, original drivable cars, interiors and subtle audio.
- [ ] Test on keyboard, touch and gamepad, two clients, reconnect and low-end device settings. Fix errors and measure performance before broadening the world.
- [ ] Add more dealership purchases, jobs, locations and housing only after the above is playable.

Definition of first milestone: a brand-new player can join, skip or finish the tutorial, capture a real world subject, publish inside the game, see views/likes/followers and fictional earnings, discover a car, save/rejoin, and understand the next progress goal without external instructions. No placeholder UI or fake success buttons for that loop.

When Claude resumes: read this handoff, README.md, docs/CHECKLIST.md and current source. Report what exists vs. missing, propose the smallest next vertical-slice implementation, add tests, and make focused commits. Do not reimplement or overwrite working systems to match an outdated plan.
