"""The page must work with a bad signal and must not call anyone else."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

from faro import web

STATIC = Path(web.__file__).parent / "static"


def test_the_site_loads_nothing_from_other_places():
    for f in STATIC.glob("*.*"):
        if f.suffix in (".html", ".css", ".js"):
            assert not re.search(r"""(?:src|srcset)=["']https?:|url\(["']?https?:|<link[^>]+href=["']https?:|fetch\(["'`]https?:|@import""", f.read_text()), f.name


def test_words_are_light():
    """Everything that is needed to read the page and write, without pictures, compressed."""
    import gzip
    size = sum(len(gzip.compress((STATIC / f).read_bytes())) for f in ("home.html", "home.css", "you.css", "home.js", "you.js", "live.css", "live.js"))
    assert size < 40_000, size
    assert len(gzip.compress((STATIC / "town.js").read_bytes())) + len(gzip.compress((STATIC / "night.json").read_bytes())) < 180_000  # only comes when you reach the town, never on a weak signal
    assert max(f.stat().st_size for f in (STATIC / "art").glob("*.webp")) < 60_000


def test_the_film_waits_until_someone_asks_for_it():
    c = TestClient(web.app, base_url="https://testserver")
    r = c.get("/art/film.mp4", headers={"range": "bytes=0-99"})
    assert (r.status_code, len(r.content), r.headers["content-type"]) == (206, 100, "video/mp4")  # phones ask for it in pieces
    assert (STATIC / "art/film.mp4").stat().st_size < 4_300_000  # the host refuses bigger answers
    assert 'preload="none"' in (STATIC / "home.html").read_text()


def test_a_shared_link_shows_its_picture():
    c = TestClient(web.app, base_url="https://testserver")
    h = c.get("/", headers={"host": "faro.example", "x-forwarded-proto": "https"}).text
    assert 'content="https://faro.example/art/cover.jpg"' in h
    assert "{site}" not in c.get("/", headers={"host": 'x"><script>'}).text and "<script>/" not in c.get("/", headers={"host": 'x"><script>'}).text
    assert c.get("/art/cover.jpg").status_code == c.get("/fonts/atkinson-400.woff2").status_code == 200
    assert c.get("/fonts/../web.py").status_code == 404


def test_publishing_never_leaves_out_a_file_the_site_needs():
    """A bare "art" in .vercelignore also removed faro/static/art, and the site went out without its pictures."""
    rules = (Path(web.__file__).parent.parent / ".vercelignore").read_text().split()
    assert rules and all(r.startswith("/") and not r.startswith("/faro") for r in rules)


def test_every_file_the_page_asks_for_is_there():
    c = TestClient(web.app, base_url="https://testserver")
    h = c.get("/").text
    files = set(re.findall(r'(?:src|href)="(/[^"#]+\.\w+)"', h)) | {"/town.js", "/night.json"}
    assert len(files) > 12
    assert {f: c.get(f).status_code for f in files if c.get(f).status_code != 200} == {}
