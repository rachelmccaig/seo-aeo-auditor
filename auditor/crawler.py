"""
Site crawler for the SEO & AEO Auditor.

Crawls a documentation site respecting robots.txt, staying within the
root domain, and skipping non-HTML resources. Returns raw page data
(HTML, response metadata) for downstream analysis.
"""

import time
import urllib.robotparser
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

SKIP_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
    ".css", ".js", ".zip", ".tar", ".gz", ".woff", ".woff2", ".ttf",
}


class SiteCrawler:
    """
    Breadth-first crawler scoped to a single domain.

    Args:
        root_url:  Starting URL (e.g. "https://docs.anthropic.com")
        max_pages: Hard cap on pages to crawl.
        delay:     Seconds to wait between requests (be a polite bot).
    """

    def __init__(self, root_url: str, max_pages: int = 20, delay: float = 0.5):
        self.root_url = root_url.rstrip("/")
        self.root_domain = urlparse(root_url).netloc
        self.max_pages = max_pages
        self.delay = delay

        self.visited: set[str] = set()
        self.to_visit: list[str] = [root_url]

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "SEO-AEO-Auditor/1.0 "
                "(+https://github.com/your-username/seo-aeo-auditor; "
                "respectful crawler, contact: your@email.com)"
            )
        })

        self.robots = self._load_robots()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def crawl(self) -> list[dict]:
        """Crawl the site and return a list of page dicts."""
        pages: list[dict] = []
        print(f"  Checking robots.txt … ", end="", flush=True)
        print("done")

        while self.to_visit and len(pages) < self.max_pages:
            url = self.to_visit.pop(0)
            if url in self.visited:
                continue

            self.visited.add(url)
            progress = f"  [{len(pages)+1}/{self.max_pages}] {url[:90]}"
            print(progress, end="\r", flush=True)

            page = self._fetch(url)
            if page is None:
                continue

            # Queue new links
            for link in self._extract_links(page["soup"], page["url"]):
                if link not in self.visited and link not in self.to_visit:
                    self.to_visit.append(link)

            pages.append(page)
            time.sleep(self.delay)

        # Clear progress line
        print(" " * 100, end="\r")
        return pages

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_robots(self) -> urllib.robotparser.RobotFileParser:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(f"{self.root_url}/robots.txt")
        try:
            rp.read()
        except Exception:
            pass  # If robots.txt is missing/unreachable, assume all allowed
        return rp

    def _is_crawlable(self, url: str) -> bool:
        """Return True if url is in-scope and crawlable."""
        parsed = urlparse(url)

        # Same domain only
        if parsed.netloc != self.root_domain:
            return False

        # Respect robots.txt
        if not self.robots.can_fetch("*", url):
            return False

        # Skip binary/non-HTML file types
        path = parsed.path.lower()
        if any(path.endswith(ext) for ext in SKIP_EXTENSIONS):
            return False

        # Already queued or visited (strip fragments first)
        clean = url.split("#")[0]
        if clean in self.visited:
            return False

        return True

    def _fetch(self, url: str) -> dict | None:
        """Fetch a URL and return a page dict, or None on failure."""
        try:
            resp = self.session.get(url, timeout=15, allow_redirects=True)
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type:
                return None

            soup = BeautifulSoup(resp.text, "lxml")

            return {
                "url": resp.url,               # final URL after redirects
                "original_url": url,
                "status_code": resp.status_code,
                "html": resp.text,
                "soup": soup,
                "response_time_ms": round(resp.elapsed.total_seconds() * 1000),
                "headers": dict(resp.headers),
                "redirected": resp.url != url,
            }

        except requests.RequestException as exc:
            print(f"\n  ⚠  Failed: {url[:80]} — {exc}")
            return None

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> list[str]:
        """Return crawlable, in-scope links found on a page."""
        links = []
        for tag in soup.find_all("a", href=True):
            href = tag["href"]
            full_url = urljoin(base_url, href).split("#")[0]
            if self._is_crawlable(full_url):
                links.append(full_url)
        return links
