"""Rzuty łóżka z wymiarami jako SVG (z bed.json: obrys każdej części w mm)."""
import json
import sys

S = sys.argv[1]
parts = json.load(open(S + "/bed.json", encoding="utf-8"))
P = {p["n"]: p for p in parts}

FILL = {"Wenge": "#6b5647", "Stal_czarna": "#3b3b3f", "Sosna_stelaz": "#e2cba3",
        "Sklejka": "#cfae84", "SAMLA": "#e8f0f7", "Kolka": "#1e1e1e", "Materac": "#f4f2ec"}
EDGE = {"Stal_czarna": "#000", "Kolka": "#000"}
TXT = 34      # wysokość tekstu wymiaru [mm modelu]
SW = 2.2      # grubość linii obrysu


def rect(view, p):
    lo, hi = p["lo"], p["hi"]
    if view == "top":
        return lo[0], hi[0], lo[1], hi[1], hi[2]
    if view == "front":       # od strony stóp: x w prawo, z w górę, daleko = duże y
        return lo[0], hi[0], lo[2], hi[2], -(lo[1] + hi[1]) / 2
    if view == "side":        # z prawego boku: y w prawo (wezgłowie po prawej), daleko = małe x
        return lo[1], hi[1], lo[2], hi[2], (lo[0] + hi[0]) / 2


def hull(pts):
    """Otoczka wypukła punktów 2D (monotone chain)."""
    pts = sorted(set(pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def outline(view, p):
    """Obrys w rzucie: wielokąt dla rur ciętych pod 45° (front/bok), inaczej None (prostokąt)."""
    if "pts" not in p or view == "top":
        return None
    i, j = (0, 2) if view == "front" else (1, 2)
    return hull([(q[i], q[j]) for q in p["pts"]])


class Drawing:
    def __init__(self, view, sel, pad=(260, 260, 260, 260)):
        boxes = lambda p: [dict(p, lo=lo, hi=hi) for lo, hi in p.get("boxes", [(p["lo"], p["hi"])])]
        self.items = sorted((rect(view, b) + (b,) for p in parts if sel(p) for b in boxes(p)),
                            key=lambda r: r[4])
        self.view = view
        self.u0 = min(r[0] for r in self.items) - pad[0]
        self.u1 = max(r[1] for r in self.items) + pad[1]
        self.v0 = min(r[2] for r in self.items) - pad[2]
        self.v1 = max(r[3] for r in self.items) + pad[3]
        self.out = []

    def X(self, u):
        return u - self.u0

    def Y(self, v):
        return self.v1 - v

    def dim_h(self, a, b, v, text=None, ext_from=None):
        """Wymiar poziomy od a do b na wysokości v; ext_from = skąd linie pomocnicze."""
        t = text or f"{round(b - a)}"
        o = self.out
        for u in (a, b):
            if ext_from is not None:
                o.append(f'<line x1="{self.X(u)}" y1="{self.Y(ext_from)}" x2="{self.X(u)}" y2="{self.Y(v) + (18 if v < ext_from else -18)}" class="ext"/>')
            o.append(f'<line x1="{self.X(u) - 12}" y1="{self.Y(v) + 12}" x2="{self.X(u) + 12}" y2="{self.Y(v) - 12}" class="tick"/>')
        o.append(f'<line x1="{self.X(a) - 20}" y1="{self.Y(v)}" x2="{self.X(b) + 20}" y2="{self.Y(v)}" class="dim"/>')
        o.append(f'<text x="{self.X((a + b) / 2)}" y="{self.Y(v) - 10}" class="t">{t}</text>')

    def dim_v(self, a, b, u, text=None, ext_from=None):
        t = text or f"{round(b - a)}"
        o = self.out
        for v in (a, b):
            if ext_from is not None:
                o.append(f'<line x1="{self.X(ext_from)}" y1="{self.Y(v)}" x2="{self.X(u) + (18 if u > ext_from else -18)}" y2="{self.Y(v)}" class="ext"/>')
            o.append(f'<line x1="{self.X(u) - 12}" y1="{self.Y(v) + 12}" x2="{self.X(u) + 12}" y2="{self.Y(v) - 12}" class="tick"/>')
        o.append(f'<line x1="{self.X(u)}" y1="{self.Y(a) + 20}" x2="{self.X(u)}" y2="{self.Y(b) - 20}" class="dim"/>')
        cx, cy = self.X(u) - 10, self.Y((a + b) / 2)
        o.append(f'<text x="{cx}" y="{cy}" class="t" transform="rotate(-90 {cx} {cy})">{t}</text>')

    def label(self, u, v, text, anchor="middle", size=1.0, fill="#333"):
        self.out.append(f'<text x="{self.X(u)}" y="{self.Y(v)}" class="lbl" text-anchor="{anchor}" '
                        f'style="font-size:{TXT * size}px;fill:{fill}">{text}</text>')

    def svg(self, width_mm):
        w, h = self.u1 - self.u0, self.v1 - self.v0
        body = []
        for u0, u1, v0, v1, _, p in self.items:
            m = p["m"]
            poly = outline(self.view, p)
            if poly:
                pts = " ".join(f"{self.X(u):.1f},{self.Y(v):.1f}" for u, v in poly)
                body.append(f'<polygon points="{pts}" fill="{FILL.get(m, "#ddd")}" '
                            f'stroke="{EDGE.get(m, "#222")}" stroke-width="{SW}"/>')
                continue
            body.append(f'<rect x="{self.X(u0)}" y="{self.Y(v1)}" width="{u1 - u0}" height="{v1 - v0}" '
                        f'fill="{FILL.get(m, "#ddd")}" stroke="{EDGE.get(m, "#222")}" stroke-width="{SW}"/>')
        style = (f"<style>.dim{{stroke:#c0392b;stroke-width:2.4}}.tick{{stroke:#c0392b;stroke-width:4}}"
                 f".ext{{stroke:#c0392b;stroke-width:1.4;stroke-dasharray:10 8}}"
                 f".t{{font:600 {TXT}px Segoe UI,Arial;fill:#c0392b;text-anchor:middle}}"
                 f".lbl{{font:{TXT}px Segoe UI,Arial;fill:#333}}</style>")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" '
                f'style="width:{width_mm}mm;height:auto;display:block">{style}{"".join(body)}{"".join(self.out)}</svg>')


steel = lambda p: p["m"] == "Stal_czarna" and not p["n"].startswith("Katownik_rog")   # narożne luzem - przy drewnie
no_room = lambda p: True
no_mattress = lambda p: p["m"] != "Materac"
out = {}

# ---------- A1: całe łóżko od strony stóp
d = Drawing("front", no_mattress, pad=(120, 520, 260, 120))
d.dim_h(-795, 795, -150, ext_from=0)
d.dim_h(-520, 520, -70, "1040 (płoza)", ext_from=0)
right = 795
d.dim_v(0, 324, right + 110, ext_from=right)
d.dim_v(324, 414, right + 110, ext_from=right)
d.dim_v(0, 688, right + 240, "688 (materac)", ext_from=right)
d.dim_v(0, 774, right + 370, "774 (wezgłowie)", ext_from=right)
d.label(0, 560, "otwór 1410 × 270 (za materacem, od strony ściany)", size=0.9)
d.label(0, 737, "wezgłowie – górna belka", size=0.8, fill="#fff")
d.label(0, 355, "czoło ramy przy stopach", size=0.8, fill="#fff")
out["A1"] = d.svg(150)

# ---------- A2: całe łóżko z prawego boku (wezgłowie po prawej)
d = Drawing("side", no_mattress, pad=(120, 260, 300, 120))
d.dim_h(-1095, 1095, -200, ext_from=0)
d.dim_h(-1095, -645, -90, "450", ext_from=0)
d.dim_h(-645, 775, -90, "1420 (osie nóg)", ext_from=0)
d.dim_h(775, 1095, -90, "320", ext_from=0)
d.dim_v(0, 324, 1095 + 110, ext_from=1095)
d.dim_v(0, 774, 1095 + 200, ext_from=1095)
out["A2"] = d.svg(175)

# ---------- A3: rzut z góry bez materaca
d = Drawing("top", no_mattress, pad=(300, 120, 300, 120))
d.dim_h(-795, 795, -1095 - 200, ext_from=-1095)
d.dim_h(-705, 705, -1095 - 90, "1410 (wnętrze)", ext_from=-1005)
d.dim_v(-1095, 1095, -795 - 200, ext_from=-795)
d.dim_v(-1005, 1005, -795 - 90, "2010 (wnętrze)", ext_from=-705)
d.label(0, 1095 + 30, "wezgłowie", size=0.9)
out["A3"] = d.svg(118)

# ---------- B1: stal z góry
d = Drawing("top", steel, pad=(330, 330, 300, 150))
d.dim_h(-705, 705, -1005 - 170, "1410 (poprzeczka)", ext_from=-675)
d.dim_h(-520, 520, -1005 - 70, "1040 (płoza, pod poprzeczką)", ext_from=-675)
x = 705 + 120
d.dim_v(-1005, -675, x, "330", ext_from=30)
d.dim_v(-675, -615, x, "60", ext_from=705)
d.dim_v(-615, 745, x, "1360 (belka przykręcana)", ext_from=30)
d.dim_v(745, 805, x, "60", ext_from=705)
d.dim_v(805, 1005, x, "200", ext_from=30)
d.dim_v(-1005, 1005, x + 160, "2010 (wnętrze ramy drewnianej)")
d.dim_v(-645, 775, -705 - 120, "1420 osie", ext_from=-705)
d.label(0, -1005 - 260, "strona stóp", size=0.9)
d.label(0, 1005 + 60, "wezgłowie", size=0.9)
out["B1"] = d.svg(120)

# ---------- B2: noga (zespół A) od strony stóp
leg = lambda p: steel(p) and (("nogi" in p["n"] and "srodek" not in p["n"]) or p["n"] == "Stal_srodek_1"
                              or p["n"].startswith("Katownik_czolo_nogi") or p["n"].startswith("Katownik_srodek_nogi"))
d = Drawing("front", leg, pad=(260, 380, 320, 230))
d.dim_h(-705, 705, 364 + 120, "1410", ext_from=364)
d.dim_h(-520, 520, -180, "1040", ext_from=0)
d.dim_h(-520, -480, -80, "40", ext_from=0)
d.dim_h(-480, -20, -80, "460", ext_from=0)
d.dim_h(-20, 20, -80, "40", ext_from=0)
d.dim_h(20, 480, -80, "460", ext_from=0)
d.dim_h(480, 520, -80, "40", ext_from=0)
r = 705 + 90
d.dim_v(0, 324, r + 85, "324 (słupek zewn.)", ext_from=520)
d.dim_v(40, 324, -705 - 90, "284 (słupek środkowy)", ext_from=-20)
d.dim_h(-480, 480, 40 + 70, "960 (płoza u góry)", ext_from=40)
d.dim_v(324, 364, r, ext_from=705)
d.dim_v(0, 364, r + 190, "364")
out["B2"] = d.svg(170)

# ---------- B3: stal z prawego boku
d = Drawing("side", steel, pad=(150, 260, 250, 160))
d.dim_h(-1005, -675, 364 + 100, "330", ext_from=364)
d.dim_h(-675, -615, 364 + 100, "60", ext_from=364)
d.dim_h(-615, 745, 364 + 100, "1360", ext_from=364)
d.dim_h(745, 805, 364 + 100, "60", ext_from=364)
d.dim_h(805, 1005, 364 + 100, "200", ext_from=364)
d.dim_h(-645, 775, -110, "1420 (osie nóg)", ext_from=0)
d.dim_v(0, 364, 1005 + 110, ext_from=1005)
d.label(-840, 150, "noga przy stopach", size=0.85)
d.label(600, 150, "noga przy wezgłowiu", anchor="end", size=0.85)
out["B3"] = d.svg(175)

html = open(S + "/lista.html", encoding="utf-8").read()
sys.path.insert(0, S)
from cards import cards_html
html = html.replace("{{CARDS}}", cards_html())
for k, v in out.items():
    html = html.replace("{{" + k + "}}", v)
open(S + "/lista_out.html", "w", encoding="utf-8").write(html)
print("OK", {k: len(v) for k, v in out.items()})
