"""Diagrama esquemático (no a escala) de las capas de un módulo de potencia y su circuito térmico equivalente."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6.2), gridspec_kw={"width_ratios": [1.25, 1]})
# --- A: corte transversal (de arriba hacia abajo = camino del calor)
layers = [  # nombre, alto, color, x0, ancho
    ("Chip de silicio (die)  ← $T_j$", 1.0, "#e45756", 2.2, 3.6),
    ("Soldadura die-attach", 0.35, "#f2cf5b", 1.6, 4.8),
    ("Cobre superior", 0.35, "#d08a3c", 0.8, 6.4),
    ("Cerámica aislante (Al$_2$O$_3$/AlN)", 0.6, "#cfd6dd", 0.8, 6.4),
    ("Cobre inferior  (conjunto DCB)", 0.35, "#d08a3c", 0.8, 6.4),
    ("Soldadura de la base", 0.35, "#f2cf5b", 0.5, 7.0),
    ("Placa base de cobre  ← $T_c$", 0.8, "#b8742f", 0.2, 7.6),
    ("Pasta térmica (TIM)", 0.25, "#9ecae1", 0.2, 7.6),
    ("Disipador (heatsink)", 1.1, "#7f8c9a", 0.0, 8.0),
]
y = 7.0
for name, h, col, x0, w in layers:
    y -= h
    a.add_patch(Rectangle((x0, y), w, h, fc=col, ec="k", lw=.8))
    a.text(8.35, y + h/2, name, va="center", fontsize=9.5)
    if "Chip" in name: ytop = y + h
# bond wires
a.plot([2.5, 3.3, 4.5, 5.5], [ytop, ytop+.6, ytop+.6, ytop], "k-", lw=1.6)
a.text(3.9, ytop+.75, "bond wire", ha="center", fontsize=9.5)
# flecha de calor
a.add_patch(FancyArrowPatch((4.0, ytop-.2), (4.0, .8), arrowstyle="-|>", mutation_scale=22, color="crimson", lw=2.5))
a.text(-4.4, 2.6, "flujo de calor\n(del chip al aire)", color="crimson", fontsize=10, va="center")
# fallos
a.annotate("grietas / delaminación\n→ sube $R_{th}$", xy=(1.9, 5.82), xytext=(-4.4, 5.0), fontsize=9, color="#7a1f1f",
           arrowprops=dict(arrowstyle="->", color="#7a1f1f"), annotation_clip=False)
a.annotate("desprendimiento\n(lift-off) → sube $V_{ce}$", xy=(5.5, ytop), xytext=(-4.4, 7.3), fontsize=9, color="#7a1f1f",
           arrowprops=dict(arrowstyle="->", color="#7a1f1f"), annotation_clip=False)
a.set_xlim(-4.5, 13.5); a.set_ylim(0, 8.2); a.axis("off")
a.set_title("A · Corte transversal de un módulo (esquemático, no a escala)", fontsize=11)

# --- B: circuito térmico equivalente
b.set_xlim(0, 6); b.set_ylim(0, 8.2); b.axis("off")
nodes = [("Chip\n$T_j$", 7.2), ("Carcasa / placa base\n$T_c$", 4.6), ("Disipador\n$T_h$", 2.4), ("Ambiente\n$T_{amb}$", 0.5)]
for (t, yy) in nodes:
    b.add_patch(Rectangle((0.6, yy-.3), 2.4, .6, fc="#eef3f8", ec="k")); b.text(1.8, yy, t, ha="center", va="center", fontsize=9)
for (y0, y1, lab) in [(7.2, 4.6, "$R_{th,j\\text{-}c}$\n(chip, soldadura,\ncerámica, base)"), (4.6, 2.4, "$R_{th,c\\text{-}h}$\n(pasta térmica)"), (2.4, 0.5, "$R_{th,h\\text{-}a}$\n(disipador → aire)")]:
    b.plot([1.8, 1.8], [y0-.3, y1+.3], "k-"); 
    ym = (y0+y1)/2; b.add_patch(Rectangle((1.6, ym-.25), .4, .5, fc="white", ec="k", zorder=3))
    b.text(3.2, ym, lab, va="center", fontsize=9.5)
b.annotate("", xy=(0.25, 0.9), xytext=(0.25, 6.9), arrowprops=dict(arrowstyle="-|>", color="crimson", lw=2.5))
b.text(-.15, 3.9, "P (W)", rotation=90, color="crimson", va="center", fontsize=10)
b.text(3, 8.0, "$T_j - T_{amb} = P\\,(R_{th,j\\text{-}c}+R_{th,c\\text{-}h}+R_{th,h\\text{-}a})$", ha="center", fontsize=10.5)
b.set_title("B · Circuito térmico equivalente (como resistencias en serie)", fontsize=11, y=-0.04)
fig.tight_layout(); fig.savefig("fig/modulo_capas.png", dpi=200); fig.savefig("fig/modulo_capas.pdf")
