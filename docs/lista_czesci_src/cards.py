"""Karty elementów stalowych do PDF: render z podświetleniem + rysunek elementu + liczba sztuk."""
RED = "#c0392b"
STEEL = "#8d8d92"


def _dim_h(x0, x1, y, text):
    return (f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{RED}" stroke-width="1.2"/>'
            f'<line x1="{x0 - 5}" y1="{y + 5}" x2="{x0 + 5}" y2="{y - 5}" stroke="{RED}" stroke-width="2"/>'
            f'<line x1="{x1 - 5}" y1="{y + 5}" x2="{x1 + 5}" y2="{y - 5}" stroke="{RED}" stroke-width="2"/>'
            f'<text x="{(x0 + x1) / 2}" y="{y - 6}" fill="{RED}" font-size="15" font-weight="700" '
            f'text-anchor="middle" font-family="Segoe UI,Arial">{text}</text>')


def _dim_v(x, y0, y1, text):
    cx, cy = x - 6, (y0 + y1) / 2
    return (f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y1}" stroke="{RED}" stroke-width="1.2"/>'
            f'<line x1="{x - 5}" y1="{y0 + 5}" x2="{x + 5}" y2="{y0 - 5}" stroke="{RED}" stroke-width="2"/>'
            f'<line x1="{x - 5}" y1="{y1 + 5}" x2="{x + 5}" y2="{y1 - 5}" stroke="{RED}" stroke-width="2"/>'
            f'<text x="{cx}" y="{cy}" fill="{RED}" font-size="13" font-weight="700" text-anchor="middle" '
            f'font-family="Segoe UI,Arial" transform="rotate(-90 {cx} {cy})">{text}</text>')


def tube(length, face, note, miter=(False, False), short=None):
    """Rura 40x60 z boku (poglądowo, nie w skali) + przekrój. face = widoczna wysokość boku (40 lub 60)."""
    h = 34 if face == 40 else 46
    w = 330
    # ucios 45°: krótszy bok u góry, długi (wymiar cięcia) u dołu; skos o wysokość boku
    tl = 20 + (h if miter[0] else 0)
    tr = 20 + w - (h if miter[1] else 0)
    poly = f"20,{40 + h} {20 + w},{40 + h} {tr},40 {tl},40"
    body = (f'<polygon points="{poly}" fill="{STEEL}" stroke="#222" stroke-width="1.5"/>'
            f'<line x1="{tl + (20 - tl) * 0.25}" y1="{40 + h * 0.25}" x2="{tr + (20 + w - tr) * 0.25}" y2="{40 + h * 0.25}" stroke="#b9b9be" stroke-width="2"/>'
            + _dim_v(14 + w + 22, 40, 40 + h, str(face)))
    if any(miter):
        body += (_dim_h(20, 20 + w, 40 + h + 22, f"{length} mm (długi bok)")
                 + _dim_h(tl, tr, 26, f"{short} (krótki bok)"))
        for on, x in ((miter[0], 20 + h + 14), (miter[1], 20 + w - h - 14)):
            if on:
                body += (f'<text x="{x}" y="{40 + h / 2 + 5}" font-size="13" font-weight="700" fill="#fff" '
                         f'text-anchor="middle" font-family="Segoe UI,Arial">45°</text>')
    else:
        body += _dim_h(20, 20 + w, 26, f"{length} mm")
    # przekrój 40x60 (60 poziomo dla 'face' 40, 40 poziomo dla 'face' 60)
    sw, sh = (60, 40) if face == 40 else (40, 60)
    k = 0.9
    x0, y0 = 410, 34
    sec = (f'<rect x="{x0}" y="{y0}" width="{sw * k}" height="{sh * k}" fill="{STEEL}" stroke="#222" stroke-width="1.5"/>'
           f'<rect x="{x0 + 2.5}" y="{y0 + 2.5}" width="{sw * k - 5}" height="{sh * k - 5}" fill="#fff" stroke="#555" stroke-width="0.8"/>'
           f'<text x="{x0 + sw * k / 2}" y="{y0 + sh * k + 16}" font-size="12" text-anchor="middle" '
           f'font-family="Segoe UI,Arial" fill="#333">przekrój {sw}×{sh}×2</text>')
    txt = (f'<text x="20" y="{40 + h + 24}" font-size="12" font-family="Segoe UI,Arial" fill="#555">{note}</text>')
    vb = 40 + h + (50 if any(miter) else 26)
    return f'<svg viewBox="0 0 500 {vb}" style="width:100%;display:block">{body}{sec}</svg><p class="dnote">{note}</p>'


def angle(arm, note):
    """Kątownik z boku (L) + szerokość 40."""
    k = 1.25 if arm == 100 else 1.6
    a, t = arm * k, 4 * k * 1.6
    x0, y0 = 50, 24
    path = (f'M{x0},{y0} L{x0 + t},{y0} L{x0 + t},{y0 + a - t} L{x0 + a},{y0 + a - t} '
            f'L{x0 + a},{y0 + a} L{x0},{y0 + a} Z')
    body = (f'<path d="{path}" fill="{STEEL}" stroke="#222" stroke-width="1.5"/>'
            + _dim_v(x0 - 12, y0, y0 + a, str(arm))
            + _dim_h(x0, x0 + a, y0 + a + 22, str(arm)))
    # widok z przodu: pasek szerokości 40
    bx = 270
    front = (f'<rect x="{bx}" y="{y0}" width="{40 * k}" height="{a}" fill="{STEEL}" stroke="#222" stroke-width="1.5"/>'
             + _dim_h(bx, bx + 40 * k, y0 + a + 22, "40")
             + f'<text x="{bx + 40 * k + 14}" y="{y0 + a / 2}" font-size="12" font-family="Segoe UI,Arial" fill="#333">grubość 4</text>')
    txt = f'<text x="20" y="{y0 + a + 50}" font-size="12" font-family="Segoe UI,Arial" fill="#555">{note}</text>'
    return f'<svg viewBox="0 0 500 {y0 + a + 34}" style="width:100%;display:block">{body}{front}</svg><p class="dnote">{note}</p>'


def plate(note):
    k = 0.9
    x0, y0 = 40, 26
    w, h = 140 * k, 100 * k
    strip = 45 * k
    body = (f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{STEEL}" stroke="#222" stroke-width="1.5"/>'
            f'<line x1="{x0}" y1="{y0 + strip}" x2="{x0 + w}" y2="{y0 + strip}" stroke="#eee" stroke-dasharray="5 4"/>'
            + "".join(f'<circle cx="{x0 + w * f}" cy="{y0 + strip / 2}" r="4" fill="#fff" stroke="#222"/>' for f in (0.2, 0.5, 0.8))
            + _dim_h(x0, x0 + w, y0 - 8, "140")
            + _dim_v(x0 + w + 22, y0, y0 + h, "100")
            + f'<text x="{x0 + w + 40}" y="{y0 + strip / 2 + 4}" font-size="12" font-family="Segoe UI,Arial" fill="#333">pas 45 mm pod drewnem: 3 otwory Ø6</text>'
            + f'<text x="{x0 + w + 40}" y="{y0 + strip + 30}" font-size="12" font-family="Segoe UI,Arial" fill="#333">pas 55 mm: spaw pod poprzeczką</text>')
    txt = f'<text x="20" y="{y0 + h + 26}" font-size="12" font-family="Segoe UI,Arial" fill="#555">{note}</text>'
    return f'<svg viewBox="0 0 500 {y0 + h + 10}" style="width:100%;display:block">{body}</svg><p class="dnote">{note}</p>'


CARDS = [
    ("1", "Słupek zewnętrzny nogi", 4, "324", "rura 40×60×2, dół 45°", "slupek_zew",
     tube(324, 40, "Pionowo: 40 w płaszczyźnie nogi, 60 w głąb. Dół 45° (ucios z płozą), góra 90°. "
          "Skos tnij na boku 40: rura leży bokiem 40 na stole piły, stół obrócony o 45°.",
          miter=(True, False), short=284),
     "2 na nogę, na końcach płozy. Długi bok na zewnątrz, sięga podłogi. Na nim leży poprzeczka. Lewy i prawy są takie same."),
    ("2", "Słupek środkowy nogi", 2, "284", "rura 40×60×2", "slupek_sr",
     tube(284, 40, "Pionowo: 40 w płaszczyźnie nogi, 60 w głąb. Cięcia 90° na obu końcach."),
     "1 na nogę, na środku płozy, pod belką środkową. Stoi na płozie, na nim leży poprzeczka."),
    ("3", "Płoza – dolna belka nogi", 2, "1040", "rura 40×60×2, oba końce 45°", "ploza",
     tube(1040, 40, "Na podłodze na płasko (60 w poziomie, 40 wysokości). Oba końce 45°, skos na boku 40 – "
          "1040 po spodzie, 960 po górze.", miter=(True, True), short=960),
     "1 na nogę. Końce na ucios z zewnętrznymi słupkami (z boku nie widać otworu rury); środkowy słupek stoi pośrodku."),
    ("3", "Poprzeczka – górna belka nogi", 2, "1410", "rura 40×60×2", "poprzeczka",
     tube(1410, 40, "Na płasko (60 w poziomie, 40 wysokości). Cięcia 90°. Wyznacza wnętrze ramy drewnianej."),
     "1 na nogę, leży na słupkach, wystaje 185 mm za płozę z każdej strony. Utnij dokładnie – rama drewniana dopasowana do niej."),
    ("4", "Belka środkowa (przykręcana)", 1, "1360", "rura 40×60×2", "belka",
     tube(1360, 40, "Na płasko, góra równo z górą poprzeczek. Cięcia 90°. Osobny element – NIE spawać do nóg."),
     "Między poprzeczkami obu nóg. Na każdym końcu 2 kątowniki 50 (karta 9), śruby M8×80 przez poprzeczkę. Utnij dokładnie – lepiej 1 mm krócej niż dłużej."),
    ("5", "Odcinek belki – noga przy stopach", 1, "330", "rura 40×60×2", "odc_nogi",
     tube(330, 40, "Na płasko, góra równo z górą poprzeczki. Cięcia 90°. Przyspawany do nogi."),
     "Na środku szerokości, od zewnętrznej ścianki poprzeczki nogi przy stopach do czoła ramy. Na końcu 2 kątowniki 50."),
    ("6", "Odcinek belki – noga przy wezgłowiu", 1, "200", "rura 40×60×2", "odc_wezgl",
     tube(200, 40, "Na płasko, góra równo z górą poprzeczki. Cięcia 90°. Przyspawany do nogi."),
     "Na środku szerokości, od zewnętrznej ścianki poprzeczki nogi przy wezgłowiu do czoła ramy. Na końcu 2 kątowniki 50."),
    ("7", "Kątownik 100×100", 12, "100 × 100 × 4, szer. 40", "kątownik lub gięty płaskownik 40×4", "kat100",
     angle(100, "8 szt.: jedno ramię spaw do poprzeczki, w drugim 2 otwory Ø6. 4 szt. narożne: 2 otwory Ø6 w każdym ramieniu. Przed spawaniem dowierć otwory pod wkręty wsporników listew (patrz „Mocowanie wsporników”)."),
     "8 przyspawanych przy końcach poprzeczek (po 2 z obu stron), przylegają do boków drewna. 4 luzem w narożnikach ramy drewnianej – 2 narożne przy wezgłowiu z ramieniem ok. 97 mm (bez luzu przy 100)."),
    ("8", "Kątownik 50×50", 8, "50 × 50 × 4, szer. 40", "kątownik lub gięty płaskownik 40×4", "kat50",
     angle(50, "4 szt. na belce środkowej: 2 otwory Ø9 pod M8, 17 i 37 mm od narożnika, na środku szerokości 40. 4 szt. na odcinkach 330/200: 2 otwory Ø6 pod wkręty."),
     "Po 2 na każdym końcu belki 1360 (śruby w poprzeczkę) i po 2 na końcach odcinków 330 i 200 (wkręty w czoło ramy)."),
    ("9", "Blacha pod końcem poprzeczki", 4, "140 × 100 × 5", "blacha 5 mm", "blacha",
     plate("Spaw pod końcem poprzeczki, 45 mm wystaje pod drewno – wkręty w górę w spód boku ramy."),
     "Po 2 na nogę, pod oboma końcami poprzeczki."),
]


def cards_html():
    out = []
    for i, (_, title, qty, dim, mat, img, drawing, where) in enumerate(CARDS, start=1):
        no = str(i)
        boxes = " ".join('<i class="box"></i>' for _ in range(qty))
        out.append(f'''<div class="card">
  <div class="card-head"><span class="no">{no}</span><span class="ttl">{title}</span>
    <span class="qty">{qty} szt.</span></div>
  <div class="card-body">
    <img src="el/el_{img}.png" alt="">
    <div class="card-info">
      <div class="big">{dim}{" mm" if dim.isdigit() else ""}</div>
      <div class="mat">{mat}</div>
      <div class="where">{where}</div>
      <div class="cut">Pocięte / zrobione: {boxes}</div>
    </div>
  </div>
  <div class="card-draw">{drawing}</div>
</div>''')
    return "\n".join(out)
