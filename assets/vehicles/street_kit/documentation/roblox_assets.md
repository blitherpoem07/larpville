# Street kit: Roblox Model assets

Uploaded 2026-12-17 through Open Cloud as `Model` assets, with the user's approval. All 7 came back Approved.

| Car | Model asset id |
|---|---|
| sunline_cab | 104537976538856 |
| pacific_hatch | 71524837640286 |
| marlowe_es | 137214224056752 |
| halden_cruiser | 107662652646987 |
| orsini_strada | 118429756005875 |
| kessler_vento | 139224586661683 |
| velmont_aria | 101215263188096 |

## In Studio
- The templates live in `ServerStorage.MB_CarModels/<carId>`. They are part of the place, not Rojo, so the place must be saved.
- Each template has 6 MeshParts (Body, Glass, Trim, Chrome, Light, Tail) and was recoloured in Studio after insert.
  - Body gets the car's `Cars.luau` colour.
  - Light is SmoothPlastic. Neon glared at street distance.
  - Tail is Neon red.
- `CarIndexService.assign` clones the template for the rolled car, scales it to the spot's box length and sits it on the box floor, front to -Z.
- The box parts stay as invisible collision.
- A missing template falls back to the old painted box. `velmont_sovereign_600` (MansionCar) still does.
