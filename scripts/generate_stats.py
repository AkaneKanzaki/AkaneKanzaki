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
    "C": "#b7c3bc", "C#": "#a9d56c", "C++": "#ff8da8", "CSS": "#a8bdde",
    "Dart": "#46d5c8", "Go": "#65d4e5", "HTML": "#ff9278", "Java": "#e6bd78",
    "JavaScript": "#f2d36c", "Kotlin": "#c0a1f2", "Lua": "#86aefa", "PHP": "#c9a76d",
    "Python": "#83b6ee", "Rust": "#e8a17d", "Shell": "#a1d771", "Swift": "#fb927b",
    "TypeScript": "#82aafa",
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
        '<rect x="0.5" y="0.5" width="559" height="214" fill="#121916" stroke="#34413a"/>',
        '<rect x="0.5" y="0.5" width="5" height="214" fill="#e87961"/>',
        '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif" fill="#eeeade">',
        '<text x="22" y="27" font-size="10" font-weight="600" letter-spacing="1.4" fill="#aab4a9">RIZKY  /  ENGINEERING LOG</text>',
        '<text x="538" y="27" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" letter-spacing=".7" fill="#aab4a9">PUBLIC PROFILE / AKANEKANZAKI</text>',
        '<line x1="22" y1="39" x2="538" y2="39" stroke="#34413a"/>',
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
            f'<rect x="{x}" y="{y}" width="250" height="58" fill="#1b2420" stroke="#34413a"/>',
            f'<text x="{x + 14}" y="{y + 18}" font-size="9" font-weight="600" letter-spacing="1" fill="#aab4a9">{escape(label)}</text>',
            f'<text x="{x + 14}" y="{y + 47}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="25" font-weight="600" fill="#f2eee3">{escape(value)}</text>',
            f'<rect x="{x + 220}" y="{y + 42}" width="16" height="2" fill="#e87961"/>',
        ])
    updated = datetime.now(timezone.utc).strftime("%Y.%m.%d")
    lines.extend([
        '<line x1="22" y1="185" x2="538" y2="185" stroke="#34413a"/>',
        '<text x="22" y="201" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#aab4a9">SOURCE  /  GITHUB PUBLIC API</text>',
        f'<text x="538" y="201" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#aab4a9">UPDATED  /  {updated}</text>',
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
        lines.append('<text x="22" y="91" font-size="13" fill="#aab4a9">No language data in public repositories yet.</text>')
    else:
        max_count = top[0][1]
        for index, (language, count) in enumerate(top):
            y = 66 + index * 23
            percent = count * 100 / total_bytes
            width = 274 * count / max_count
            color = COLORS.get(language, "#aab4a9")
            lines.extend([
                f'<text x="22" y="{y}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#aab4a9">{index + 1:02}</text>',
                f'<text x="54" y="{y}" font-size="12" font-weight="500">{escape(language)}</text>',
                f'<rect x="178" y="{y - 9}" width="274" height="3" fill="#303b34"/>',
                f'<rect x="178" y="{y - 9}" width="{width:.2f}" height="3" fill="{color}"/>',
                f'<text x="538" y="{y}" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#aab4a9">{percent:.1f}%</text>',
            ])
    updated = datetime.now(timezone.utc).strftime("%Y.%m.%d")
    lines.extend([
        '<line x1="22" y1="185" x2="538" y2="185" stroke="#34413a"/>',
        '<text x="22" y="201" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#aab4a9">LANGUAGES  /  PUBLIC, NON-FORK REPOSITORIES</text>',
        f'<text x="538" y="201" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9" fill="#aab4a9">UPDATED  /  {updated}</text>',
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
