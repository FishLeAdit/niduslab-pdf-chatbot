"""The web page's routes and the table parser. No LLM, no index."""

from fastapi.testclient import TestClient

from app import web
from app.main import create_app
from tests.test_answer import FakeRetriever, chunk, fake_llm

TABLE_WITH_ROW_NAMES = """Table 7.3.1. Common kernels.
Row names: Kernel
Linear: Effect = straight boundaries | Settings to tune = C only
Polynomial: Effect = feature interactions | Settings to tune = degree, C"""

TABLE_WITHOUT_ROW_NAMES = """Table 1.2.1. A toy housing dataset.
House = 1 | Area (m^2) = 82 | Price ($1000) = 210
House = 2 | Area (m^2) = 120 | Price ($1000) = 345"""

TABLE_ROW_NAMES_NO_HEADER = """Table 3.5.1. Ordinary, ridge and lasso regression compared.
Penalty on weights: Ordinary least squares = none | Ridge = sum of squares | Lasso = sum of absolute values
Sets weights exactly to zero: Ordinary least squares = no | Ridge = no | Lasso = yes"""

CHUNKS = [chunk("c010", "table", "Table 7.3.1", 36, section="7.3 Support Vector Machines",
                text=TABLE_WITH_ROW_NAMES),
          chunk("c011", "figure", "Figure 7.1.1", 33, section="7.1 Decision Trees",
                text="Figure 7.1.1. A two-level decision tree for loan approval.\nThis is a flowchart..."),
          chunk("c012", "formula", "Equation 4.1.1", 20)]


def client(tmp_path, monkeypatch, with_image=True):
    monkeypatch.setattr(web, "FIGURES_DIR", tmp_path)
    if with_image:
        (tmp_path / "figure_7.1.1.png").write_bytes(b"\x89PNG fake")
    return TestClient(create_app(FakeRetriever(CHUNKS), fake_llm()))


def test_table_with_row_names():
    grid = web.table_grid(TABLE_WITH_ROW_NAMES)
    assert grid == {"caption": "Table 7.3.1. Common kernels.", "row_names": True,
                    "columns": ["Kernel", "Effect", "Settings to tune"],
                    "rows": [["Linear", "straight boundaries", "C only"],
                             ["Polynomial", "feature interactions", "degree, C"]]}


def test_table_without_row_names():
    grid = web.table_grid(TABLE_WITHOUT_ROW_NAMES)
    assert grid["row_names"] is False
    assert grid["columns"] == ["House", "Area (m^2)", "Price ($1000)"]
    assert grid["rows"] == [["1", "82", "210"], ["2", "120", "345"]]


def test_table_with_row_names_but_no_header_for_them():
    grid = web.table_grid(TABLE_ROW_NAMES_NO_HEADER)
    assert grid["columns"] == ["", "Ordinary least squares", "Ridge", "Lasso"]
    assert grid["rows"][1] == ["Sets weights exactly to zero", "no", "no", "yes"]


def test_the_page_is_served(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as c:
        resp = c.get("/")
    assert resp.status_code == 200 and "<title>" in resp.text and "/ask" in resp.text


def test_a_table_item_comes_back_as_rows_and_columns(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as c:
        resp = c.get("/item", params={"label": "Table 7.3.1"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["type"] == "table" and body["page"] == 36
    assert body["table"]["rows"][0] == ["Linear", "straight boundaries", "C only"]


def test_a_figure_item_has_its_caption_and_image(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as c:
        body = c.get("/item", params={"label": "Figure 7.1.1"}).json()
        image = c.get(body["image"])
    assert body["caption"] == "Figure 7.1.1. A two-level decision tree for loan approval."
    assert body["image"] == "/figures/figure_7.1.1.png"
    assert image.status_code == 200 and image.content == b"\x89PNG fake"


def test_a_figure_without_its_crop_has_no_image(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch, with_image=False) as c:
        assert c.get("/item", params={"label": "Figure 7.1.1"}).json()["image"] is None


def test_unknown_labels_and_formulas_are_not_items(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as c:
        assert c.get("/item", params={"label": "Table 9.9.9"}).status_code == 404
        assert c.get("/item", params={"label": "Equation 4.1.1"}).status_code == 404


def test_figures_route_cannot_reach_files_outside_the_folder(tmp_path, monkeypatch):
    (tmp_path.parent / "secret.txt").write_text("key")
    with client(tmp_path, monkeypatch) as c:
        assert c.get("/figures/../secret.txt").status_code == 404
        assert c.get("/figures/%2e%2e/secret.txt").status_code == 404


def test_ask_is_unchanged_by_the_page(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as c:
        resp = c.post("/ask", json={"question": "What kernels are there?"})
    assert resp.status_code == 200 and set(resp.json()) == {"answer", "sources"}
