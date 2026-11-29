import nbformat as nbf, sys
from nbclient import NotebookClient
def build(path, cells):
    nb = nbf.v4.new_notebook()
    nb.cells = [nbf.v4.new_markdown_cell(c) if k == "md" else nbf.v4.new_code_cell(c) for k, c in cells]
    nb.metadata.kernelspec = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(nb, timeout=1800, resources={"metadata": {"path": "."}}).execute()
    nbf.write(nb, path)
    errs = [o for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
    print(path, "OK" if not errs else errs)
