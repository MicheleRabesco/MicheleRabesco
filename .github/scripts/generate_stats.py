"""Generate Gruvbox-themed GitHub stats and top-languages SVG cards."""

from __future__ import annotations

import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "MicheleRabesco")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "assets"

# Gruvbox Dark palette
BG = "#282828"
TITLE = "#fabd2f"
TEXT = "#ebdbb2"
MUTED = "#a89984"
ICON = "#fe8019"
TRACK = "#3c3836"

LANG_COLORS = {
    "Java": "#b07219",
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "SQL": "#e38c00",
    "TSQL": "#e38c00",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "C": "#555555",
    "C++": "#f34b7d",
    "Shell": "#89e051",
    "XML": "#0060ac",
}
FALLBACK_COLORS = ["#b8bb26", "#8ec07c", "#fabd2f", "#fe8019", "#d3869b", "#83a598"]


def github_get(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_stats(username: str) -> tuple[dict, list[tuple[str, float, str]]]:
    user = github_get(f"https://api.github.com/users/{username}")
    repos = github_get(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner"
    )

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in own_repos)
    total_forks = sum(r.get("forks_count", 0) for r in own_repos)

    lang_bytes: dict[str, int] = {}
    for repo in own_repos:
        langs_url = repo.get("languages_url")
        if not langs_url:
            continue
        langs = github_get(langs_url)
        for lang, count in langs.items():
            lang_bytes[lang] = lang_bytes.get(lang, 0) + count

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)[:6]
    top_langs: list[tuple[str, float, str]] = []
    for idx, (lang, count) in enumerate(sorted_langs):
        pct = (count / total_bytes) * 100
        color = LANG_COLORS.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])
        top_langs.append((lang, pct, color))

    stats = {
        "name": user.get("name") or username,
        "public_repos": user.get("public_repos", len(repos)),
        "own_repos": len(own_repos),
        "stars": total_stars,
        "forks": total_forks,
        "followers": user.get("followers", 0),
    }
    return stats, top_langs


def render_stats_svg(stats: dict) -> str:
    title = html.escape(f"{stats['name']}'s GitHub Stats")
    rows = [
        ("Public Repositories", str(stats["public_repos"])),
        ("Total Stars Earned", str(stats["stars"])),
        ("Total Forks", str(stats["forks"])),
        ("Followers", str(stats["followers"])),
    ]
    row_svg = []
    for i, (label, value) in enumerate(rows):
        y = 68 + i * 28
        row_svg.append(
            f'<circle cx="28" cy="{y - 4}" r="4" fill="{ICON}"/>'
            f'<text x="42" y="{y}" class="label">{html.escape(label)}</text>'
            f'<text x="275" y="{y}" text-anchor="end" class="value">{html.escape(value)}</text>'
        )

    return f"""<svg width="310" height="185" viewBox="0 0 310 185" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <style>
    .title {{ font: 600 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
    .label {{ font: 400 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; }}
    .value {{ font: 700 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
  </style>
  <rect width="310" height="185" rx="6" fill="{BG}"/>
  <text x="24" y="34" class="title">{title}</text>
  {"".join(row_svg)}
</svg>
"""


def render_langs_svg(top_langs: list[tuple[str, float, str]]) -> str:
    width = 310
    bar_x = 24
    bar_w = width - 48
    bar_y = 50
    bar_h = 8

    segments = []
    cur_x = float(bar_x)
    for lang, pct, color in top_langs:
        seg_w = max(2.0, (pct / 100.0) * bar_w)
        segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_items = []
    for idx, (lang, pct, color) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 138
        y = 84 + row * 24
        legend_items.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="5" fill="{color}"/>'
            f'<text x="{x + 16}" y="{y}" class="lang">{html.escape(lang)} <tspan class="pct">{pct:.1f}%</tspan></text>'
        )

    height = 84 + ((len(top_langs) + 1) // 2) * 24 + 14
    return f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <style>
    .title {{ font: 600 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TITLE}; }}
    .lang {{ font: 400 12px 'Segoe UI', Ubuntu, Sans-Serif; fill: {TEXT}; }}
    .pct {{ fill: {MUTED}; }}
  </style>
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4"/>
    </clipPath>
  </defs>
  <rect width="{width}" height="{height}" rx="6" fill="{BG}"/>
  <text x="24" y="34" class="title">Most Used Languages</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{TRACK}"/>
  <g clip-path="url(#bar-clip)">
    {"".join(segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stats, top_langs = collect_stats(USERNAME)
    (OUTPUT_DIR / "github-stats.svg").write_text(render_stats_svg(stats), encoding="utf-8")
    (OUTPUT_DIR / "top-langs.svg").write_text(render_langs_svg(top_langs), encoding="utf-8")
    print(f"Generated SVG cards for {USERNAME} in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
