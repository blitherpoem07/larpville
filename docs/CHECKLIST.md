# Development checklist

Status: `[x]` done and tested in Studio · `[~]` built, test pending · `[ ]` not started

## Phase 1: foundation

- [x] Repo, Rokit toolchain, Rojo project (code-only mapping, place id lock)
- [x] Two-phase server and client bootstrap, one Script each
- [x] Config: economy values, 20 LARP ranks with XP, one-time cash rewards, unlock ids
- [x] Schema v1: Cash 250, Clout, Followers, LARP XP, Claimed Net Worth, starter phone, outfit, apartment, Beverly Hills
- [x] ProfileStore: session lease + fencing token, ready / locked / failed / left, newer-schema refusal, permanent-error short-circuit
- [x] PlayerDataService: attributes, staggered autosave (60 s < 90 s lease), release on leave, parallel BindToClose
- [x] EconomyService (cash) and ProgressionService (XP, rank-up rewards paid once, Notify toast)
- [x] SecurityService + Guard (rate limit, shape, busy lock, violation summaries)
- [x] SpawnService: spawn after `Player.Presence == Connected` and data ready, respawn after death
- [x] HUD: rank, XP bar, cash, rank-up toast, unsaved-session banner
- [x] Unit tests: 58 passing
- [x] Exploit checks: NaN / negative / fractional / huge grants rejected; client attribute writes do not reach the server
- [x] Real DataStore round trip on a test key: grant, save, reload; Stop-save lands and releases the lease
- [x] Session lock: a second live-like server gets `locked` while the key is held
- [x] Lost lease: after another server takes the key, saves return `lost`, nothing is written, player is kicked
- [ ] Two real clients in one server (Studio multi-client test) once interactions exist

## Phase 2: Beverly Hills map

- [x] Main street, starter apartments, mansion district (generator: `tools/BuildBeverlyHills.luau`)
- [x] Dealership, watch boutique, clothing store, nightclub, restaurant, valet
- [x] Spawn point (tag `MB_Spawn`) and location zones (tag `MB_Zone`, attribute `LocationId`)
- [x] LocationService: server-side zone polling, `CurrentLocation` attribute, one-time discovery XP
- [x] Location title banner and "Discovered" toast
- [x] Playtest: spawn on Rodeo, discovery XP paid once per place, 69/69 tests
- [ ] Performance pass (1063 parts; check on a low-end device with the Device Simulator)
- [ ] Interior detail for shops (Phase 3 adds the job and LARP interactions)

## Phase 3: jobs, LARP opportunities, phone camera

- [x] Job framework (shifts, cooldowns, server-validated rewards): `Domain/Shift`, `JobService`
- [x] Valet job: stand prompt, client car at the curb, keys, park in a marked bay, paid per car
- [x] LARP opportunity framework (ids, requirements, cooldowns, catch risk): `Domain/Opportunity`, 9 opportunities
- [x] Phone shell (Camera, Wallet, Jobs) on the Input Action System (P / D-pad up / tap)
- [x] Photo mode: viewfinder hint, shutter (F / R2 / tap), server decides the shot; caught on the job = fired
- [x] Playtest: shift, too-fast park rejected, paid park, car photo, plaza photo, cooldown; 92/92 tests
- [ ] More jobs (dealership detailer, boutique stock, club door)
- [ ] Gamepad and phone emulator pass on the phone UI

## Phase 4 to 7

- [~] InstaLARP camera roll, publish, follower rewards, saved profile, same-server feed and preset captions; schema v2 migration (Studio test pending)
- [ ] InstaLARP stories, trending, sponsorships, notifications (custom text would need Roblox filtering)
- [ ] Inventory, rentals, watches, cars, clothing, leaderboards
- [ ] Polish, audio, performance, multiplayer and dupe testing
- [ ] Future destinations

## Known decisions and open items

- ConfigService live tuning: economy stays in `Config/` for now; overlay ConfigService for live values later.
- RTBF: keys use `User_<UserId>`. Register the `User_{UserId}` template in Creator Hub > Data Stores Manager when going live.
- Name and brands: "Maybach" and "Nobu" are real trademarks. Review the game name and in-game names before publishing.

