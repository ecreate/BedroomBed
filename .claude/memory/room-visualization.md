---
name: room-visualization
description: "Stage 2 (started 2026-12-17): bedroom from docs/room photos modelled around the bed + three.js viewer artifact; current state, progress and next steps"
metadata:
  node_type: memory
  type: project
  originSessionId: 81828ab4-5491-429a-87b7-0c490ede76a7
  modified: 2026-12-17T20:11:36.314Z
---

Stage 2 of the project, started 2026-12-17: an interactive three.js visualization of the user's bedroom with the new bed (from 5.blend). It must work on a PC (mouse, touchpad) and on a phone (touch).

**Progress as of 2026-12-17 evening:** working, and the user has iterated on it 6 times. The artifact is at version 1797967305-9976 (2026-12-21: crosswise platforms, 20 slats, bed at 688).
**Committed and pushed:** 183a7fd (2026-12-17): scripts, web/ and memory. 6.blend (saved by the user 2026-12-17) holds the full scene: the bed in wenge, the room with the chimney, and Cezary. It is the latest file; export with `blender -b 6.blend --python scripts/export_web.py`.

**Artifact:** "Sypialnia z łóżkiem lewitującym", slug 193e55d1-bbdf-4485-aa26-4105b518051d, https://claude.ai/artifact/47oBBDDdN2ZpD1Z5vLj35E (read=owner). To republish:
1. Run `blender -b 9.blend --python scripts/export_web.py` (latest file 9.blend; or a copy saved from the live scene if it has unsaved changes).
2. Call publish_files with web/index.html and web/sypialnia.json, base_version set to the last published version.

For a local check, serve web/ with Blender's Python http.server on 127.0.0.1:8765 and open it in Chrome. Switch views with JS .click(): coordinate clicks missed because the window scale differs.

**Pipeline:**
- **Room:** scripts/build_room.py builds the "Sypialnia" collection (root empty "Sypialnia_pokoj") and the "Pies" collection around the bed. The bed sits at 0,0 with its head at +Y. Room coordinates are u (from the window wall), v (from the head wall) and z, in mm.
- **Export:** scripts/export_web.py exports the Lozko, Sypialnia and Pies collections to GLB, then converts that into glTF JSON with a base64 buffer (web/sypialnia.json), because the artifact server rejects .glb. Iterate over a list() of collection objects: toggling hide while iterating skips objects.
- **Page:** web/index.html uses three@0.170.0 from jsdelivr via an importmap and rebuilds a GLB in memory from the JSON.
  - Textures are drawn in canvas: floor tiles, walnut, blinds.
  - Lights are RectAreaLights placed from "Swiatlo_*" empties (extras sw_w, sw_h, sw_moc), plus a soft-shadow SpotLight.
  - Clicking a part shows its name and its wymiar_mm or opis.
  - View buttons: Od drzwi, Od okna, Z łóżka, Z góry. Above the ceiling, the soffit and hallway hide.
  - Visibility toggles: Łóżko, Materac (t-mat, on by default; finds the "Materac" node inside the bed group), Pokój, Cezary (the dog's name; button id t-dog). **Default is the bed only**; when the room is hidden, a shadow-catcher plane is shown. State is kept via claude.hot.

**Room content (decided with the user):**
- **Window wall:** triple window with day-night blinds, a sill and a radiator. The exercise station (atlas, simplified, on a mat) is in the corner by the head wall, ATLAS_U 600 (moved 20 cm toward the window).
- **Head wall:** blank. In the corner by the wardrobe wall there is a CHIMNEY (object "Komin", WARD_D 600 deep from the side wall × WARD_START 250 along it). Its face is flush with the wardrobe front, so the wardrobe stands in a recess between the chimney and the door. The corner zigzag shelf (9 quarter-circle shelves, 10 panels alternating between walls, pegs) hangs in the corner between the head wall and the side of the chimney.
- **Wardrobe wall:** wardrobe of modules 100 + 50 + 100 cm (5 doors, 3 long black handles), starting 250 from the head wall; then a pier with a switch; then the door to the hallway at 2950–3750.
- **Foot wall:** a dresser in 3 parts with 4 drawers each (total width still estimated at 1600).
- **Removed at the user's request:** small items, the IKEA plastic tower, the nightstand behind the old mattress, and the small 2-drawer chest.
- **Ceiling:** a soffit on the window and dresser walls with an LED strip on its inner edge, and a linear LED across the ceiling.
- **Floor:** darker brown wood-look tiles.
- **Bed:** BED_U 2070, i.e. the old 180 mattress axis moved 10 cm toward the window. About 635 mm is left to the wardrobe (room widened 4000→4100) and about 1260 to the dresser.
- **Dog:** a stylized cream Pomeranian made of ellipsoids, sitting on the mattress toward the foot.

**Open / next:**
- All room dimensions are ESTIMATED from photos (room 4100×3950×2600, widened by 10 cm at the user's request so the wardrobe gap is 635). Ask the user for real measurements: room, wardrobe wall up to the door, window position, dresser width (3 parts: 53 or 80 cm each?).
- Commit and push stage 2 when the user asks.

Related: [[bed-design-spec]], [[script-update-milestones]].

**Export source (since 2026-12-17):** the room scene lives only in the live Blender (5.blend is not resaved). To export, first save a copy from the live scene with `bpy.ops.wm.save_as_mainfile(filepath=$CLAUDE_JOB_DIR/tmp/export_src.blend, copy=True)`, then run export_web.py on that copy.

**Hosting outside Claude (user asked 2026-12-17):** upload both web/index.html and web/sypialnia.json to the same folder and serve them over http(s); file:// cannot fetch the JSON. three.js comes from the jsdelivr CDN, so viewers need internet access. It works on phones. Outside Claude, `window.claude.hot` is absent, so the camera state just isn't remembered.
