---
name: bed-design-spec
description: "Floating bed 140x200 design: requirements, decisions v1-v3, current state and open points"
metadata:
  node_type: memory
  type: project
  originSessionId: 6c9f9da9-cad5-4a26-9dc1-23f9cd3e8b5a
  modified: 2026-12-17T18:44:17.800Z
---

Requirements given by the user on 2026-12-16:
- Mattress 140×200. Style: floating bed ("łóżko lewitujące"), LED strip underneath.
- Frame from 90×90 mm wooden beams, with an inner rebate of about 40×40 mm in the top inner edge that the mattress sits in (user drew an L-profile sketch).
- Slatted base (Lattenrost) from wooden slats, e.g. 20×30 mm.
- Metal legs in the style of holz4home "Massivholzbett Metall 140x200" (black steel trapezoid frames set back under the bed; reference image docs/H4H463.4Cover.avif).
- Legs must not be visible when standing about 1–2 m from the bed.
- Under the bed: IKEA SAMLA 45 l boxes (56×39×28 cm), 4 or ideally 6, on two pull-out platforms with castors. So the frame underside sits at 28 + 10 = 38 cm above the floor.
- The other reference photos in docs/ show low floating beds with LED glow underneath.

Changes the user decided on 2026-12-16 (v2): no rebate, solid 90×90 wooden frame; the wooden middle beam and cross beams are replaced by welded steel tube 40×60 (all steel parts are 40×60 tube); 4 SAMLA boxes instead of 6, so they sit further from the edge and stay hidden.

v3 (2026-12-16): the trapezoid's top bar is the cross tube itself (slants welded straight to it). The user ruled out screwing the bed to the floor or wall. Stability must come from a wider trapezoid instead, even if the legs become visible from closer (bottom bar 1000 mm, foot leg 450 mm from the edge; tips at about 170–185 kg on the edge).

Current state (2026-12-16, merged into main at 1a13b08 and pushed; branch model-lozka deleted): outer 1585×2185, wood 350–440, slats 380–400, mattress top 600; legs at 450 mm (foot) and 200 mm (head) from the edges. Every part is its own object under a parent empty (Rama_drewniana, Rama_stalowa, Noga_stal_*, Stelaz_listwy); the user asked for this so a click selects a single tube. Each part has a custom property wymiar_mm.

v4 (2026-12-17, the user edited 3.blend by hand and Claude finished it there; scripts/build_bed.py is now OUT OF DATE, and 3.blend is the source of truth; on 2026-12-17 the user also confirmed that the legs stay off-centre, 450 mm from the foot edge and 200 mm from the head/wall edge): the steel side and end rails were removed. Wood frame bottom is at 326 mm. The cross tubes lie flat (60 deep × 40 high, 1405 long, between the wood sides, bottom flush with the wood). At each of the 4 cross-tube/wood joints there is a 100×140×5 plate (Uchwyt_*) under the wood and the tube end. Slat support battens 30×20 run along the inner face of each wood side, in 3 pieces per side (329 / 1476 / 79). The middle beam now runs only between the cross tubes (1476), plus a 79 mm stub to the head rail.

v6 (2026-12-17, file 4.blend; this REPLACES v5): the user went back to slats lying ON the cross tubes. Slat bottom is at 366, level with the top of the cross tubes. The middle beam is 3 flat pieces (60 wide × 40 high) whose top is level with the cross tubes at 366. Battens 50×30 sit at 336–366, inside the wood, running from the end rails to the cross-tube faces (329 / 1476 / 79). Slats: 24 pcs of 48×24, one of them centred on each cross tube, gaps 35–37 mm. Mattress 390–690. Platforms are back on 50 mm castors (SAMLA top 348, 18 mm below the slats). On 2026-12-17 scripts/build_bed.py was brought up to date with 4.blend, checked headless with --factory-startup (differences ≤ 0.5 mm, except the leg slants: their top now ends at the cross-tube underside, 6 mm higher). Later on 2026-12-17 the slanted legs were replaced by vertical posts to make cutting and welding easier: each leg is a runner 1040 plus 4 posts of 286 at x ±500 and ±167, all cuts at 90°. Stability is unchanged because the runner sets the footprint. Done in both 4.blend and the script. The mattress clearance FIT was raised from 5 to 10 mm (the mattress is exactly 1400 wide, and a fitted sheet needs room on the sides). Now the inner frame is 1410×2010, the outer 1590×2190, slats 1400, cross tubes 1410, legs at -645 and +895. This was applied by running the script in the live 4.blend, so the script and the scene match. Rejected on 2026-12-17: lowering the slat base 10 mm to bring the batten bottom flush with the wood. It would have pushed the middle beam below the cross tubes and left SAMLA only 8 mm, so the change was undone right away. The LED strip, floor and camera that the user removed are behind ADD_LED, ADD_FLOOR and ADD_CAMERA, all False. Below is the superseded v5:
v5 (2026-12-17): the slat top is flush with the top of the flat cross tubes (366 mm), so the mattress also rests on the cross tubes. The user chose to keep the cross tubes flat even though the battens then hang 14 mm below the wood. Slats: 22 pcs of Hornbach Konsta spruce batten 48×24, 1395 long, gaps 30–37 mm, with the cross tubes counted as slats in the spacing. Battens: Hornbach Latte S10 50×30 laid flat, top 342, cut short at the joint plates (289 / 1396 / 39 per side). Middle beam: 3 pieces (329 / 1476 / 79), top 342. Mattress 30 cm: 366–666. The platforms were lowered 20 mm (castors 30 mm, platform 30–48, SAMLA 48–328), which leaves 14 mm below the slats.

Next session (the user said "continue tomorrow"): ask the user to start the MCP server in Blender, open the latest .blend (4.blend as of 2026-12-17; the user saves each new variant as the next numbered file, and 3.blend holds the rejected v5), then go through the open points.

Open points: the last middle-beam piece is only 46 mm (move the head cross tube 4–5 cm, or set it against the end rail; the user has not chosen); LED colour not chosen; the new references docs/image7.avif and docs/image21.avif have not been viewed yet.

**Why:** these define the model; the user wants a build-ready design, not only a visualization (cut list implied by the beam and slat sizes).
**How to apply:** parametric script scripts/build_bed.py rebuilds the model in Blender; change parameters there. See [[blender-mcp-setup]].
