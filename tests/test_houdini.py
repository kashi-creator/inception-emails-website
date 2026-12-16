import os
import re

os.environ.setdefault("GHL_LOCATION_API_KEY", "test-pit-not-real")

from app import app  # noqa: E402

BOOK = "https://calendly.com/kashikeefe/"


def page():
    r = app.test_client().get("/houdini")
    assert r.status_code == 200
    return r.get_data(as_text=True)


def words(html):
    html = re.sub(r"<(style|script)\b.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_kashis_exact_words():
    assert "a harness around multiple models, connected to everything, to handle anything" in words(page())


def test_one_way_out_and_it_is_the_call():
    links = re.findall(r'<a\b[^>]*href="([^"]+)"', page())
    assert len(links) == 1 and links[0].startswith(BOOK)


def test_five_examples():
    assert len(re.findall(r"<li>", page())) == 5


def test_no_empty_player_is_ever_shown():
    html = re.sub(r"<!--.*?-->", "", page(), flags=re.S)
    if 'id="demo"' in html:
        src = re.search(r'<video[^>]*\bsrc="/([^"]+)"', html)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assert src and os.path.exists(os.path.join(root, src.group(1)))
    assert "goes here" not in html


def test_nothing_that_is_not_allowed():
    text = words(page())
    for bad in ["cortex", "superpower", "$", "%", "guarantee", "!", "—", "–", "price"]:
        assert bad not in text.lower(), bad
    assert not re.search(r"\b\d{2,}\b(?! minutes)", text), "only '10/30 minutes' style numbers"


def test_not_linked_or_listed_yet():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ["index.html", "sitemap.xml", "llms.txt"]:
        assert "houdini" not in open(os.path.join(root, f), encoding="utf-8").read().lower()
