import os
import re

import pytest

os.environ.setdefault("GHL_LOCATION_API_KEY", "test-pit-not-real")

from app import app  # noqa: E402

PAGES = ["/", "/msp/about"]
PHOTOS = ["/assets/who-bryce.webp", "/assets/who-kashi.webp"]


@pytest.fixture
def client():
    return app.test_client()


@pytest.mark.parametrize("value", [None, "", "0"])
def test_off_by_default_hides_cards_and_photos(client, monkeypatch, value):
    monkeypatch.delenv("SHOW_PEOPLE", raising=False)
    if value is not None:
        monkeypatch.setenv("SHOW_PEOPLE", value)
    for page in PAGES + ["/insurance", "/msp", "/llms.txt", "/sitemap.xml"]:
        html = client.get(page).get_data(as_text=True)
        assert "Bryce" not in html and "counterintelligence" not in html and "who-bryce" not in html and "<!--people-->" not in html
    for photo in PHOTOS + ["/partials/people-home.html", "/partials/people-about.html", "/partials/bryce-line.txt"]:
        assert client.get(photo).status_code == 404


@pytest.mark.parametrize("page", PAGES)
def test_on_shows_kashi_first_then_bryce(client, monkeypatch, page):
    monkeypatch.setenv("SHOW_PEOPLE", "1")
    html = client.get(page).get_data(as_text=True)
    part = html[re.search(r"Who you(<br>| )work with", html).start():]
    captions = re.findall(r"<figcaption[^>]*>(.*?)</figcaption>", part)
    assert [re.sub(r"<[^>]+>", "|", c).strip("|") for c in captions] == ["Kashi Keefe|Founder", "Bryce Gonzalez|COO|11 years in Special Forces counterintelligence"]
    for photo in PHOTOS:
        assert photo in html and client.get(photo).status_code == 200
    for bad in ["peptide", "Revo", "Mavric", "Rising Tides", "team of"]:
        assert bad.lower() not in part.lower(), bad


def test_partials_stay_private_when_on(client, monkeypatch):
    monkeypatch.setenv("SHOW_PEOPLE", "1")
    assert client.get("/partials/people-home.html").status_code == 404
