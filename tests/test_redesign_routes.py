import os
import re
import subprocess

import pytest

os.environ.setdefault("GHL_LOCATION_API_KEY", "test-pit-not-real")

from app import app  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def client():
    return app.test_client()


@pytest.mark.parametrize("path", ["/", "/insurance", "/msp", "/msp/about", "/msp/pricing", "/msp/contact", "/learn-more"])
def test_pages_load(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("old,new", [
    ("/msp.html", "/msp"),
    ("/pricing", "/msp/pricing"), ("/pricing.html", "/msp/pricing"),
    ("/contact", "/msp/contact"), ("/contact.html", "/msp/contact"),
    ("/about", "/#kashi"), ("/about.html", "/#kashi"),
    ("/life-insurance", "/insurance"), ("/life-insurance.html", "/insurance"), ("/insurance.html", "/insurance"),
    ("/apply", "/learn-more"),
    ("/dental", "/"), ("/mortgage", "/"), ("/functional-medicine", "/"), ("/property-maintenance", "/"),
])
def test_old_links_redirect(client, old, new):
    r = client.get(old)
    assert r.status_code in (301, 302)
    assert r.headers["Location"] == new


def _words(html):
    body = html[html.find("<body"):]
    body = re.sub(r"<(script|style|svg)[\s\S]*?</\1>", "", body)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()


@pytest.mark.parametrize("path,source", [
    ("/msp", "index.html"), ("/msp/about", "about.html"),
    ("/msp/pricing", "pricing.html"), ("/msp/contact", "contact.html"),
])
def test_msp_copy_is_word_for_word(client, path, source):
    live = subprocess.run(["git", "show", f"0c77f10572c5a3f542be38dc39d5591302b3febf:{source}"], cwd=ROOT, capture_output=True, text=True)
    if live.returncode:
        pytest.skip("0c77f10572c5a3f542be38dc39d5591302b3febf not available")
    html = client.get(path).get_data(as_text=True)
    # The founder photo card is the only addition to the MSP pages.
    html = re.sub(r'<figure class="founder"[\s\S]*?</figure>', "", html)
    assert _words(html) == _words(live.stdout)


def test_internal_links_and_assets_resolve(client):
    for page in ["/", "/insurance", "/msp", "/msp/about", "/msp/pricing", "/msp/contact", "/learn-more"]:
        html = client.get(page).get_data(as_text=True)
        for ref in set(re.findall(r'(?:href|src|poster|data-src)="(/[^"]*)"', html)):
            path, _, frag = ref.partition("#")
            r = client.get(path or page, follow_redirects=True)
            assert r.status_code == 200, f"{page} -> {ref}"
            if frag:
                assert f'id="{frag}"' in r.get_data(as_text=True), f"{page} -> {ref}"


@pytest.mark.parametrize("path", ["/", "/insurance"])
def test_new_pages_make_no_banned_claims(client, path):
    html = client.get(path).get_data(as_text=True)
    for bad in ["TCPA", "guarantee", "ConnectWise"]:
        assert bad.lower() not in html.lower(), bad
    text = _words(html)
    assert "!" not in text and "—" not in text and "–" not in text
    assert set(re.findall(r"\$[\d,.]+\w*\+?", text)) <= {"$1M+", "$10K", "$25K"}


@pytest.mark.parametrize("old,new", [
    ("/pricing?utm_source=x&utm_campaign=a%20b", "/msp/pricing?utm_source=x&utm_campaign=a%20b"),
    ("/about?utm_source=x", "/?utm_source=x#kashi"),
    ("/apply?utm_source=x", "/learn-more?utm_source=x"),
])
def test_redirects_keep_tracking_tags(client, old, new):
    assert client.get(old).headers["Location"] == new


def test_server_can_serve_more_than_one_visitor_at_once():
    # One sync worker blocks everybody while a browser holds a connection open.
    procfile = open(os.path.join(ROOT, "Procfile"), encoding="utf-8").read()
    assert "--worker-class gthread" in procfile and "--threads 8" in procfile


def test_home_says_what_we_are_and_lists_seven_services(client):
    html = client.get("/").get_data(as_text=True)
    text = _words(html)
    assert "Inception is an AI implementation and lead generation service." in text
    ids = ["email", "calls", "ads", "content", "webinars", "retention", "web"]
    for i in ids:
        assert html.count(f'id="{i}"') == 1 and f'href="#{i}"' in html, i
    assert "We took a crypto community\u2019s email campaign from under $10K a month to over $25K a month." in text
    order = ['id="who"', 'id="work"', 'id="how"', 'id="proof"', 'id="kashi"', 'id="talk"']
    assert [html.index(o) for o in order] == sorted(html.index(o) for o in order)
    assert "people who agreed to be called" in text
    assert "Cybersecurity companies and managed service providers" in text and "Insurance agency? Start here." in text
    assert "2.6% warm reply rate for insurance recruiting. Half of those people hopped on calls and took next steps." in text
    text = text.replace("2.6% warm reply rate for insurance recruiting. Half of those people hopped on calls and took next steps.", "")
    for bad in ["FDA", " cure", "profit", "%", "licensed agents"]:
        assert bad not in text, bad
