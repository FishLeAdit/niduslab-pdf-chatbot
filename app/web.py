"""A simple web page for the chatbot (a bonus from the task brief).

    GET /                       the page: ask a question, see the answer, its sources,
                                and the matching table or figure beside it
    GET /item?label=Table 3.5.1 one table as rows and columns, or one figure's caption
                                and image, taken from the chunks (like `sources`)
    GET /figures/<file>.png     the figure crops made by python -m ingest.extract

POST /ask is unchanged; the page calls it like any other client.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ingest.chunk import ROOT

PAGE = Path(__file__).with_name("static") / "index.html"
FIGURES_DIR = ROOT / "data" / "figures"


def figure_file(label: str) -> str:
    """'Figure 7.1.1' -> 'figure_7.1.1.png', the name ingest.extract gives the crop."""
    return "figure_" + label.removeprefix("Figure ").strip() + ".png"


def _row(line: str) -> tuple[str | None, list[tuple[str, str]]]:
    """One table line, "Row name: Column = value | Column = value", as its row name
    (None if the line has none) and its (column, value) cells."""
    name = None
    colon, first_cell = line.find(": "), line.find(" = ")
    if 0 <= colon < first_cell:
        name, line = line[:colon].strip(), line[colon + 2:]
    cells = []
    for cell in line.split(" | "):
        column, _, value = cell.partition(" = ")
        cells.append((column.strip(), value.strip()))
    return name, cells


def table_grid(text: str) -> dict:
    """A table chunk's text (caption, then one row per line) as a caption, column
    headers and rows, ready to draw. The inverse of how ingest/chunk.py writes it."""
    lines = [l for l in text.splitlines() if l.strip()]
    caption, rows_header, parsed = lines[0], None, []
    for line in lines[1:]:
        if line.startswith("Row names:"):
            rows_header = line.removeprefix("Row names:").strip()
        elif " = " in line:
            parsed.append(_row(line))
    columns = list(dict.fromkeys(c for _, cells in parsed for c, _ in cells))
    named = any(name is not None for name, _ in parsed)
    rows = []
    for name, cells in parsed:
        values = dict(cells)
        rows.append(([name or ""] if named else []) + [values.get(c, "") for c in columns])
    return {"caption": caption, "row_names": named,
            "columns": ([rows_header or ""] if named else []) + columns, "rows": rows}


def add_web_page(app: FastAPI) -> None:
    app.mount("/figures", StaticFiles(directory=FIGURES_DIR, check_dir=False), name="figures")

    @app.get("/", include_in_schema=False)
    def page():
        return FileResponse(PAGE)

    @app.get("/item")
    def item(label: str, request: Request) -> dict:
        """The table or figure with this label, for showing beside an answer."""
        searcher = request.app.state.retriever
        if searcher is None:
            raise HTTPException(503, "The book's index is not loaded.")
        chunks = searcher.chunks.values() if isinstance(searcher.chunks, dict) else searcher.chunks
        found = next((c for c in chunks if c["label"] == label
                      and c["type"] in ("table", "figure")), None)
        if found is None:
            raise HTTPException(404, f"No table or figure is labelled {label!r}.")
        result = {"label": label, "type": found["type"], "section": found["section"],
                  "page": found["page"]}
        if found["type"] == "table":
            return result | {"table": table_grid(found["text"])}
        caption = found["text"].splitlines()[0]
        image = figure_file(label)
        has_image = (FIGURES_DIR / image).is_file()
        return result | {"caption": caption, "image": f"/figures/{image}" if has_image else None}
