---
name: bed-design-spec
description: "Floating bed 140x200 design: requirements, decisions v1-v3, current state and open points"
metadata:
  node_type: memory
  type: project
  originSessionId: 6c9f9da9-cad5-4a26-9dc1-23f9cd3e8b5a
  modified: 2026-12-16T19:28:41.010Z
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

Current state (2026-12-16, commit 049a220 on branch model-lozka): outer 1585×2185, wood 350–440, slats 380–400, mattress top 600; legs at 450 mm (foot) and 200 mm (head) from the edges. Every part is its own object under a parent empty (Rama_drewniana, Rama_stalowa, Noga_stal_*, Stelaz_listwy); the user asked for this so a click selects a single tube. Each part has a custom property wymiar_mm.

Open points: the last middle-beam piece is only 46 mm (move the head cross tube 4–5 cm, or set it against the end rail; the user has not chosen); LED colour not chosen; the new references docs/image7.avif and docs/image21.avif have not been viewed yet.

**Why:** these define the model; the user wants a build-ready design, not only a visualization (cut list implied by the beam and slat sizes).
**How to apply:** parametric script scripts/build_bed.py rebuilds the model in Blender; change parameters there. See [[blender-mcp-setup]].
