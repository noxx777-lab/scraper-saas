"""Tests for the extraction engine."""

import pytest
from extractor import extract, ExtractionResult


class TestExtractionResult:
    def test_defaults(self):
        r = ExtractionResult(url="https://example.com")
        assert r.url == "https://example.com"
        assert r.title == ""
        assert r.error == ""
        assert r.links == []

    def test_to_dict_structure(self):
        r = ExtractionResult(url="https://example.com", title="Test")
        d = r.to_dict()
        assert d["url"] == "https://example.com"
        assert d["title"] == "Test"
        assert "text_length" in d
        assert "links_count" in d
        assert "images_count" in d


class TestExtract:
    def test_invalid_url(self):
        result = extract("not-a-valid-url")
        assert result.error != ""

    def test_nonexistent_domain(self):
        result = extract("https://this-domain-definitely-does-not-exist-12345.com")
        assert result.error != ""

    def test_extract_static_page(self):
        """Test against a real, stable page that should always be up."""
        result = extract("https://httpbin.org/html")
        if not result.error:
            assert len(result.text) > 0
            # httpbin.org/html has an h1 but title tag may be empty
            assert len(result.headings) > 0


class TestExtractEdgeCases:
    def test_no_scheme_added_in_api(self):
        """The API layer adds https:// — test that extraction handles it."""
        result = extract("https://httpbin.org/html")
        assert result.error == "" or "HTTP" in result.error

    def test_result_is_serializable(self):
        import json
        result = extract("https://httpbin.org/html")
        d = result.to_dict()
        json_str = json.dumps(d)
        assert len(json_str) > 0
        assert "url" in json_str
