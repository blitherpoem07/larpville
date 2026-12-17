# MAYBACHS BOUNCING

Open-world luxury satire for Roblox. Players spawn broke in Beverly Hills, work normal jobs,
and use those jobs to stage fake luxury lifestyles for InstaLARP.

## Toolchain

Pinned in `rokit.toml` (Rojo, Selene, StyLua). Install once with [Rokit](https://github.com/rojo-rbx/rokit), then:

```
rokit install
rojo serve            # then Studio > Plugins > Rojo > Connect
stylua src tests      # format
selene src tests      # lint
rojo build -o build/place.rbxl
```

Rojo owns **code only** (`src/*`, `tests/`). Studio owns the world (Workspace, Lighting, terrain).
`servePlaceIds` locks syncing to the dev place `134364109757759`.

## Layout

| Path | Studio location | Contents |
|---|---|---|
| `src/shared` | `ReplicatedStorage.Shared` | Config (data only), Progression math, Remotes list, UI Theme, Util |
| `src/server` | `ServerScriptService.Server` | `Main.server.luau` (only server Script), `Services/`, `Domain/` (pure logic), `Data/` |
| `src/client` | `StarterPlayerScripts.Client` | `Main.client.luau` (only client Script), `Controllers/` |
| `tests` | `ServerStorage.UnitTest` | Unit test harness and cases |

Boot is two-phase: every service `init()` (no yields, no remotes), then remotes are created,
then every service `start()`.

## Rules

- The server owns money, XP, inventory. Clients send intent only.
- Player data is written only by `PlayerDataService.update()`.
- Every client to server remote goes through `SecurityService.connect` (rate limit, shape, busy lock).
- Tunable numbers live in `src/shared/Config`, never in services.
- New behavior starts with a failing unit test.

## Tests

Start Play in Studio, then in the server command bar:

```lua
require(game.ServerStorage.UnitTest.RunUnitTest)()
```

Studio-only dev hooks (never created on live servers):

```lua
game.ServerStorage.MB_Dev:Invoke("grantCash", userId, 100)
game.ServerStorage.MB_Dev:Invoke("grantXP", userId, 300)
```

Test saves: set the `TestProfileKey` attribute on ServerStorage (for example `fresh1`) to play on
`TEST_fresh1_<UserId>` instead of the real save. Studio only. Clear it when done.

See `docs/CHECKLIST.md` for phase progress.
