# PROJECT STATE (handoff)

Updated: 2026-12-16 (Phase 3). Read this first in a new session, then `docs/CHECKLIST.md`.

## Where things are

- Repo: `blitherpoem07/larpville` (public), branch `main`. Local: `C:\Users\blith\OneDrive\Documents\GitHub\larpville`.
- Studio place: `134364109757759` (universe `10789102671`). Studio API access is ON.
- Sync: `rojo serve` from the repo root, then Studio > Plugins > Rojo > Connect. Rojo owns code only.
- Guidelines: LihFolk Obsidian vault `C:\Users\blith\Downloads\LIH.FOLK.VAULT.V2.FULL`.
  Search: `python "LihFolk Vault V2/_tools/vault.py" "<task>"` run from `LihFolk Vault V2/`.

## Workflow rules the user wants

- Use skills: Roblox MCP skills (rbx-unit-test etc.), vault notes and vault skills, TDD (failing test first).
- Test in Studio via MCP. Command-bar code runs in its own VM: reach live services through
  `game.ServerStorage.MB_Dev:Invoke(cmd, userId, ...)` (Studio only).
- Data tests: set `ServerStorage` attribute `TestProfileKey` during tests, clear it after.
- Keep this file and the Obsidian copy updated when context gets low. Commit and push it.

## Done

- Phase 1 (commit 28db645): boot, session-locked data, cash/XP/20 ranks, guard, spawn, HUD.
- Phase 2: Beverly Hills map and locations.
  - Map lives in the place file as `Workspace.BeverlyHills` (1063 parts, 11 zones). Rebuild it from the
    generator: `require(game.ServerStorage.MB_Tools.BuildBeverlyHills)({ rebuild = true })` in Edit.
    Clone the module first if it changed since the last require (module cache).
  - Default Baseplate and SpawnLocation were moved to `ServerStorage.MB_Archive`.
  - `LocationService` polls zones every 0.5 s on the server, sets `CurrentLocation`, pays discovery XP once.
  - Client: `LocationController` (title banner), HUD toast for `Discovered`.
  - Tests: 69/69.

- Phase 3: valet job, LARP photo opportunities, phone.
  - `JobService` adds prompts to map anchors (tags `MB_JobStart`, `MB_ValetPickup`, `MB_ValetBay`); client cars come
    from `ServerStorage.MB_Templates.ValetCars` (built by the map generator).
  - `PhotoService` handles the `TakePhoto` remote (no args); the server picks the opportunity from location + job step.
    Photos are records in `data.Photos` (cap 30) holding the followers they can earn when posted (Phase 4).
  - Client: `PhoneController` (Camera, Wallet, Jobs; Input Action System), `JobController` (tracker card, own-target
    highlight, hides other players' prompts).
  - Studio dev commands: `MB_Dev:Invoke("job", userId, "valet"|"keys"|"park")`, `"gotoJob"`, `"photo"`.
  - Tests: 92/92.

## Next: Phase 4 (InstaLARP)

- Feed, profile, posting photos from `data.Photos` for followers, stories, trending, sponsorships, notifications.
- Captions are preset or filtered through TextService before anyone else sees them.

## Notes

- Keep playtests short: the user's PC lags with Studio playtests running (Studio ~2.6 GB RAM).
- Rojo plugin must be reconnected after Studio restarts (Plugins > Rojo > Connect).

## Open items

- Save the Studio place (File > Save to Roblox) so the map persists.
- `ServerStorage.UNUSED_Claude_Phase1_Draft`, empty `ReplicatedStorage.Remotes`, `StarterPlayerScripts.Controllers`: not ours, untouched.
- Trademark review of the name "Maybach" before publishing.
- Performance check on a low-end device.
