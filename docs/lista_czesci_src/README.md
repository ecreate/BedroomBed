# Źródła docs/lista_czesci.pdf

Pliki w tym folderze, w kolejności użycia:

1. `dump.py` zapisuje obrysy części z .blend do bed.json:
   `blender -b 7.blend --python dump.py -- <folder>/bed.json`
2. `render_steel.py` renderuje widok stali do stal.png:
   `blender -b 7.blend --python render_steel.py -- <folder>/stal.png`
3. `drawings.py` generuje rzuty z wymiarami i wstawia je do lista.html, wynik to lista_out.html:
   `python drawings.py <folder>`
   Folder musi zawierać bed.json, lista.html i stal.png.
4. Na koniec drukuje się PDF:
   `chrome --headless=new --no-pdf-header-footer --print-to-pdf=lista_czesci.pdf lista_out.html`

Wymiary na rysunkach (linie wymiarowe) są wpisane ręcznie w drawings.py.
Po zmianie projektu trzeba je sprawdzić.
