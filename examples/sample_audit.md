# SEO & AEO Audit: docs.anthropic.com
*2026-06-19 17:48:12 · 3 pages audited*

---

## Executive Summary

| Metric | Value |
|--------|-------|
| Average Technical SEO Score | **71/100** |
| Average AEO Readiness Score | **20/100** |
| Pages Audited | 3 |
| Critical Issues | 5 |
| Warnings | 6 |

### Most Common Issues

- **(2 pages)** No structured data (JSON-LD) found — add at minimum BreadcrumbList + T
- **(1 pages)** Missing meta description
- **(1 pages)** No canonical tag — risk of duplicate content issues
- **(1 pages)** No Open Graph tags — add og:title, og:description, og:image

---

## Page Results
*(sorted by AEO score, lowest first)*

### `https://docs.anthropic.com/en/api/messages`

**Technical SEO:** 38/100 &nbsp;|&nbsp; **AEO Score:** 0/100 (Grade: **F**)

**🔴 Issues:**
- Missing meta description
- No canonical tag — risk of duplicate content issues
- No structured data (JSON-LD) found — add at minimum BreadcrumbList + TechArticle
- No Open Graph tags — add og:title, og:description, og:image

**🟡 Warnings:**
- Title too short (8 chars, aim 30–60): "Messages"
- 1/1 images (100%) missing alt text
- Heading hierarchy skips: H1 → H3 (skipped level)
- No internal links — important for crawlability and PageRank flow

**AEO Dimension Scores:**

- Direct Answer Structure: `░░░░░░░░░░` 0/20 pts
- Qa Patterns: `░░░░░░░░░░` 0/20 pts
- Schema For Aeo: `░░░░░░░░░░` 0/20 pts
- Entity Definitions: `░░░░░░░░░░` 0/15 pts
- Snippet Optimization: `░░░░░░░░░░` 0/15 pts
- Content Authority: `░░░░░░░░░░` 0/10 pts

**📋 Top Recommendations:**
- Add a paragraph immediately after the H1 that directly answers the page topic. This is the single highest-leverage AEO change for most pages.
- Add a clear definitional statement early in the page: "[Product/concept] is a [category] that [distinguishing capability]…" LLMs anchor on these patterns when building answers.
- Restructure key sections as Q&A: use question-format H2/H3 headings ("How does X work?") followed by a concise answer paragraph. Then add FAQPage JSON-LD to make the pairs machine-readable.

---

### `https://docs.anthropic.com/en/api/rate-limits`

**Technical SEO:** 76/100 &nbsp;|&nbsp; **AEO Score:** 13/100 (Grade: **F**)

**🔴 Issues:**
- No structured data (JSON-LD) found — add at minimum BreadcrumbList + TechArticle

**🟡 Warnings:**
- Very few internal links (1) — add contextual links to related pages
- Incomplete Open Graph — missing: og_image

**AEO Dimension Scores:**

- Direct Answer Structure: `███░░░░░░░` 7/20 pts
- Qa Patterns: `░░░░░░░░░░` 0/20 pts
- Schema For Aeo: `░░░░░░░░░░` 0/20 pts
- Entity Definitions: `░░░░░░░░░░` 0/15 pts
- Snippet Optimization: `██░░░░░░░░` 4/15 pts
- Content Authority: `██░░░░░░░░` 2/10 pts

**📋 Top Recommendations:**
- Add a clear definitional statement early in the page: "[Product/concept] is a [category] that [distinguishing capability]…" LLMs anchor on these patterns when building answers.
- Restructure key sections as Q&A: use question-format H2/H3 headings ("How does X work?") followed by a concise answer paragraph. Then add FAQPage JSON-LD to make the pairs machine-readable.
- No structured data found. Priority order for a documentation page:
  1. BreadcrumbList (navigation context)
  2. TechArticle (content type signal)
  3. FAQPage (for Q&A sections)
All should be JSON-LD in <head> — zero rendering impact.

---

### `https://docs.anthropic.com/en/api/overview`

**Technical SEO:** 100/100 &nbsp;|&nbsp; **AEO Score:** 47/100 (Grade: **D**)

**AEO Dimension Scores:**

- Direct Answer Structure: `█████████░` 18/20 pts
- Qa Patterns: `███░░░░░░░` 6/20 pts
- Schema For Aeo: `██░░░░░░░░` 5/20 pts
- Entity Definitions: `██░░░░░░░░` 4/15 pts
- Snippet Optimization: `█████░░░░░` 8/15 pts
- Content Authority: `██████░░░░` 6/10 pts

**📋 Top Recommendations:**
- You have 3 question-format headings — great start. Add FAQPage JSON-LD schema to make them explicit to search engines and LLMs.
- Breadcrumb nav detected in HTML but no BreadcrumbList JSON-LD. Add the schema to make the hierarchy machine-readable.
- Add more concise answer paragraphs (20–60 words with a clear answer structure). Aim for at least one per major section.

---
