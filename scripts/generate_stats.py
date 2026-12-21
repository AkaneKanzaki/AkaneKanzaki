#!/usr/bin/env python3
"""Generate self-hosted GitHub profile stats SVGs from the GitHub REST API."""

from collections import Counter
from datetime import datetime, timezone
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
        '<rect x="0.5" y="0.5" width="559" height="214" fill="#f4f0e6" stroke="#d6cebe"/>',
        '<rect x="0.5" y="0.5" width="5" height="214" fill="#c64f3a"/>',
        '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif" fill="#202523">',
        '<text x="22" y="27" font-size="10" font-weight="600" letter-spacing="1.4" fill="#65706a">RIZKY  /  ENGINEERING LOG</text>',
        '<text x="538" y="27" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" letter-spacing=".7" fill="#65706a">PUBLIC PROFILE / AKANEKANZAKI</text>',
        '<line x1="22" y1="39" x2="538" y2="39" stroke="#d6cebe"/>',
    ]


def write_svg(filename, lines):
    lines.append("</g>")
    lines.append("</svg>")
    (ROOT / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_stats(profile, repositories):
    own_repos = [repo for repo in repositories if not repo["fork"]]
    stars = sum(repo["stargazers_count"] for repo in own_repos)
    values = [
        ("PUBLIC REPOSITORIES", str(profile["public_repos"])),
        ("STARS EARNED", str(stars)),
        ("FOLLOWERS", str(profile["followers"])),
        ("FOLLOWING", str(profile["following"])),
    ]
    lines = svg_header(
        f"{USERNAME}'s GitHub stats",
        f"{profile['public_repos']} public repositories, {stars} stars, {profile['followers']} followers, {profile['following']} following",
        560, 215,
    )
    for index, (label, value) in enumerate(values):
        column = index % 2
        row = index // 2
        x = 22 + column * 264
        y = 51 + row * 66
        lines.extend([
            f'<rect x="{x}" y="{y}" width="250" height="58" fill="#f8f5ed" stroke="#d6cebe"/>',
            f'<text x="{x + 14}" y="{y + 18}" font-size="9" font-weight="600" letter-spacing="1" fill="#65706a">{escape(label)}</text>',
            f'<text x="{x + 14}" y="{y + 47}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="25" font-weight="600" fill="#202523">{escape(value)}</text>',
            f'<rect x="{x + 220}" y="{y + 42}" width="16" height="2" fill="#c64f3a"/>',
        ])
    updated = datetime.now(timezone.utc).strftime("%Y.%m.%d")
    lines.extend([
        '<line x1="22" y1="185" x2="538" y2="185" stroke="#d6cebe"/>',
        '<text x="22" y="201" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#65706a">SOURCE  /  GITHUB PUBLIC API</text>',
        f'<text x="538" y="201" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#65706a">UPDATED  /  {updated}</text>',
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
    lines = svg_header(
        f"{USERNAME}'s top languages",
        "Top five programming languages by bytes in non-fork public repositories",
        560, 215,
    )
    if not top or total_bytes == 0:
        lines.append('<text x="22" y="91" font-size="13" fill="#65706a">No language data in public repositories yet.</text>')
    else:
        max_count = top[0][1]
        for index, (language, count) in enumerate(top):
            y = 66 + index * 23
            percent = count * 100 / total_bytes
            width = 274 * count / max_count
            color = COLORS.get(language, "#65706a")
            lines.extend([
                f'<text x="22" y="{y}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#65706a">{index + 1:02}</text>',
                f'<text x="54" y="{y}" font-size="12" font-weight="500">{escape(language)}</text>',
                f'<rect x="178" y="{y - 9}" width="274" height="3" fill="#e0d9cb"/>',
                f'<rect x="178" y="{y - 9}" width="{width:.2f}" height="3" fill="{color}"/>',
                f'<text x="538" y="{y}" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#65706a">{percent:.1f}%</text>',
            ])
    updated = datetime.now(timezone.utc).strftime("%Y.%m.%d")
    lines.extend([
        '<line x1="22" y1="185" x2="538" y2="185" stroke="#d6cebe"/>',
        '<text x="22" y="201" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#65706a">LANGUAGES  /  PUBLIC, NON-FORK REPOSITORIES</text>',
        f'<text x="538" y="201" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#65706a">UPDATED  /  {updated}</text>',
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
