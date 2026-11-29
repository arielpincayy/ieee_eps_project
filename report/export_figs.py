"""Exporta las figuras Plotly de los notebooks ejecutados a PNG (para LaTeX)."""
import nbformat, plotly.io as pio, plotly.graph_objects as go, glob, os
for p in sorted(glob.glob("notebooks/0*.ipynb")):
    pre = os.path.basename(p)[:2]; nb = nbformat.read(p, 4); n = 0
    for ci, c in enumerate(nb.cells):
        for o in c.get("outputs", []):
            d = o.get("data", {}).get("application/vnd.plotly.v1+json")
            if not d: continue
            n += 1; f = go.Figure(d); f.update_layout(width=1000, template="plotly_white", font_size=14); f.update_xaxes(rangeslider_visible=False)
            name = f"report/fig/{pre}_c{ci}_{n}.png"; f.write_image(name, scale=2)
            t = d["layout"].get("title"); print(name, "|", (t or {}).get("text") if isinstance(t, dict) else t)
