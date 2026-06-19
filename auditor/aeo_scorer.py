"""
Answer Engine Optimization (AEO) & Generative Engine Optimization (GEO) scorer.

As search shifts from ten blue links toward AI-generated answers — Google AI Overviews,
Perplexity, ChatGPT Search, Claude.ai — content needs to be structured differently to
be extracted, cited, and surfaced by language models.

Traditional SEO optimizes for ranking signals (PageRank, keywords, CTR).
AEO/GEO optimizes for extractability: can an LLM cleanly pull a trustworthy,
well-scoped answer from this page, attribute it correctly, and present it to a user?

This scorer measures six dimensions of AEO readiness:

  1. Direct answer structure  — H1 + opening paragraph pattern
  2. Q&A patterns             — FAQ schema, question-format headings
  3. Schema for AEO           — JSON-LD types that signal answer-worthiness to LLMs
  4. Entity definitions       — clear definitions of key terms (what LLMs anchor on)
  5. Snippet optimization     — concise extractable answer blocks (20–60 words)
  6. Content authority        — length, freshness, attribution, citations

Scoring rubric informed by:
  - Google's documentation on AI Overviews eligibility factors
  - Perplexity's published guidance on content citation signals
  - Analysis of pages consistently cited in LLM-generated answers
  - schema.org documentation for answer-engine-relevant types
"""

import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

# Regex patterns that signal question-intent content
QUESTION_PATTERNS = [
    r"\bwhat\s+is\b", r"\bwhat\s+are\b", r"\bhow\s+to\b", r"\bhow\s+do\b",
    r"\bwhy\s+does\b", r"\bwhen\s+to\b", r"\bwhere\s+to\b", r"\bwho\s+is\b",
    r"\bcan\s+i\b", r"\bshould\s+i\b", r"\bwhat\s+does\b", r"\bhow\s+can\b",
]

# Patterns that indicate definitional/explanatory content — high AEO signal
DEFINITION_PATTERNS = [
    r"\bis\s+a\s+(?:type\s+of\s+)?",      # "X is a [type of] ..."
    r"\brefers\s+to\s+",                    # "X refers to ..."
    r"\bdefined\s+as\s+",                   # "X is defined as ..."
    r"\bmeans\s+that\s+",                   # "X means that ..."
    r"\ballows\s+you\s+to\s+",             # "X allows you to ..."
    r"\benables\s+(?:you\s+to\s+)?",       # "X enables ..."
    r"\bconsists\s+of\s+",                  # "X consists of ..."
    r"\brepresents\s+a\s+",                 # "X represents a ..."
]

# JSON-LD types with point values for AEO (higher = more extractable)
AEO_SCHEMA_VALUES = {
    "FAQPage": 40,
    "HowTo": 35,
    "TechArticle": 25,
    "Article": 20,
    "NewsArticle": 20,
    "BreadcrumbList": 15,
    "SoftwareApplication": 20,
    "Code": 15,
    "WebPage": 10,
    "Organization": 10,
    "Product": 15,
}


class AEOScorer:
    """
    Scores a crawled page across six AEO/GEO dimensions.

    Returns a dict with:
        total_score   int  (0–100)
        grade         str  (A–F)
        dimensions    dict with per-dimension detail
        strengths     list of positive signals
        recommendations  list of prioritized improvements
    """

    def score(self, page: dict) -> dict:
        soup: BeautifulSoup = page["soup"]
        url: str = page["url"]

        # Focus on main content block, excluding nav/header/footer noise
        main = self._get_main_content(soup)
        text = main.get_text(separator=" ", strip=True) if main else soup.get_text()

        result = {
            "url": url,
            "dimensions": {},
            "total_score": 0,
            "max_score": 100,
            "strengths": [],
            "recommendations": [],
        }

        dimensions = {
            "direct_answer_structure": (self._score_direct_answer, 20),
            "qa_patterns": (self._score_qa_patterns, 20),
            "schema_for_aeo": (self._score_schema_aeo, 20),
            "entity_definitions": (self._score_entity_definitions, 15),
            "snippet_optimization": (self._score_snippet_optimization, 15),
            "content_authority": (self._score_content_authority, 10),
        }

        total = 0
        for dim_name, (scorer_fn, max_pts) in dimensions.items():
            dim = scorer_fn(soup, text, url, page)
            dim["max_points"] = max_pts
            dim["earned_points"] = round((dim["raw_score"] / 100) * max_pts)
            total += dim["earned_points"]
            result["dimensions"][dim_name] = dim

            if dim["raw_score"] >= 70:
                result["strengths"].extend(dim.get("strengths", []))
            else:
                result["recommendations"].extend(dim.get("recommendations", []))

        result["total_score"] = total
        result["grade"] = self._grade(total)
        return result

    # ------------------------------------------------------------------
    # Dimension scorers
    # ------------------------------------------------------------------

    def _score_direct_answer(self, soup, text, url, page) -> dict:
        """
        AI answer engines prefer pages where the first ~150 words directly answer
        the apparent search query signalled by the H1.

        Strong pattern: H1 (query) → short definition paragraph (answer).
        Bonus if a TL;DR or summary block appears in the first screen.
        """
        score = 0
        strengths = []
        recommendations = []

        h1 = soup.find("h1")
        h1_text = h1.get_text(strip=True) if h1 else ""

        # Does H1 carry clear query intent?
        h1_is_question = any(re.search(p, h1_text, re.I) for p in QUESTION_PATTERNS)
        if h1_is_question:
            score += 20
            strengths.append(f'H1 is question-format (matches direct query intent): "{h1_text}"')
        elif len(h1_text.split()) >= 3:
            score += 10

        # Check the first paragraph immediately following the H1
        first_para_text = ""
        if h1:
            sib = h1.find_next_sibling()
            if sib and sib.name == "p":
                first_para_text = sib.get_text(strip=True)

        if first_para_text:
            wc = len(first_para_text.split())
            if 20 <= wc <= 100:
                score += 35
                strengths.append(f"Concise opening paragraph ({wc} words) — ideal for LLM extraction")
            elif wc < 20:
                score += 10
                recommendations.append(
                    "Opening paragraph is too brief. Expand to 50–100 words that directly answer "
                    "the H1's implied question."
                )
            else:
                score += 25
                recommendations.append(
                    f"Opening paragraph is long ({wc} words). Condense the first paragraph to "
                    "50–100 words — LLMs extract the most concise answer block."
                )
        else:
            recommendations.append(
                "Add a paragraph immediately after the H1 that directly answers the page topic. "
                "This is the single highest-leverage AEO change for most pages."
            )

        # Definition pattern in the first 500 chars
        early_text = text[:500]
        if any(re.search(p, early_text, re.I) for p in DEFINITION_PATTERNS):
            score += 25
            strengths.append("Definitional statement in opening content (strong LLM citation signal)")
        else:
            recommendations.append(
                'Add a clear definitional statement early in the page: '
                '"[Product/concept] is a [category] that [distinguishing capability]…" '
                "LLMs anchor on these patterns when building answers."
            )

        # TL;DR / summary block bonus
        tldr_signals = ["tl;dr", "summary", "in brief", "key takeaway", "overview", "tldr"]
        if any(sig in text.lower()[:400] for sig in tldr_signals):
            score += 20
            strengths.append("TL;DR / summary block in opening section — excellent for AI extraction")

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {"h1": h1_text, "first_para_words": len(first_para_text.split())},
        }

    def _score_qa_patterns(self, soup, text, url, page) -> dict:
        """
        FAQ-style content (question → answer pairs) is disproportionately cited in
        AI Overviews. This dimension detects both:
          a) FAQPage / HowTo JSON-LD schema
          b) Semantic Q&A structure: question-format headings + answer paragraphs
        """
        score = 0
        strengths = []
        recommendations = []
        found_faq_schema = False
        found_howto_schema = False
        question_headings = []

        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.string or "")
                st = data.get("@type", "")
                if st == "FAQPage":
                    found_faq_schema = True
                    q_count = len(data.get("mainEntity", []))
                    score += 40
                    strengths.append(f"FAQPage JSON-LD schema with {q_count} Q&A pairs")
                elif st == "HowTo":
                    found_howto_schema = True
                    score += 30
                    strengths.append("HowTo JSON-LD schema — great for procedural/tutorial queries")
            except Exception:
                pass

        # Semantic Q&A: question-format headings with answer paragraphs
        for level in ["h2", "h3", "h4"]:
            for heading in soup.find_all(level):
                h_text = heading.get_text(strip=True)
                is_question = h_text.endswith("?") or any(
                    re.match(p, h_text, re.I) for p in QUESTION_PATTERNS
                )
                if is_question:
                    next_p = heading.find_next_sibling("p")
                    if next_p:
                        answer_wc = len(next_p.get_text().split())
                        if 10 <= answer_wc <= 150:
                            question_headings.append(h_text)

        if question_headings:
            n = len(question_headings)
            score += min(40, n * 10)
            strengths.append(f"{n} question-format heading(s) with answer paragraphs found")

        if not found_faq_schema and not question_headings:
            recommendations.append(
                "Restructure key sections as Q&A: use question-format H2/H3 headings "
                "(\"How does X work?\") followed by a concise answer paragraph. "
                "Then add FAQPage JSON-LD to make the pairs machine-readable."
            )
        elif question_headings and not found_faq_schema:
            recommendations.append(
                f"You have {len(question_headings)} question-format headings — great start. "
                "Add FAQPage JSON-LD schema to make them explicit to search engines and LLMs."
            )

        # General question density in text
        q_pattern_hits = sum(1 for p in QUESTION_PATTERNS if re.search(p, text, re.I))
        if q_pattern_hits >= 4:
            score += 20
            strengths.append(f"High question-answer density ({q_pattern_hits} question patterns)")

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {
                "has_faq_schema": found_faq_schema,
                "has_howto_schema": found_howto_schema,
                "question_headings": question_headings,
            },
        }

    def _score_schema_aeo(self, soup, text, url, page) -> dict:
        """
        Structured data signals entity type and content category to LLMs and search
        engines. For AEO the highest-value types are: FAQPage, HowTo, TechArticle.

        Also checks that Article/TechArticle schemas include the freshness and
        attribution fields LLMs use for credibility assessment.
        """
        score = 0
        strengths = []
        recommendations = []
        found_schemas: dict = {}

        for tag in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(tag.string or "")
                st = data.get("@type") or ""
                if isinstance(st, list):
                    st = st[0]
                if st:
                    found_schemas[st] = data
                    score += AEO_SCHEMA_VALUES.get(st, 5)
            except Exception:
                pass

        if found_schemas:
            strengths.append(f"Structured data found: {', '.join(found_schemas.keys())}")

            # Check Article/TechArticle completeness
            for art_type in ["Article", "TechArticle", "NewsArticle"]:
                if art_type in found_schemas:
                    d = found_schemas[art_type]
                    if not d.get("author"):
                        recommendations.append(
                            f"Add \"author\" field to {art_type} JSON-LD — "
                            "LLMs use author attribution to assess content credibility"
                        )
                    if not d.get("datePublished"):
                        recommendations.append(
                            f"Add \"datePublished\" to {art_type} JSON-LD — "
                            "freshness is a key signal for time-sensitive AI answers"
                        )
                    if not d.get("dateModified"):
                        recommendations.append(f"Add \"dateModified\" to {art_type} JSON-LD")
        else:
            recommendations.append(
                "No structured data found. Priority order for a documentation page:\n"
                "  1. BreadcrumbList (navigation context)\n"
                "  2. TechArticle (content type signal)\n"
                "  3. FAQPage (for Q&A sections)\n"
                "All should be JSON-LD in <head> — zero rendering impact."
            )

        # HTML breadcrumbs without schema
        breadcrumbs = soup.select(
            "[aria-label*='breadcrumb'], nav.breadcrumb, .breadcrumbs, [class*='breadcrumb']"
        )
        if breadcrumbs and "BreadcrumbList" not in found_schemas:
            recommendations.append(
                "Breadcrumb nav detected in HTML but no BreadcrumbList JSON-LD. "
                "Add the schema to make the hierarchy machine-readable."
            )

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {"schemas_found": list(found_schemas.keys())},
        }

    def _score_entity_definitions(self, soup, text, url, page) -> dict:
        """
        LLMs build entity graphs from content on the web. Pages that clearly define
        key entities (products, APIs, concepts) are more likely to be cited as
        the authoritative source for questions about that entity.

        High signals: <dfn> tags, definition lists (<dl>/<dt>/<dd>),
        consistent entity repetition, and explicit definitional sentences.
        """
        score = 0
        strengths = []
        recommendations = []

        # Explicit definition markup
        dfn_tags = soup.find_all("dfn")
        if dfn_tags:
            score += 20
            strengths.append(f"{len(dfn_tags)} <dfn> element(s) — explicit entity definition markup")

        dl_elements = soup.find_all("dl")
        if dl_elements:
            dt_count = sum(len(dl.find_all("dt")) for dl in dl_elements)
            score += min(25, dt_count * 5)
            strengths.append(f"Definition lists with {dt_count} term(s) — great entity disambiguation")

        # Definitional sentence patterns
        definition_hits = [
            p for p in DEFINITION_PATTERNS if re.search(p, text, re.I)
        ]
        if len(definition_hits) >= 3:
            score += 30
            strengths.append(f"{len(definition_hits)} definitional patterns in content")
        elif definition_hits:
            score += 15
            recommendations.append("Add more definitional statements to strengthen entity authority")
        else:
            recommendations.append(
                "No entity definitions detected. For each key product/API/concept, "
                "add: \"[Term] is a [category] that [key differentiator]…\" "
                "These are the patterns LLMs use to identify authoritative entity pages."
            )

        # Emphasized terms (bold/strong) as entity signals
        emphasized = list({
            el.get_text(strip=True)
            for el in soup.find_all(["strong", "b"])
            if len(el.get_text(strip=True).split()) <= 4  # likely a term, not a sentence
        })
        if len(emphasized) >= 3:
            score += 15
            strengths.append(f"{len(emphasized)} distinct emphasized terms (entity signals)")

        # High-frequency content terms signal topic focus
        words = [w.lower() for w in text.split() if len(w) > 5]
        word_freq: dict[str, int] = {}
        for w in words:
            word_freq[w] = word_freq.get(w, 0) + 1
        high_freq = [w for w, c in word_freq.items() if c >= 5]
        if len(high_freq) >= 3:
            score += 10
            strengths.append(f"Consistent entity repetition ({len(high_freq)} key terms used 5+ times)")

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {
                "dfn_count": len(dfn_tags),
                "definition_list_terms": sum(len(dl.find_all("dt")) for dl in dl_elements),
                "definition_pattern_hits": len(definition_hits),
                "emphasized_term_count": len(emphasized),
            },
        }

    def _score_snippet_optimization(self, soup, text, url, page) -> dict:
        """
        Featured snippets, AI Overview answer cards, and Perplexity citations all
        favor concise, standalone paragraphs (20–60 words) that answer a specific
        question directly without requiring surrounding context.

        Also checks for tables and ordered lists, which LLMs frequently extract
        for comparison or step-by-step answer formats.
        """
        score = 0
        strengths = []
        recommendations = []
        snippet_candidates = []

        for p in soup.find_all("p"):
            p_text = p.get_text(strip=True)
            wc = len(p_text.split())
            if 20 <= wc <= 60:
                has_answer_structure = any(re.search(pat, p_text, re.I) for pat in DEFINITION_PATTERNS)
                if has_answer_structure:
                    snippet_candidates.append(p_text)

        if len(snippet_candidates) >= 3:
            score += 50
            strengths.append(
                f"{len(snippet_candidates)} snippet-ready paragraphs (20–60 words with answer structure)"
            )
        elif snippet_candidates:
            score += 25
            strengths.append(f"{len(snippet_candidates)} snippet-ready paragraph(s) found")
            recommendations.append(
                "Add more concise answer paragraphs (20–60 words with a clear answer structure). "
                "Aim for at least one per major section."
            )
        else:
            recommendations.append(
                "No snippet-ready content detected. Create paragraphs that are 20–60 words and "
                "directly answer a question — these are the blocks AI answer engines extract and cite."
            )

        # Tables — structured comparison content is frequently cited
        tables = soup.find_all("table")
        if tables:
            score += 20
            strengths.append(f"{len(tables)} table(s) — structured data frequently extracted by AI answers")

        # Ordered lists (step-by-step content)
        ol_elements = soup.find_all("ol")
        if ol_elements:
            total_items = sum(len(ol.find_all("li")) for ol in ol_elements)
            if total_items >= 3:
                score += 20
                strengths.append(f"Ordered list(s) with {total_items} steps — ideal for HowTo queries")

        # Code blocks (developer docs: code is a key extractable unit)
        code_blocks = soup.find_all(["pre", "code"])
        if len(code_blocks) >= 2:
            score += 10
            strengths.append(f"{len(code_blocks)} code blocks — important for developer query coverage")
        elif code_blocks:
            score += 5

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {
                "snippet_candidates": len(snippet_candidates),
                "tables": len(tables),
                "ordered_list_items": sum(len(ol.find_all("li")) for ol in ol_elements),
                "code_blocks": len(code_blocks),
            },
        }

    def _score_content_authority(self, soup, text, url, page) -> dict:
        """
        LLMs are more likely to cite content that signals authority: depth, recency,
        author attribution, and outbound citations to credible sources.
        These map to Google's E-E-A-T framework (Experience, Expertise,
        Authoritativeness, Trustworthiness).
        """
        score = 0
        strengths = []
        recommendations = []

        # Content depth
        word_count = len(text.split())
        if word_count >= 1000:
            score += 30
            strengths.append(f"Substantial content depth ({word_count:,} words)")
        elif word_count >= 500:
            score += 20
            strengths.append(f"Adequate content length ({word_count} words)")
        elif word_count >= 200:
            score += 10
            recommendations.append(
                f"Content is brief ({word_count} words). "
                "Expand to 500+ words — LLMs favor comprehensive, authoritative pages."
            )
        else:
            recommendations.append(
                f"Very thin content ({word_count} words). "
                "Significant expansion needed for both SEO and AEO coverage."
            )

        # Freshness signals
        freshness_patterns = [
            r"updated\s+(?:on\s+)?\w+\s+\d{4}",
            r"last\s+(?:updated|modified)",
            r"published\s+\w+\s+\d{4}",
            r"\d{4}-\d{2}-\d{2}",
            r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}",
        ]
        if any(re.search(p, text, re.I) for p in freshness_patterns):
            score += 20
            strengths.append("Date/freshness signal present — LLMs filter for recency on many queries")
        else:
            recommendations.append(
                "Add a visible \"Last updated\" date. "
                "AI answer engines use dates to assess whether content is current enough to cite."
            )

        # Author attribution (E-E-A-T signal)
        author_patterns = [
            r"by\s+[A-Z][a-z]+\s+[A-Z][a-z]+",
            r"\bauthor\s*:",
            r"written\s+by\b",
            r"contributed\s+by\b",
        ]
        if any(re.search(p, text, re.I) for p in author_patterns):
            score += 20
            strengths.append("Author attribution found — establishes E-E-A-T credibility")
        else:
            recommendations.append(
                "Add author attribution. This builds E-E-A-T signals "
                "(Experience, Expertise, Authoritativeness, Trustworthiness) "
                "that LLMs use to assess whether to cite a page."
            )

        # Outbound citations
        base_domain = urlparse(url).netloc
        ext_links = [
            a for a in soup.find_all("a", href=True)
            if a["href"].startswith("http")
            and urlparse(a["href"]).netloc != base_domain
        ]
        if len(ext_links) >= 3:
            score += 20
            strengths.append(f"{len(ext_links)} outbound citations (credibility signal)")
        elif ext_links:
            score += 10
        else:
            recommendations.append(
                "Add outbound links to authoritative sources (RFCs, research papers, official docs). "
                "Outbound citations are a credibility signal for both Google and LLMs."
            )

        # Heading-to-content ratio (well-structured docs)
        heading_count = len(soup.find_all(["h1", "h2", "h3", "h4"]))
        if heading_count >= 3 and word_count > 200:
            score += 10
            avg_section = round(word_count / heading_count)
            strengths.append(
                f"Well-structured: {heading_count} headings, ~{avg_section} words/section"
            )

        return {
            "raw_score": min(100, score),
            "strengths": strengths,
            "recommendations": recommendations,
            "details": {
                "word_count": word_count,
                "heading_count": heading_count,
                "external_links": len(ext_links),
            },
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_main_content(self, soup: BeautifulSoup):
        """Find the primary content block, excluding nav/header/footer noise."""
        for selector in [
            "main", "article", "[role='main']",
            ".content", "#content", ".docs-content",
            ".markdown-body", ".doc-content", "#main-content",
        ]:
            el = soup.select_one(selector)
            if el:
                return el
        return soup.find("body")

    def _grade(self, score: int) -> str:
        if score >= 85: return "A"
        if score >= 70: return "B"
        if score >= 55: return "C"
        if score >= 40: return "D"
        return "F"
