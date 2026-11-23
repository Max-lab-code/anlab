"""Zeichnet das Anlab-Logo (Wortmarke „anlab“, das l als Filmstreifen) als SVG.

Aufruf aus dem Projektordner: python3 scripts/anlab/design/logo.py
Schreibt labor/filmlabor/web/anlab-logo.svg (Wortmarke) und anlab-mark.svg (a + Streifen)
unter scripts/anlab/. Farbe: currentColor, die Perforation ist ausgestanzt (Maske).
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "labor" / "filmlabor" / "web"
W = 5  # Strichstärke; x-Höhe 20, Bogenradius 7,5 (Mittellinie)
G = f'fill="none" stroke="currentColor" stroke-width="{W}" stroke-linecap="round"'
HOLES = [-8, -3.2, 1.6, 6.4, 11.2, 16, 20.8]


def a(cx):
    return f'<circle cx="{cx}" cy="14" r="7.5"/><path d="M{cx + 7.5} 6.5V21.5"/>'


def n(x):
    return f'<path d="M{x} 21.5V14a7.5 7.5 0 0 1 15 0V21.5"/><path d="M{x} 6.5V21.5"/>'


def b(x):
    return f'<path d="M{x} -8V21.5"/><circle cx="{x + 7.5}" cy="14" r="7.5"/>'


def strip(x, mid):
    holes = "".join(f'<rect x="{x + dx}" y="{y}" width="1.9" height="2.4" rx=".5" fill="#000"/>'
                    for y in HOLES for dx in (1.1, 6))
    return (f'<mask id="{mid}"><rect x="{x - 1}" y="-12" width="11" height="37" fill="#fff"/>{holes}</mask>'
            f'<rect x="{x}" y="-10.5" width="9" height="34.5" rx="1.6" fill="currentColor" mask="url(#{mid})"/>')


def svg(view, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{body}</svg>\n')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    word = f'<g {G}>{a(10)}{n(27.5)}{a(74)}{b(91.5)}</g>{strip(50, "p")}'
    (OUT / "anlab-logo.svg").write_text(svg("-3 -13 115 40", word, "anlab"), "utf-8")
    mark = f'<g {G}>{a(10)}</g>{strip(27.5, "p")}'
    (OUT / "anlab-mark.svg").write_text(svg("-3 -13 43 40", mark, "anlab"), "utf-8")
    # Favicon: Zeichen in Cognac auf dunklem Quadrat
    fav = (f'<rect x="-3" y="-13" width="43" height="43" rx="9" fill="#131a22"/>'
           f'<g color="#b9733f" transform="translate(1.6 1.4) scale(.92)"><g {G}>{a(10)}</g>{strip(27.5, "p")}</g>')
    (OUT / "anlab-favicon.svg").write_text(svg("-3 -13 43 43", fav, "anlab"), "utf-8")
    print("ok:", OUT)


if __name__ == "__main__":
    main()
