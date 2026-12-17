# First playable loop — Studio acceptance checklist

This branch adds the missing connection from the existing camera to InstaLARP.
It doesn't replace Claude's map or car models. It keeps the existing black/gold UI
theme and server-side economy. Posts contain preset gameplay records, not literal
screenshots. The feed is current-server only and refreshes on request.

## Run
1. Keep any local changes safe; use this branch in a separate clean checkout if needed.
2. Open the dev place and connect Rojo to the branch (`rojo serve`).
3. In Edit mode, set ServerStorage's `TestProfileKey` attribute to `social1`.
   Do not load or migrate your production profile while testing.
4. Start Play and run the server command bar test suite:
   `require(game.ServerStorage.UnitTest.RunUnitTest)()`

## First five minutes
- [ ] Spawn in Beverly Hills; cash starts at $250 and phone opens with P or Phone button.
- [ ] Phone > Jobs describes the valet stand outside Kazu. Clock in using the prompt.
- [ ] Take a client's keys, then walk to the bay and park on the job prompt. One task pays $45 and 12 XP (plus any existing rank rewards).
- [ ] Travel to the fountain plaza. Phone > Camera; see the opportunity hint.
  Press F or tap the shutter. The camera toast explains how to publish.
- [ ] Exit camera; open Phone > InstaLARP > Roll. A fountain draft shows +10 followers.
- [ ] Press Publish. Followers rise by 10, draft disappears, Profile contains the post.
  Cash/XP/clout don't change when publishing. Wallet shows the same follower count.
- [ ] Repeat at another location or wait for the existing cooldown.
- [ ] Use Studio Start Server with two clients; refresh Feed on the second client.
  It shows the first player's post, but never their private draft.
- [ ] Try sending a duplicate publish, a nonexistent draft ID, bad timestamp,
  and extra arguments; no additional reward.
- [ ] Save/rejoin using your test key (API access must be enabled for persistence).
  Confirm published posts, followers, and drafts survive.
- [ ] Device Simulator: open phone at small resolution; check tabs, scrolling, touch/
  gamepad selection, buttons and narrow text. Inspect Output for errors.

## Deployment
The profile shape has advanced from v1 to v2. Existing v1 cash, photos and progress
are preserved on migration. Do not deploy to the live place or migrate real saves
until the Studio tests pass and old server versions are shut down. Older servers
intentionally refuse profiles written by a newer version. This is a draft branch,
not a production release.

## Scope
No real-world posting, uploaded images, custom captions, trading or monetary
payouts are added. Followers and cash are fictional in-game stats. The current
job and existing discovery/XP/rank systems remain intact.
