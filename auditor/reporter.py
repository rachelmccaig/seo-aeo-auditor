"""
Report generator for SEO & AEO audit results.

Supports three output formats:
  - markdown  Clean human-readable report for GitHub/docs
  - json      Machine-readable for downstream analysis or dashboards
  - html      Self-contained visual report with score bars and color coding
  - all       Writes all three
"""

import json
from datetime import datetime
from urllib.parse import urlparse


class ReportGenerator:
    """
    Assembles audit results into reports.

    Args:
        root_url:  The site that was audited.
        results:   List of per-page result dicts from the audit pipeline.
    """

    def __init__(self, root_url: str, results: list[dict]):
        self.root_url = root_url
        self.domain = urlparse(root_url).netloc
        self.results = results
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save(self, filename_base: str, format: str = "markdown") -> None:
        formats = [format] if format != "all" else ["markdown", "json", "html"]
        ext_map = {"markdown": "md", "json": "json", "html": "html"}

        for fmt in formats:
            ext = ext_map[fmt]
            path = f"{filename_base}.{ext}"
            getattr(self, f"_save_{fmt}")(path)

    # ------------------------------------------------------------------
    # Format writers
    # ------------------------------------------------------------------

    def _save_markdown(self, path: str) -> None:
        stats = self._summary()
        lines = []

        lines += [
            f"# SEO & AEO Audit: {self.domain}",
            f"*{self.timestamp} · {stats['pages']} pages audited*",
            "",
            "---",
            "",
            "## Executive Summary",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Average Technical SEO Score | **{stats['avg_seo']}/100** |",
            f"| Average AEO Readiness Score | **{stats['avg_aeo']}/100** |",
            f"| Pages Audited | {stats['pages']} |",
            f"| Critical Issues | {stats['issues']} |",
            f"| Warnings | {stats['warnings']} |",
            "",
        ]

        if stats["top_issues"]:
            lines += ["### Most Common Issues", ""]
            for issue, count in stats["top_issues"]:
                lines.append(f"- **({count} pages)** {issue}")
            lines.append("")

        lines += ["---", "", "## Page Results", "*(sorted by AEO score, lowest first)*", ""]

        for r in sorted(self.results, key=lambda x: x["aeo"]["total_score"]):
            seo = r["seo"]
            aeo = r["aeo"]

            lines += [
                f"### `{r['url']}`",
                "",
                f"**Technical SEO:** {seo['score']}/100 &nbsp;|&nbsp; "
                f"**AEO Score:** {aeo['total_score']}/100 (Grade: **{aeo['grade']}**)",
                "",
            ]

            if seo["issues"]:
                lines += ["**🔴 Issues:**"]
                lines += [f"- {i}" for i in seo["issues"]]
                lines.append("")

            if seo["warnings"]:
                lines += ["**🟡 Warnings:**"]
                lines += [f"- {w}" for w in seo["warnings"][:5]]
                lines.append("")

            lines += ["**AEO Dimension Scores:**", ""]
            for dim, data in aeo["dimensions"].items():
                label = dim.replace("_", " ").title()
                pct = round((data["earned_points"] / data["max_points"]) * 100)
                bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
                lines.append(f"- {label}: `{bar}` {data['earned_points']}/{data['max_points']} pts")
            lines.append("")

            if aeo["recommendations"]:
                lines += ["**📋 Top Recommendations:**"]
                lines += [f"- {rec}" for rec in aeo["recommendations"][:3]]
                lines.append("")

            lines += ["---", ""]

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"  📄 Markdown: {path}")

    def _save_json(self, path: str) -> None:
        output = {
            "metadata": {
                "root_url": self.root_url,
                "generated": self.timestamp,
                "pages_audited": len(self.results),
            },
            "summary": self._summary(),
            "pages": [
                {
                    "url": r["url"],
                    "seo_score": r["seo"]["score"],
                    "aeo_score": r["aeo"]["total_score"],
                    "aeo_grade": r["aeo"]["grade"],
                    "seo_issues": r["seo"]["issues"],
                    "seo_warnings": r["seo"]["warnings"],
                    "aeo_dimensions": {
                        k: {
                            "earned": v["earned_points"],
                            "max": v["max_points"],
                            "pct": round((v["earned_points"] / v["max_points"]) * 100),
                        }
                        for k, v in r["aeo"]["dimensions"].items()
                    },
                    "top_recommendations": r["aeo"]["recommendations"][:5],
                }
                for r in self.results
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)
        print(f"  📄 JSON:     {path}")

    def _save_html(self, path: str) -> None:
        stats = self._summary()
        cards_html = ""

        for r in sorted(self.results, key=lambda x: x["aeo"]["total_score"]):
            seo = r["seo"]
            aeo = r["aeo"]

            def score_color(s):
                if s >= 70: return "#22c55e"
                if s >= 50: return "#f59e0b"
                return "#ef4444"

            issues_html = "".join(
                f'<li class="issue">🔴 {i}</li>' for i in seo["issues"]
            )
            warnings_html = "".join(
                f'<li class="warning">🟡 {w}</li>' for w in seo["warnings"][:4]
            )
            recs_html = "".join(
                f"<li>{rec[:120]}</li>" for rec in aeo["recommendations"][:3]
            )

            dim_bars_html = ""
            for dim, data in aeo["dimensions"].items():
                pct = round((data["earned_points"] / data["max_points"]) * 100)
                label = dim.replace("_", " ").title()
                color = score_color(pct)
                dim_bars_html += f"""
                    <div class="dim-row">
                        <span class="dim-label">{label}</span>
                        <div class="bar-track">
                            <div class="bar-fill" style="width:{pct}%;background:{color}"></div>
                        </div>
                        <span class="dim-pts">{data['earned_points']}/{data['max_points']}</span>
                    </div>"""

            cards_html += f"""
            <div class="card">
                <div class="card-url">{r['url']}</div>
                <div class="pills">
                    <span class="pill" style="background:{score_color(seo['score'])}">
                        SEO {seo['score']}/100
                    </span>
                    <span class="pill" style="background:{score_color(aeo['total_score'])}">
                        AEO {aeo['total_score']}/100 · {aeo['grade']}
                    </span>
                </div>
                <div class="two-col">
                    <div>
                        <h4>Technical SEO</h4>
                        <ul>{issues_html}{warnings_html}
                            {"<li class='ok'>✅ No critical issues</li>" if not seo['issues'] and not seo['warnings'] else ""}
                        </ul>
                    </div>
                    <div>
                        <h4>AEO Dimensions</h4>
                        <div class="dims">{dim_bars_html}</div>
                    </div>
                </div>
                {f'<div class="recs"><h4>Recommendations</h4><ul>{recs_html}</ul></div>' if recs_html else ""}
            </div>"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SEO & AEO Audit · {self.domain}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #0f172a; color: #e2e8f0;
    padding: 2rem; max-width: 1100px; margin: 0 auto;
  }}
  h1 {{ font-size: 1.75rem; color: #f8fafc; margin-bottom: 0.25rem; }}
  .subtitle {{ color: #64748b; margin-bottom: 2rem; font-size: 0.9rem; }}
  h2 {{ font-size: 1.2rem; color: #f1f5f9; margin: 2rem 0 1rem; }}
  h4 {{ font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;
        color: #94a3b8; margin-bottom: 0.6rem; }}

  .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
               gap: 1rem; margin-bottom: 2.5rem; }}
  .stat {{ background: #1e293b; border-radius: 8px; padding: 1.25rem; text-align: center; }}
  .stat-val {{ font-size: 2rem; font-weight: 700; color: #38bdf8; }}
  .stat-label {{ font-size: 0.75rem; color: #64748b; margin-top: 0.25rem; }}

  .card {{
    background: #1e293b; border-radius: 8px; padding: 1.5rem;
    margin-bottom: 1.5rem; border-left: 4px solid #334155;
  }}
  .card-url {{ font-size: 0.8rem; color: #64748b; word-break: break-all; margin-bottom: 0.75rem; }}
  .pills {{ display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1rem; }}
  .pill {{
    padding: 0.2rem 0.75rem; border-radius: 999px;
    font-size: 0.78rem; font-weight: 600; color: white;
  }}

  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }}
  @media (max-width: 650px) {{ .two-col {{ grid-template-columns: 1fr; }} }}

  ul {{ list-style: none; }}
  li {{
    font-size: 0.82rem; padding: 0.3rem 0;
    border-bottom: 1px solid #334155; color: #94a3b8;
    line-height: 1.4;
  }}
  li.issue {{ color: #fca5a5; }}
  li.warning {{ color: #fcd34d; }}
  li.ok {{ color: #86efac; }}

  .dims {{ display: flex; flex-direction: column; gap: 0.5rem; }}
  .dim-row {{ display: flex; align-items: center; gap: 0.5rem; }}
  .dim-label {{ font-size: 0.72rem; color: #94a3b8; width: 170px; flex-shrink: 0; }}
  .bar-track {{ flex: 1; height: 7px; background: #334155; border-radius: 4px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 4px; }}
  .dim-pts {{ font-size: 0.7rem; color: #475569; width: 30px; text-align: right; flex-shrink: 0; }}

  .recs {{
    margin-top: 1rem; padding-top: 1rem; border-top: 1px solid #1e3a5f;
  }}
  .recs li {{ color: #a5b4fc; }}

  footer {{ text-align: center; color: #334155; font-size: 0.78rem; margin-top: 3rem; }}
  footer a {{ color: #38bdf8; text-decoration: none; }}
</style>
</head>
<body>

<h1>SEO & AEO Audit</h1>
<p class="subtitle">{self.domain} · {self.timestamp} · {stats['pages']} pages</p>

<div class="summary">
  <div class="stat"><div class="stat-val">{stats['avg_seo']}</div><div class="stat-label">Avg SEO Score</div></div>
  <div class="stat"><div class="stat-val">{stats['avg_aeo']}</div><div class="stat-label">Avg AEO Score</div></div>
  <div class="stat"><div class="stat-val">{stats['pages']}</div><div class="stat-label">Pages Audited</div></div>
  <div class="stat"><div class="stat-val">{stats['issues']}</div><div class="stat-label">Issues</div></div>
  <div class="stat"><div class="stat-val">{stats['warnings']}</div><div class="stat-label">Warnings</div></div>
</div>

<h2>Page Results <span style="color:#475569;font-size:0.85rem;font-weight:normal">(lowest AEO score first)</span></h2>

{cards_html}

<footer>
  Generated by <a href="https://github.com/your-username/seo-aeo-auditor">seo-aeo-auditor</a>
</footer>

</body>
</html>"""

        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"  📄 HTML:     {path}")

    # ------------------------------------------------------------------
    # Stats helper
    # ------------------------------------------------------------------

    def _summary(self) -> dict:
        seo_scores = [r["seo"]["score"] for r in self.results]
        aeo_scores = [r["aeo"]["total_score"] for r in self.results]

        all_issues = [i for r in self.results for i in r["seo"]["issues"]]
        all_warnings = [w for r in self.results for w in r["seo"]["warnings"]]

        # Most common issues (normalized to first 70 chars)
        freq: dict[str, int] = {}
        for i in all_issues:
            k = i[:70]
            freq[k] = freq.get(k, 0) + 1
        top_issues = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "pages": len(self.results),
            "avg_seo": round(sum(seo_scores) / len(seo_scores)) if seo_scores else 0,
            "avg_aeo": round(sum(aeo_scores) / len(aeo_scores)) if aeo_scores else 0,
            "issues": len(all_issues),
            "warnings": len(all_warnings),
            "top_issues": top_issues,
        }
