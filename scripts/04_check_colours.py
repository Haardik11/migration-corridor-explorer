"""
Step 4: check the page's colour scales for colour-vision deficiency.

Run from the repository root:  python scripts/04_check_colours.py
Writes colour_check.txt.

The colours are read straight from the CSS tokens in site/index.html (light and dark themes),
so this check always tests what the page really uses. Each colour is passed through the
Machado, Oliveira and Fernandes (2009) simulation matrices at full severity for protanopia,
deuteranopia and tritanopia, and the difference between two colours is measured as the
distance in the OKLab colour space x 100 (about 2 = just noticeable, 8+ = easy to tell apart).

What is checked:
  * region colours: every pair of neighbouring arcs in the chord diagram (the order they sit
    around the circle). Eight hues cannot all be told apart under every deficiency, so the
    page never relies on region colour alone: every arc carries its name, and the closest
    non-neighbouring pair is printed for information only.
  * net balance (red-blue, 9 classes) and share of women (purple-orange, 5 classes):
    the two ends of each scale, and the two classes either side of the grey midpoint
"""
import re
import sys
from itertools import combinations

HTML = "site/index.html"
OUT = "colour_check.txt"
GOOD, FLOOR = 8.0, 6.0

# Machado et al. (2009), severity 1.0, applied to linear RGB
CVD = {
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklab(rgb):
    r, g, b = rgb
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (max(v, 0) ** (1 / 3) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def simulate(hexcol, kind):
    rgb = [lin(int(hexcol[i:i + 2], 16)) for i in (1, 3, 5)]
    if kind != "normal":
        mtx = CVD[kind]
        rgb = [min(1, max(0, sum(mtx[r][k] * rgb[k] for k in range(3)))) for r in range(3)]
    return oklab(rgb)


def delta(a, b, kind):
    p, q = simulate(a, kind), simulate(b, kind)
    return 100 * sum((x - y) ** 2 for x, y in zip(p, q)) ** 0.5


def tokens(block):
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))


html = open(HTML, encoding="utf-8").read()
light = tokens(html[html.index(":root {"):html.index("@media (prefers-color-scheme: dark)")])
dark = tokens(html[html.index(':root[data-theme="dark"]'):html.index("html, body")])
KINDS = ["normal", "protan", "deutan", "tritan"]

rows, worst = [], {}
def check(theme, label, a, b, toks, info=False):
    ds = [delta(toks[a], toks[b], k) for k in KINDS]
    m = min(ds)
    verdict = "info" if info else "ok" if m >= GOOD else "floor" if m >= FLOOR else "LOW"
    rows.append(f"{theme:<5} {label:<44} {toks[a]} vs {toks[b]}  " + "  ".join(f"{d:6.1f}" for d in ds) + f"   {verdict}")
    if not info:
        worst[(theme, label)] = m

NAMES = ["N. America", "Latin Am.", "Europe", "Sub-Sah. Africa", "N. Africa & W. Asia", "C. & S. Asia", "E. & SE Asia", "Oceania"]

for theme, toks in (("light", light), ("dark", dark)):
    for i in range(8):
        j = (i + 1) % 8
        check(theme, f"regions: {NAMES[i]} / {NAMES[j]}", f"r{i}", f"r{j}", toks)
    adj = {frozenset((f"r{i}", f"r{(i + 1) % 8}")) for i in range(8)}
    pairs = [p for p in combinations([f"r{i}" for i in range(8)], 2) if frozenset(p) not in adj]
    a, b = min(pairs, key=lambda p: min(delta(toks[p[0]], toks[p[1]], k) for k in KINDS))
    check(theme, f"regions, closest non-neighbours ({a}, {b})", a, b, toks, info=True)
    check(theme, "net balance: two ends", "d-4", "d4", toks)
    check(theme, "net balance: either side of midpoint", "d-1", "d1", toks)
    check(theme, "share of women: two ends", "w-2", "w2", toks)
    check(theme, "share of women: either side of midpoint", "w-1", "w1", toks)
    check(theme, "share of women: midpoint vs mostly men", "w0", "w-1", toks)
    check(theme, "share of women: midpoint vs mostly women", "w0", "w1", toks)

head = (f"Colour-vision check of site/index.html. Difference = OKLab distance x 100 "
        f"(ok >= {GOOD:g}; floor {FLOOR:g}-{GOOD:g} needs labels; LOW < {FLOOR:g}).\n"
        f"Simulation: Machado, Oliveira and Fernandes (2009), full severity.\n\n"
        f"{'theme':<5} {'pair':<44} {'colours':<19}  normal  protan  deutan  tritan\n")
text = head + "\n".join(rows) + "\n"
open(OUT, "w").write(text)
print(text)
if any(v < FLOOR for v in worst.values()):
    sys.exit("FAILED: a colour pair is too hard to tell apart")
