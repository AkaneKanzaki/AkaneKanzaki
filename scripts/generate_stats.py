#!/usr/bin/env python3
"""Generate self-hosted GitHub profile stats SVGs from the GitHub REST API."""

from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

USERNAME = "AkaneKanzaki"
ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"

COLORS = {
    "C": "#555555", "C#": "#178600", "C++": "#f34b7d", "Dart": "#00b4ab",
    "Go": "#00add8", "HTML": "#e34c26", "Java": "#b07219", "JavaScript": "#f1e05a",
    "Kotlin": "#a97bff", "Lua": "#000080", "Python": "#3572a5", "Rust": "#dea584",
    "Shell": "#89e051", "Swift": "#f05138", "TypeScript": "#3178c6",
}


def request_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "AkaneKanzaki-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"GitHub API request failed for {url}: {error}") from error


def svg_header(title, description, width, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        '<rect x="0.5" y="0.5" width="99%" height="99%" rx="8" fill="#0d1117" stroke="#30363d"/>',
        '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI, sans-serif" fill="#e6edf3">',
    ]


def write_svg(filename, lines):
    lines.append("</g>")
    lines.append("</svg>")
    (ROOT / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_stats(profile, repositories):
    own_repos = [repo for repo in repositories if not repo["fork"]]
    stars = sum(repo["stargazers_count"] for repo in own_repos)
    values = [
        ("Public repositories", str(profile["public_repos"])),
        ("Stars earned", str(stars)),
        ("Followers", str(profile["followers"])),
        ("Following", str(profile["following"])),
    ]
    lines = svg_header(
        f"{USERNAME}'s GitHub stats",
        f"{profile['public_repos']} public repositories, {stars} stars, {profile['followers']} followers, {profile['following']} following",
        495, 195,
    )
    lines.extend([
        '<text x="24" y="37" font-size="18" font-weight="600">GitHub Stats</text>',
        '<text x="471" y="36" text-anchor="end" font-size="12" fill="#8b949e">AkaneKanzaki</text>',
        '<line x1="24" y1="52" x2="471" y2="52" stroke="#30363d"/>',
    ])
    for index, (label, value) in enumerate(values):
        y = 82 + index * 27
        lines.extend([
            f'<circle cx="31" cy="{y - 4}" r="3" fill="#58a6ff"/>',
            f'<text x="44" y="{y}" font-size="13" fill="#c9d1d9">{escape(label)}</text>',
            f'<text x="471" y="{y}" text-anchor="end" font-size="13" font-weight="600">{escape(value)}</text>',
        ])
    write_svg("stats.svg", lines)


def generate_languages(repositories):
    totals = Counter()
    for repo in repositories:
        if repo["fork"]:
            continue
        for language, byte_count in request_json(repo["languages_url"]).items():
            totals[language] += byte_count

    top = totals.most_common(5)
    total_bytes = sum(totals.values())
    lines = svg_header(f"{USERNAME}'s top languages", "Top five programming languages by bytes in non-fork public repositories", 495, 190)
    lines.extend([
        '<text x="24" y="37" font-size="18" font-weight="600">Top Languages</text>',
        '<text x="471" y="36" text-anchor="end" font-size="12" fill="#8b949e">by repository size</text>',
        '<line x1="24" y1="52" x2="471" y2="52" stroke="#30363d"/>',
    ])
    if not top or total_bytes == 0:
        lines.append('<text x="24" y="91" font-size="13" fill="#8b949e">No language data in public repositories yet.</text>')
    else:
        x = 24
        for language, count in top:
            width = 447 * count / total_bytes
            lines.append(f'<rect x="{x:.2f}" y="68" width="{width:.2f}" height="9" fill="{COLORS.get(language, "#8b949e")}"/>')
            x += width
        for index, (language, count) in enumerate(top):
            row = index % 3
            column = index // 3
            x = 24 + column * 226
            y = 105 + row * 27
            percent = count * 100 / total_bytes
            lines.extend([
                f'<circle cx="{x + 5}" cy="{y - 4}" r="4" fill="{COLORS.get(language, "#8b949e")}"/>',
                f'<text x="{x + 16}" y="{y}" font-size="13">{escape(language)}</text>',
                f'<text x="{x + 210}" y="{y}" text-anchor="end" font-size="12" fill="#8b949e">{percent:.1f}%</text>',
            ])
    write_svg("languages.svg", lines)


def main():
    profile = request_json(f"{API}/users/{USERNAME}")
    repositories = request_json(f"{API}/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated")
    generate_stats(profile, repositories)
    generate_languages(repositories)
    print("Generated stats.svg and languages.svg")


if __name__ == "__main__":
    main()
