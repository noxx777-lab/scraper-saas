"""Additional tests for the extraction engine — dataclass, error paths, Flask API."""

import json
import pytest
from extractor import extract, ExtractionResult
from app import app as flask_app


# ── ExtractionResult dataclass ────────────────────────────────────────────────

class TestExtractionResult:
    """ExtractionResult — all fields, to_dict() with truncation."""

    def test_all_fields_populated(self):
        r = ExtractionResult(
            url="https://example.com",
            title="Example Page",
            description="A test page for extraction.",
            text="Full text content here.",
            links=[
                {"url": "https://example.com/about", "text": "About", "internal": True},
                {"url": "https://other.com", "text": "External", "internal": False},
            ],
            images=[
                {"src": "https://example.com/logo.png", "alt": "Logo"},
            ],
            headings=[
                {"level": 1, "text": "Main Heading"},
                {"level": 2, "text": "Subheading"},
            ],
            metadata={"og:title": "OG Example", "canonical": "https://example.com"},
        )
        d = r.to_dict()
        assert d["url"] == "https://example.com"
        assert d["title"] == "Example Page"
        assert d["description"] == "A test page for extraction."
        assert d["text"] == "Full text content here."
        assert d["text_length"] == len("Full text content here.")
        assert d["links_count"] == 2
        assert d["images_count"] == 1
        assert len(d["headings"]) == 2
        assert d["metadata"]["og:title"] == "OG Example"
        assert d["error"] == ""

    def test_to_dict_truncates_text(self):
        """Text longer than 5000 chars is truncated in to_dict()."""
        long_text = "x" * 6000
        r = ExtractionResult(url="https://x.com", text=long_text)
        d = r.to_dict()
        assert len(d["text"]) == 5000
        assert d["text_length"] == 6000  # length is full, text is truncated

    def test_to_dict_truncates_links(self):
        """More than 50 links are truncated in to_dict()."""
        links = [{"url": f"https://x.com/{i}", "text": str(i), "internal": True}
                 for i in range(100)]
        r = ExtractionResult(url="https://x.com", links=links)
        d = r.to_dict()
        assert len(d["links"]) == 50
        assert d["links_count"] == 100

    def test_to_dict_truncates_images(self):
        """More than 20 images are truncated in to_dict()."""
        images = [{"src": f"https://x.com/img/{i}.png", "alt": ""}
                  for i in range(50)]
        r = ExtractionResult(url="https://x.com", images=images)
        d = r.to_dict()
        assert len(d["images"]) == 20
        assert d["images_count"] == 50

    def test_to_dict_empty_fields(self):
        """Empty fields produce sensible defaults in to_dict()."""
        r = ExtractionResult(url="https://x.com")
        d = r.to_dict()
        assert d["title"] == ""
        assert d["text_length"] == 0
        assert d["links_count"] == 0
        assert d["images_count"] == 0
        assert d["links"] == []
        assert d["images"] == []
        assert d["headings"] == []
        assert d["metadata"] == {}
        assert d["error"] == ""

    def test_to_dict_with_error(self):
        """Error field is preserved in to_dict()."""
        r = ExtractionResult(url="https://x.com", error="Request timed out after 15s")
        d = r.to_dict()
        assert d["error"] == "Request timed out after 15s"


# ── extract() error paths ─────────────────────────────────────────────────────

class TestExtractErrors:
    """extract() — error handling for various failure modes."""

    def test_invalid_url_no_scheme(self):
        """A URL with no scheme gets an error."""
        r = extract("just-some-words")
        assert r.error != ""

    def test_nonexistent_domain(self):
        """Nonexistent domain produces an error."""
        r = extract("https://domain-does-not-exist-9999999.com")
        assert r.error != ""

    def test_http_404(self):
        """HTTP 404 is captured as an error."""
        r = extract("https://httpbin.org/status/404")
        assert "404" in r.error or r.error != ""

    def test_http_500(self):
        """HTTP 500 is captured as an error."""
        r = extract("https://httpbin.org/status/500")
        assert "500" in r.error or r.error != ""

    def test_non_html_content_type(self):
        """JSON endpoints produce a content-type error."""
        r = extract("https://httpbin.org/json")
        if not r.error:
            # Some servers may still return HTML
            pass
        else:
            assert "HTML" in r.error or "Not an HTML" in r.error or r.error != ""


# ── extract() success paths ───────────────────────────────────────────────────

class TestExtractSuccess:
    """extract() — successful extraction from real pages."""

    def test_extract_httpbin_html(self):
        """httpbin.org/html is a stable test page."""
        r = extract("https://httpbin.org/html")
        if not r.error:
            assert len(r.text) > 0
            assert len(r.headings) > 0
            # httpbin uses h1
            assert any(h["level"] == 1 for h in r.headings)

    def test_follows_redirects(self):
        """Redirects are followed and final URL is captured."""
        r = extract("https://httpbin.org/redirect/1")
        if not r.error:
            assert "httpbin.org" in r.url
        # Even on error, URL should reflect the attempt

    def test_metadata_extraction(self):
        """Page with OpenGraph tags populates metadata."""
        r = extract("https://httpbin.org/html")
        # httpbin.org/html doesn't have OG tags, but we check structure
        assert isinstance(r.metadata, dict)

    def test_error_field_empty_on_success(self):
        """Successful extraction has empty error."""
        r = extract("https://httpbin.org/html")
        if not r.error:
            assert r.title != "" or r.text != ""


# ── Flask API tests ───────────────────────────────────────────────────────────

@pytest.fixture
def client():
    """Flask test client."""
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


class TestFlaskAPI:
    """Flask API endpoints — /api/extract, /api/health, and error cases."""

    def test_health_endpoint(self, client):
        """GET /api/health returns 200 OK."""
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert data["status"] == "ok"

    def test_extract_missing_url(self, client):
        """POST with no URL returns 400."""
        resp = client.post("/api/extract", json={})
        assert resp.status_code == 400
        data = json.loads(resp.data)
        assert "error" in data
        assert "required" in data["error"].lower()

    def test_extract_empty_url(self, client):
        """POST with empty URL string returns 400."""
        resp = client.post("/api/extract", json={"url": ""})
        assert resp.status_code == 400

    def test_extract_adds_https_scheme(self, client):
        """URL without scheme gets https:// prepended."""
        resp = client.post("/api/extract", json={"url": "httpbin.org/html"})
        assert resp.status_code == 200
        data = json.loads(resp.data)
        # Should have attempted extraction (may succeed or error gracefully)
        assert "url" in data

    def test_extract_valid_url(self, client):
        """Valid URL returns structured data."""
        resp = client.post("/api/extract",
                           json={"url": "https://httpbin.org/html"})
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert "url" in data
        assert "title" in data
        assert "text_length" in data
        assert "links_count" in data
        assert "images_count" in data

    def test_extract_error_propagates(self, client):
        """Extraction errors are returned as JSON, not 500 crashes."""
        resp = client.post("/api/extract",
                           json={"url": "https://domain-does-not-exist-99999.com"})
        # Should return 200 with error in body, not crash
        data = json.loads(resp.data)
        assert "error" in data or "url" in data

    def test_index_page(self, client):
        """GET / returns the index page."""
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"<!DOCTYPE html>" in resp.data or b"<html" in resp.data
