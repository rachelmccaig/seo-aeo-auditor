# seo-aeo-auditor

A Python CLI tool that crawls developer documentation sites and scores each page across two dimensions:

1. **Technical SEO** — the on-page and structural signals that determine how well search engines can crawl, parse, and rank a page
2. **AEO/GEO readiness** — how well content is structured to be extracted and cited by AI-powered answer engines (Google AI Overviews, Perplexity, ChatGPT Search)

Built to audit multi-domain documentation properties like `docs.anthropic.com`, `anthropic.com`, and similar developer-facing sites where search visibility directly drives product adoption.

---

## Why AEO alongside technical SEO?

The search landscape is bifurcating. Traditional organic search (ten blue links) is being supplemented — and in some query categories, replaced — by AI-generated answer cards. For a company like Anthropic, this creates both risk and opportunity:

**Risk:** If `docs.anthropic.com` pages aren't structured for LLM extraction, Anthropic's documentation may not be cited when developers ask AI assistants about Claude's APIs, rate limits, model capabilities, or integration patterns.

**Opportunity:** Because AEO is still nascent, most documentation sites haven't been optimized for it yet. Early, deliberate investment in content structure and schema markup creates durable competitive advantage in AI-mediated discovery.

The two dimensions are complementary: technical SEO ensures pages are *crawlable and rankable*; AEO ensures they're *extractable and citable* in the new search paradigm.

---

## Installation

```bash
git clone https://github.com/your-username/seo-aeo-auditor.git
cd seo-aeo-auditor
pip install -r requirements.txt
```

**Requirements:** Python 3.10+, `requests`, `beautifulsoup4`, `lxml`

---

## Usage

```bash
# Audit the first 20 pages, output markdown
python audit.py https://docs.anthropic.com

# Crawl 50 pages, generate all report formats
python audit.py https://docs.anthropic.com --max-pages 50 --format all --output anthropic_audit

# Quick 5-page HTML preview
python audit.py https://docs.anthropic.com --max-pages 5 --format html --output preview
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--max-pages N` | 20 | Maximum pages to crawl |
| `--format` | markdown | `markdown`, `html`, `json`, or `all` |
| `--output FILENAME` | `audit_report` | Output filename base (no extension) |
| `--delay SECONDS` | 0.5 | Pause between requests (be a polite crawler) |

---

## What gets checked

### Technical SEO (100-point scale)

| Check | Signal | Points |
|-------|--------|--------|
| Title tag | Length 30–60 chars, descriptive | 10 |
| Meta description | Length 120–160 chars | 10 |
| H1 tag | Exactly one H1, keyword-relevant | 10 |
| Canonical tag | Self-referencing, present | 10 |
| Robots meta | No noindex/nofollow blocking | 10 |
| Structured data | Valid JSON-LD present | 15 |
| Image alt text | All `<img>` have alt attributes | 5 |
| Heading hierarchy | No skipped heading levels | 5 |
| Internal links | Minimum contextual linking | 5 |
| Open Graph | `og:title`, `og:description`, `og:image` | 5 |

### AEO/GEO Readiness (100-point scale)

| Dimension | What's measured | Weight |
|-----------|-----------------|--------|
| **Direct answer structure** | H1 + concise opening paragraph pattern; definitional statement in first 500 chars | 20 pts |
| **Q&A patterns** | FAQPage/HowTo JSON-LD schema; question-format headings with answer paragraphs | 20 pts |
| **Schema for AEO** | JSON-LD type coverage (FAQPage, TechArticle, BreadcrumbList); Article completeness (author, datePublished) | 20 pts |
| **Entity definitions** | `<dfn>` usage, definition lists, definitional sentence patterns, consistent entity repetition | 15 pts |
| **Snippet optimization** | Concise answer blocks (20–60 words); tables; ordered step lists; code blocks | 15 pts |
| **Content authority** | Word count depth; freshness dates; author attribution; outbound citations (E-E-A-T) | 10 pts |

---

## Sample output

```
============================================================
  SEO & AEO Auditor
  Target:    https://docs.anthropic.com
  Max pages: 20
  Output:    audit_report.md
============================================================

Phase 1/3: Crawling …
  Checking robots.txt … done
  [20/20] https://docs.anthropic.com/en/api/getting-started
✓ Crawled 20 pages

Phase 2/3: Analyzing …
  [ 20/ 20] https://docs.anthropic.com/en/api/rate-limits
✓ Analysis complete

Phase 3/3: Generating report …
  📄 Markdown: audit_report.md

============================================================
  Done!  20 pages · SEO avg 61/100 · AEO avg 43/100
  ⚠  12 critical issue(s) found — check the report.
============================================================
```

The markdown report shows per-page breakdowns:

```
### `https://docs.anthropic.com/en/api/getting-started`

**Technical SEO:** 72/100 | **AEO Score:** 38/100 (Grade: **D**)

**🔴 Issues:**
- No structured data (JSON-LD) — add at minimum BreadcrumbList + TechArticle
- No canonical tag — risk of duplicate content issues

**AEO Dimension Scores:**

- Direct Answer Structure: `████░░░░░░` 8/20 pts
- Qa Patterns:            `███░░░░░░░` 6/20 pts
- Schema For Aeo:         `░░░░░░░░░░` 0/20 pts
- Entity Definitions:     `████████░░` 12/15 pts
- Snippet Optimization:   `██████░░░░` 9/15 pts
- Content Authority:      `███████░░░` 7/10 pts

**📋 Top Recommendations:**
- Add a paragraph immediately after the H1 that directly answers the page topic.
- Add FAQPage JSON-LD schema to make Q&A pairs machine-readable for AI answer engines.
- Add "datePublished" to TechArticle JSON-LD — freshness is a key signal for AI answers.
```

---

## AEO scoring rationale

The AEO scoring rubric is based on:

- **Google's published guidance** on AI Overview eligibility factors, including E-E-A-T signals, structured data, and content freshness
- **Analysis of pages consistently cited** by Perplexity and ChatGPT Search across technical queries — FAQ schema + concise answer paragraphs appear at markedly higher rates
- **Schema.org documentation** for the types most relevant to developer documentation (`TechArticle`, `FAQPage`, `HowTo`, `BreadcrumbList`, `SoftwareApplication`)
- **LLM extraction patterns** — language models parse semantic structure (heading hierarchy, definition patterns, paragraph length) more reliably than prose density; this scoring weights accordingly

The six dimensions are weighted to reflect what matters most for documentation sites specifically. A marketing landing page would weight entity definitions differently than a technical reference page would.

---

## Architecture

```
seo-aeo-auditor/
├── audit.py                  # CLI entry point
├── auditor/
│   ├── crawler.py            # robots.txt-respecting BFS crawler
│   ├── technical_seo.py      # 10-check technical SEO analyzer
│   ├── aeo_scorer.py         # 6-dimension AEO/GEO scorer
│   └── reporter.py           # markdown / html / json output
├── examples/
│   └── sample_audit.md       # example output from a documentation site audit
└── requirements.txt
```

### Design decisions

**Breadth-first crawl, same domain only.** BFS surfaces shallow pages first (likely the highest-traffic ones), and same-domain scoping prevents accidentally crawling external links from docs.

**robots.txt compliance.** The crawler fetches and respects `robots.txt` before any page requests. This is standard practice; auditing tools that ignore robots.txt are both impolite and increasingly detectable.

**lxml parser.** Faster than `html.parser` for large documentation sites; more lenient on malformed markup than `html5lib`.

**No browser rendering.** The tool audits server-rendered HTML only. For JavaScript-rendered sites (Next.js, etc.), the technical SEO checks flag missing elements that would only appear post-render — useful for identifying SSR/SSG gaps that affect Googlebot's first crawl.

**JSON-LD only for structured data.** Microdata and RDFa are valid, but JSON-LD is Google's recommended format and the one most reliably parsed by LLMs. The tool checks for JSON-LD only and flags its absence.

---

## Limitations and known gaps

- **Core Web Vitals:** CWV (LCP, CLS, INP) require lab or field data from a browser. This tool can flag obvious performance issues (large uncompressed images, render-blocking resources in `<head>`) but cannot substitute for Lighthouse or PageSpeed Insights for CWV measurement.
- **JavaScript rendering:** Sites that rely on client-side rendering will show incomplete content in this tool. Pair with a headless browser (Puppeteer, Playwright) for JS-heavy sites.
- **Log file analysis:** Crawl budget analysis requires server-side log file access. This tool approximates crawlability via robots.txt + HTTP status codes, but true crawl budget optimization requires log data.
- **AEO scoring is heuristic:** AI answer engine ranking factors are not publicly documented in detail. The scoring rubric reflects current best-understanding and published patterns, not a definitive algorithmic specification.

---

## Contributing

Issues and PRs welcome. Areas of particular interest:

- Hreflang/international SEO checks (currently not implemented)
- PageSpeed Insights API integration for CWV data
- Redirect chain detection and redirect budget analysis
- Structured data validation against schema.org specs

---

## License

MIT
