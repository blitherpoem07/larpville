# Player discovery and gameplay research — December 17, 2026

## Sources and evidence
- Roblox Discovery: https://create.roblox.com/docs/discovery — prioritizes play-through, early exits, return days and time spent; meaningful friend co-play also matters. Optimize for player satisfaction, not compulsive use.
- Roblox onboarding: https://create.roblox.com/docs/production/game-design/onboarding — teach the core mechanics in the opening minutes, test the funnel and end with a rewarding experience.
- Roblox retention: https://create.roblox.com/docs/production/analytics/retention — core loop, onboarding and performance matter.
- Roblox thumbnails: https://create.roblox.com/docs/production/publishing/thumbnails — reported average +8.5% qualified play-through in thumbnail personalization testing; not a guaranteed game-specific uplift.
- Ryan, Rigby, and Przybylski (2006): https://selfdeterminationtheory.org/SDT/documents/2006_RyanRigbyPrzybylski_MandE.pdf — autonomy, competence, and relatedness predict enjoyment and future gameplay.
- RBLXSTAT trending snapshot: https://rblxstat.com/lists/trending-roblox-games (Dec 17, 2026): Anime Pixel Legends ~1.1M concurrent, Fisch ~116K, Roburbia ~67.7K, Build an AI ~40.5K, Patrol Sim ~31.8K. SpawnRadar https://www.spawnradar.com/charts showed Brookhaven ~396K. Counts fluctuate; sources do not establish causation or reveal private retention data.
- Roblox 2026 Replay: https://about.roblox.com/newsroom/2026/12/the-2026-roblox-replay-what-players-searched-wore-and-watched-and-what-comes-next-EN — Brookhaven led annual total playtime.

## Design takeaways (hypotheses, not causal findings)
Brookhaven: open-ended roleplay and friendship. Fisch: discoverable collectibles and exploration. Roburbia: useful, interactive locations and evolving world. Build an AI: current cultural premise with visible stages of growth. Patrol Sim: purposeful activities, achievable goals and cooperative play. Do not copy their original assets, layouts, or interfaces.

## LARPVILLE launch priorities
1. Honest thumbnails showing actual gameplay: photographing an original exotic car, friends exploring Beverly Hills, a fictional phone profile. Test comprehension with playtesters.
2. Optional, skippable introduction. Target control within 15 seconds after assets are ready; measure actual load times separately. First photo and post within 2 minutes as an initial design target. Provide accessible instructions and clear controls.
3. Complete the camera -> post -> simulated engagement -> fictional game income -> customization/unlocks loop. Reward subject variety and photography challenges, never appearance, real social status or spending. Clearly distinguish simulated in-game engagement and fictional currency from real social platforms or money.
4. Car Index: discover and photograph original vehicles; no cash for merely spotting one. Give each location something worth discovering, use ordinary discovery and non-punitive collection goals, avoid paid randomized rewards or time pressure.
5. Friends: car meets, shared photography trips, co-op exploration; solo play equally viable. Use Roblox safety and moderation mechanisms; avoid collecting personal information or connecting social accounts.
6. Build one beautiful, interactive California block first. Add Miami and Saint Barts only after the core experience is enjoyable and stable. Original vehicle designs and interfaces only.
7. No punitive streaks, pressure notifications, forced waiting, misleading marketing, or endless passive grind; progress persists when taking breaks. In-game rates and rewards should be transparent and bounded. Age-appropriate activities only.

## Testing
Before release: 10–15 voluntary playtesters if feasible (initial qualitative sample, not statistically representative), test solo and with friends, mobile and desktop, record where players get confused, whether they can post and explain the goal, performance, bugs, and what they enjoyed. Ask what would be fun to return to. Inspect D1/D7 returns and early exits after launch through aggregate Roblox Creator Analytics, compare to relevant benchmarks. Improve unclear or frustrating moments, not session duration for its own sake. No personal data collection.

## Prompt instructions
Review PROMPT_SKILL_POLICY.md and select relevant installed skills (UI Max, roblox-ui, roblox-code, animation, testing etc. as applicable). Use approved Roblox Studio, Blender, Figma and Obsidian integrations. Preserve working systems, write tests, and report actual results. Focus the initial release on one complete gameplay loop rather than simultaneous feature expansion.
