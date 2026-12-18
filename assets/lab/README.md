# LARPVILLE Asset Lab

A separate Studio place for designing and reviewing **one vehicle at a time**. A vehicle only goes into the main game after visual approval.

## Build
1. Open a new Baseplate in Studio. Never use the main place: the builder refuses to run in it.
2. Run `tools/BuildAssetLab.luau` in Edit mode, passing the sources of `lab/LabLighting.luau`, `lab/LabViews.luau` and `lab/LabCamera.client.luau`.
   - Studio cannot fetch localhost, so the sources go inline in the command.
3. Save the place yourself with File > Save to File, as `assets/lab/LARPVILLE_Asset_Lab.rbxl`. The file is not committed.

## Contents
- **Studio:** closed grey room with 9 ceiling softboxes and 2 wall strips, plus a 36-stud platform and a 5-stud scale pole.
- **Outdoor:** concrete pad at z = 200 with a stucco wall and hedge. It uses the main map's Beverly Hills sun.
- **Subject slots:** `AssetLab.<Studio|Outdoor>.Subject`.
  - Put the vehicle under review there, front to -Z.
  - Delete the grey `ScaleProxy` stand-in when you do.
- **Cameras:** `AssetLab.Cameras` holds 7 fixed views per pad: Front, Rear, Left, Right, Top, FrontThreeQuarter and RearThreeQuarter.

## Play controls (LabCamera)

| Key | Does |
|---|---|
| 1–7 | Fixed views |
| O | Orbit (right-drag to turn, wheel to zoom, Q/E to turn without a mouse) |
| 0 | Back to the player camera |
| L | Switch lighting between Studio and Outdoor |
| P | Switch the active pad |
