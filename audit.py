#!/usr/bin/env python3
"""
seo-aeo-auditor — CLI entry point

Usage:
    python audit.py <url> [options]

Examples:
    python audit.py https://docs.anthropic.com --max-pages 30
    python audit.py https://docs.anthropic.com --format all --output anthropic_audit
    python audit.py https://docs.example.com --max-pages 5 --format html
"""

import argparse
import sys

from auditor.crawler import SiteCrawler
from auditor.technical_seo import TechnicalSEOAnalyzer
from auditor.aeo_scorer import AEOScorer
from auditor.reporter import ReportGenerator


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="audit.py",
        description=(
            "SEO & AEO Audit Tool for Developer Documentation Sites\n\n"
            "Crawls a site and scores each page on:\n"
            "  • Technical SEO (titles, canonicals, structured data, headings, …)\n"
            "  • AEO/GEO readiness (how well content can be extracted by AI answer engines)"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python audit.py https://docs.anthropic.com
  python audit.py https://docs.anthropic.com --max-pages 50 --format all
  python audit.py https://docs.example.com --output my_report --format html
        """,
    )

    parser.add_argument(
        "url",
        help="Root URL of the site to audit (e.g. https://docs.anthropic.com)",
    )
    parser.add_argument(
        "--max-pages", "-n",
        type=int, default=20,
        metavar="N",
        help="Max pages to crawl (default: 20)",
    )
    parser.add_argument(
        "--output", "-o",
        default="audit_report",
        metavar="FILENAME",
        help="Output filename base, no extension (default: audit_report)",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "html", "json", "all"],
        default="markdown",
        help="Report format (default: markdown)",
    )
    parser.add_argument(
        "--delay", "-d",
        type=float, default=0.5,
        metavar="SECONDS",
        help="Delay between requests in seconds (default: 0.5 — be a polite crawler)",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    print(f"\n{'='*60}")
    print(f"  SEO & AEO Auditor")
    print(f"  Target:    {args.url}")
    print(f"  Max pages: {args.max_pages}")
    print(f"  Output:    {args.output}.{args.format if args.format != 'all' else '*'}")
    print(f"{'='*60}\n")

    # ── 1. Crawl ──────────────────────────────────────────────────────
    print("Phase 1/3: Crawling …")
    crawler = SiteCrawler(args.url, max_pages=args.max_pages, delay=args.delay)
    pages = crawler.crawl()

    if not pages:
        print("❌ No pages crawled. Check the URL and your network connection.")
        return 1

    print(f"✓ Crawled {len(pages)} pages\n")

    # ── 2. Analyze ────────────────────────────────────────────────────
    print("Phase 2/3: Analyzing …")
    seo_analyzer = TechnicalSEOAnalyzer()
    aeo_scorer = AEOScorer()
    results = []

    for i, page in enumerate(pages):
        label = page["url"][:72]
        print(f"  [{i+1:>3}/{len(pages)}] {label:<72}", end="\r", flush=True)

        seo_result = seo_analyzer.analyze(page)
        aeo_result = aeo_scorer.score(page)

        results.append({
            "url": page["url"],
            "seo": seo_result,
            "aeo": aeo_result,
        })

    print(f"\n✓ Analysis complete\n")

    # ── 3. Report ─────────────────────────────────────────────────────
    print("Phase 3/3: Generating report …")
    reporter = ReportGenerator(args.url, results)
    reporter.save(args.output, args.format)

    # Summary to console
    seo_avg = round(sum(r["seo"]["score"] for r in results) / len(results))
    aeo_avg = round(sum(r["aeo"]["total_score"] for r in results) / len(results))
    issues  = sum(len(r["seo"]["issues"]) for r in results)

    print(f"\n{'='*60}")
    print(f"  Done!  {len(results)} pages · SEO avg {seo_avg}/100 · AEO avg {aeo_avg}/100")
    if issues:
        print(f"  ⚠  {issues} critical issue(s) found — check the report.")
    print(f"{'='*60}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
