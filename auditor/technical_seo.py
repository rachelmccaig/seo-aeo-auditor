"""
Technical SEO analyzer.

Checks each crawled page against core on-page and technical SEO signals:
title tags, meta descriptions, heading structure, canonical tags, robots meta,
structured data, image alt text, internal linking, and Open Graph tags.

Each check returns a dict with:
  - issues   (blocking problems, score 0)
  - warnings (sub-optimal but not critical)
  - passes   (confirmed good signals)
  - details  (raw extracted values for the report)
  - max_points / earned_points (for roll-up scoring)
"""

import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


class TechnicalSEOAnalyzer:
    """Runs a suite of technical SEO checks against a crawled page."""

    def analyze(self, page: dict) -> dict:
        soup: BeautifulSoup = page["soup"]
        url: str = page["url"]

        result = {
            "url": url,
            "issues": [],
            "warnings": [],
            "passes": [],
            "score": 0,
            "details": {},
        }

        checks = [
            self._check_title,
            self._check_meta_description,
            self._check_h1,
            self._check_canonical,
            self._check_robots_meta,
            self._check_structured_data,
            self._check_image_alts,
            self._check_heading_hierarchy,
            self._check_internal_links,
            self._check_open_graph,
        ]

        total_pts = 0
        earned_pts = 0

        for check in checks:
            cr = check(soup, url, page)
            result["issues"].extend(cr.get("issues", []))
            result["warnings"].extend(cr.get("warnings", []))
            result["passes"].extend(cr.get("passes", []))
            result["details"].update(cr.get("details", {}))
            total_pts += cr.get("max_points", 10)
            earned_pts += cr.get("earned_points", 0)

        result["score"] = round((earned_pts / total_pts) * 100) if total_pts else 0
        return result

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    def _check_title(self, soup, url, page) -> dict:
        tag = soup.find("title")
        if not tag or not tag.string:
            return {
                "issues": ["Missing <title> tag"],
                "max_points": 10, "earned_points": 0,
                "details": {"title": None, "title_length": 0},
            }

        title = tag.string.strip()
        length = len(title)
        details = {"title": title, "title_length": length}

        if length < 30:
            return {
                "warnings": [f"Title too short ({length} chars, aim 30–60): \"{title}\""],
                "max_points": 10, "earned_points": 6, "details": details,
            }
        if length > 60:
            return {
                "warnings": [f"Title too long ({length} chars, will truncate in SERPs): \"{title[:55]}…\""],
                "max_points": 10, "earned_points": 7, "details": details,
            }
        return {
            "passes": [f"Title tag optimal ({length} chars)"],
            "max_points": 10, "earned_points": 10, "details": details,
        }

    def _check_meta_description(self, soup, url, page) -> dict:
        meta = soup.find("meta", attrs={"name": "description"})
        if not meta or not meta.get("content"):
            return {
                "issues": ["Missing meta description"],
                "max_points": 10, "earned_points": 0,
                "details": {"meta_description": None},
            }

        desc = meta["content"].strip()
        length = len(desc)
        details = {"meta_description": desc, "meta_description_length": length}

        if length < 120:
            return {
                "warnings": [f"Meta description too short ({length} chars, aim 120–160)"],
                "max_points": 10, "earned_points": 6, "details": details,
            }
        if length > 160:
            return {
                "warnings": [f"Meta description too long ({length} chars, will be truncated)"],
                "max_points": 10, "earned_points": 7, "details": details,
            }
        return {
            "passes": [f"Meta description optimal ({length} chars)"],
            "max_points": 10, "earned_points": 10, "details": details,
        }

    def _check_h1(self, soup, url, page) -> dict:
        h1s = soup.find_all("h1")
        count = len(h1s)
        details = {"h1_count": count, "h1_text": [h.get_text(strip=True) for h in h1s]}

        if count == 0:
            return {
                "issues": ["No <h1> tag found — search engines use H1 as primary topic signal"],
                "max_points": 10, "earned_points": 0, "details": details,
            }
        if count > 1:
            return {
                "warnings": [f"Multiple H1 tags ({count}) — use exactly one H1 per page"],
                "max_points": 10, "earned_points": 5, "details": details,
            }
        return {
            "passes": [f"Single H1: \"{details['h1_text'][0][:60]}\""],
            "max_points": 10, "earned_points": 10, "details": details,
        }

    def _check_canonical(self, soup, url, page) -> dict:
        tag = soup.find("link", rel="canonical")
        if not tag:
            return {
                "issues": ["No canonical tag — risk of duplicate content issues"],
                "max_points": 10, "earned_points": 0,
                "details": {"canonical": None},
            }

        canonical = tag.get("href", "").strip()
        details = {"canonical": canonical}

        if not canonical:
            return {
                "issues": ["Canonical tag present but href is empty"],
                "max_points": 10, "earned_points": 2, "details": details,
            }

        # Compare ignoring trailing slash
        if url.rstrip("/") != canonical.rstrip("/"):
            return {
                "warnings": [f"Canonical points away from page URL: {canonical}"],
                "max_points": 10, "earned_points": 7, "details": details,
            }
        return {
            "passes": ["Self-referencing canonical tag present"],
            "max_points": 10, "earned_points": 10, "details": details,
        }

    def _check_robots_meta(self, soup, url, page) -> dict:
        tag = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
        content = tag.get("content", "").lower() if tag else ""
        details = {"robots_meta": content or "not set"}

        if "noindex" in content:
            return {
                "issues": [f"Page is set to noindex — will not appear in search results ({content})"],
                "max_points": 10, "earned_points": 0, "details": details,
            }
        if "nofollow" in content:
            return {
                "warnings": [f"Page links set to nofollow — may limit PageRank flow ({content})"],
                "max_points": 10, "earned_points": 7, "details": details,
            }
        return {
            "passes": ["No blocking robots meta directives"],
            "max_points": 10, "earned_points": 10, "details": details,
        }

    def _check_structured_data(self, soup, url, page) -> dict:
        """
        JSON-LD structured data is critical for both traditional SEO (rich results)
        and AEO (machine-readable entity signals for LLMs).
        """
        tags = soup.find_all("script", type="application/ld+json")
        schema_types = []
        parse_errors = 0

        for tag in tags:
            try:
                data = json.loads(tag.string or "")
                st = data.get("@type") or data.get("@graph", [{}])[0].get("@type")
                if st:
                    schema_types.append(st if isinstance(st, str) else str(st))
            except (json.JSONDecodeError, Exception):
                parse_errors += 1

        details = {
            "structured_data_types": schema_types,
            "structured_data_parse_errors": parse_errors,
        }

        if parse_errors and not schema_types:
            return {
                "issues": [f"JSON-LD found but failed to parse ({parse_errors} errors)"],
                "max_points": 15, "earned_points": 0, "details": details,
            }
        if not schema_types:
            return {
                "issues": ["No structured data (JSON-LD) found — add at minimum BreadcrumbList + TechArticle"],
                "max_points": 15, "earned_points": 0, "details": details,
            }
        return {
            "passes": [f"Structured data: {', '.join(schema_types)}"],
            "max_points": 15, "earned_points": 15, "details": details,
        }

    def _check_image_alts(self, soup, url, page) -> dict:
        images = soup.find_all("img")
        total = len(images)
        missing = [img.get("src", "?")[:60] for img in images if not img.get("alt")]
        details = {"total_images": total, "missing_alt_count": len(missing)}

        if total == 0:
            return {"passes": ["No images on page (no alt text needed)"],
                    "max_points": 5, "earned_points": 5, "details": details}
        if missing:
            pct = round((len(missing) / total) * 100)
            return {
                "warnings": [f"{len(missing)}/{total} images ({pct}%) missing alt text"],
                "max_points": 5,
                "earned_points": max(0, 5 - len(missing)),
                "details": details,
            }
        return {
            "passes": [f"All {total} images have alt text"],
            "max_points": 5, "earned_points": 5, "details": details,
        }

    def _check_heading_hierarchy(self, soup, url, page) -> dict:
        """
        Skipped heading levels (H1 → H3, skipping H2) break document structure
        and confuse both screen readers and search engine parsers.
        """
        levels = []
        for lvl in range(1, 7):
            for _ in soup.find_all(f"h{lvl}"):
                levels.append(lvl)

        skips = []
        for i in range(1, len(levels)):
            if levels[i] > levels[i - 1] + 1:
                skips.append(f"H{levels[i-1]} → H{levels[i]} (skipped level)")

        details = {"heading_sequence": levels, "skips": skips}

        if skips:
            return {
                "warnings": [f"Heading hierarchy skips: {'; '.join(skips[:3])}"],
                "max_points": 5, "earned_points": 2, "details": details,
            }
        return {
            "passes": ["Heading hierarchy is valid (no skipped levels)"],
            "max_points": 5, "earned_points": 5, "details": details,
        }

    def _check_internal_links(self, soup, url, page) -> dict:
        base_domain = urlparse(url).netloc
        internal = [
            a for a in soup.find_all("a", href=True)
            if urlparse(urljoin(url, a["href"])).netloc == base_domain
        ]
        count = len(internal)
        details = {"internal_link_count": count}

        if count == 0:
            return {
                "warnings": ["No internal links — important for crawlability and PageRank flow"],
                "max_points": 5, "earned_points": 0, "details": details,
            }
        if count < 3:
            return {
                "warnings": [f"Very few internal links ({count}) — add contextual links to related pages"],
                "max_points": 5, "earned_points": 3, "details": details,
            }
        return {
            "passes": [f"{count} internal links found"],
            "max_points": 5, "earned_points": 5, "details": details,
        }

    def _check_open_graph(self, soup, url, page) -> dict:
        og_title = soup.find("meta", property="og:title")
        og_desc = soup.find("meta", property="og:description")
        og_image = soup.find("meta", property="og:image")

        details = {
            "og_title": og_title["content"] if og_title else None,
            "og_description": og_desc["content"] if og_desc else None,
            "og_image": og_image["content"] if og_image else None,
        }

        present = sum(bool(v) for v in details.values())

        if present == 3:
            return {"passes": ["Open Graph complete (title, description, image)"],
                    "max_points": 5, "earned_points": 5, "details": details}
        if present > 0:
            missing = [k for k, v in details.items() if not v]
            return {
                "warnings": [f"Incomplete Open Graph — missing: {', '.join(missing)}"],
                "max_points": 5, "earned_points": 2, "details": details,
            }
        return {
            "issues": ["No Open Graph tags — add og:title, og:description, og:image"],
            "max_points": 5, "earned_points": 0, "details": details,
        }
