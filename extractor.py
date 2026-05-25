"""Core extraction engine — pulls structured data from any URL."""

import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import httpx


@dataclass
class ExtractionResult:
    url: str
    title: str = ""
    description: str = ""
    text: str = ""
    links: list[dict] = field(default_factory=list)
    images: list[dict] = field(default_factory=list)
    headings: list[dict] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "title": self.title,
            "description": self.description,
            "text": self.text[:5000],
            "text_length": len(self.text),
            "links": self.links[:50],
            "links_count": len(self.links),
            "images": self.images[:20],
            "images_count": len(self.images),
            "headings": self.headings,
            "metadata": self.metadata,
            "error": self.error,
        }


def extract(url: str, timeout: int = 15) -> ExtractionResult:
    """Fetch a URL and extract structured data."""
    result = ExtractionResult(url=url)

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; ScraperBot/1.0; +https://example.com/bot)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }
        response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
        response.raise_for_status()

        final_url = str(response.url)
        result.url = final_url

        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            result.error = f"Not an HTML page (Content-Type: {content_type})"
            return result

        soup = BeautifulSoup(response.text, "html.parser")

        # Title
        if soup.title and soup.title.string:
            result.title = soup.title.string.strip()

        # Meta description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            result.description = meta_desc["content"].strip()

        # OpenGraph
        og_title = soup.find("meta", property="og:title")
        og_desc = soup.find("meta", property="og:description")
        og_image = soup.find("meta", property="og:image")
        og_type = soup.find("meta", property="og:type")
        og_site = soup.find("meta", property="og:site_name")

        result.metadata = {}
        if og_title and og_title.get("content"):
            result.metadata["og:title"] = og_title["content"]
        if og_desc and og_desc.get("content"):
            result.metadata["og:description"] = og_desc["content"]
        if og_image and og_image.get("content"):
            result.metadata["og:image"] = og_image["content"]
        if og_type and og_type.get("content"):
            result.metadata["og:type"] = og_type["content"]
        if og_site and og_site.get("content"):
            result.metadata["og:site_name"] = og_site["content"]

        # Canonical URL
        canonical = soup.find("link", rel="canonical")
        if canonical and canonical.get("href"):
            result.metadata["canonical"] = canonical["href"]

        # Main text — strip scripts, styles, nav, footer
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "iframe"]):
            tag.decompose()

        # Get text from main content areas, fall back to body
        main = soup.find("main") or soup.find("article") or soup.find(role="main") or soup.body
        if main:
            text = main.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        # Clean up: collapse multiple newlines
        result.text = re.sub(r"\n{3,}", "\n\n", text)

        # Headings
        for level in range(1, 7):
            for h in soup.find_all(f"h{level}"):
                heading_text = h.get_text(strip=True)
                if heading_text:
                    result.headings.append({"level": level, "text": heading_text[:200]})

        # Links
        base_url = final_url
        for a in soup.find_all("a", href=True):
            href = a.get("href", "")
            link_text = a.get_text(strip=True)
            if href and not href.startswith("#") and not href.startswith("javascript:"):
                absolute = urljoin(base_url, href)
                result.links.append({
                    "url": absolute,
                    "text": link_text[:200],
                    "internal": urlparse(absolute).netloc == urlparse(base_url).netloc,
                })

        # Images
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            alt = img.get("alt", "")
            if src:
                absolute_src = urljoin(base_url, src)
                result.images.append({
                    "src": absolute_src,
                    "alt": alt[:200],
                })

    except httpx.TimeoutException:
        result.error = f"Request timed out after {timeout}s"
    except httpx.HTTPStatusError as e:
        result.error = f"HTTP {e.response.status_code}"
    except httpx.RequestError as e:
        result.error = f"Request failed: {e}"
    except Exception as e:
        result.error = f"Extraction error: {e}"

    return result
