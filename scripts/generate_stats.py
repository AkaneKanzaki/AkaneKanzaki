#!/usr/bin/env python3
"""Generate animated, self-hosted GitHub profile cards."""

from collections import Counter
from pathlib import Path
import os
import urllib.error
import urllib.request
import json

from PIL import Image, ImageDraw, ImageFont

USERNAME = "AkaneKanzaki"
ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
WIDTH, HEIGHT = 560, 215
SCALE = 2
BACKGROUND = "#0d1117"
PANEL = "#161b22"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
ACCENT = "#f78166"
TRACK = "#30363d"

LANGUAGE_COLORS = {
    "C": "#b7c3bc", "C#": "#a9d56c", "C++": "#ff8da8", "CSS": "#a8bdde",
    "Dart": "#46d5c8", "Go": "#65d4e5", "HTML": "#ff9278", "Java": "#e6bd78",
    "JavaScript": "#f2d36c", "Kotlin": "#c0a1f2", "Lua": "#86aefa", "PHP": "#c9a76d",
    "Python": "#83b6ee", "Rust": "#e8a17d", "Shell": "#a1d771", "Swift": "#fb927b",
    "TypeScript": "#82aafa",
}

FONT_PATHS = {
    (False, False): ("C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    (False, True): ("C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    (True, False): ("C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    (True, True): ("C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
}
FONT_CACHE = {}


def font(size, mono=False, bold=False):
    key = (size, mono, bold)
    if key not in FONT_CACHE:
        candidates = FONT_PATHS[(mono, bold)]
        path = next((candidate for candidate in candidates if Path(candidate).is_file()), None)
        if path is None:
            raise RuntimeError(f"No {'monospace' if mono else 'sans-serif'} font found for card rendering")
        FONT_CACHE[key] = ImageFont.truetype(path, size * SCALE)
    return FONT_CACHE[key]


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


def text(draw, x, y, value, size, color, *, mono=False, bold=False, right=False):
    selected_font = font(size, mono, bold)
    x *= SCALE
    y *= SCALE
    if right:
        x -= draw.textlength(value, font=selected_font)
    draw.text((round(x), round(y)), value, font=selected_font, fill=color)


def rect(draw, x, y, width, height, fill, outline=None, line_width=1):
    box = (x * SCALE, y * SCALE, (x + width) * SCALE - 1, (y + height) * SCALE - 1)
    draw.rectangle(box, fill=fill, outline=outline, width=line_width * SCALE if outline else 1)


def line(draw, x1, y1, x2, y2, color, width=1):
    draw.line((x1 * SCALE, y1 * SCALE, x2 * SCALE, y2 * SCALE), fill=color, width=width * SCALE)


def new_card():
    image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), BACKGROUND)
    draw = ImageDraw.Draw(image)
    rect(draw, 0, 0, WIDTH, HEIGHT, BACKGROUND, BORDER)
    rect(draw, 0, 0, 5, HEIGHT, ACCENT)
    text(draw, 22, 17, "RIZKY  /  ENGINEERING LOG", 10, MUTED, bold=True)
    text(draw, 538, 18, "PUBLIC PROFILE / AKANEKANZAKI", 9, MUTED, mono=True, right=True)
    line(draw, 22, 39, 538, 39, BORDER)
    return image


def save_animated_gif(filename, image):
    frames = []
    segment_width = 28
    start = 22
    end = 538 - segment_width
    frame_count = 20
    for index in range(frame_count):
        frame = image.copy()
        draw = ImageDraw.Draw(frame)
        x = start + (end - start) * index / (frame_count - 1)
        tail_start = max(22, x - 13)
        if x > tail_start:
            line(draw, tail_start, 39, x, 39, "#65423d", 2)
        line(draw, x, 39, min(538, x + segment_width), 39, ACCENT, 2)
        frame = frame.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        frames.append(frame.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
    frames[0].save(
        ROOT / filename,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=130,
        loop=0,
        disposal=2,
        optimize=True,
    )


def generate_stats(profile, repositories):
    own_repos = [repo for repo in repositories if not repo["fork"]]
    stars = sum(repo["stargazers_count"] for repo in own_repos)
    values = [
        ("PUBLIC REPOSITORIES", str(profile["public_repos"])),
        ("STARS EARNED", str(stars)),
        ("FOLLOWERS", str(profile["followers"])),
        ("FOLLOWING", str(profile["following"])),
    ]
    image = new_card()
    draw = ImageDraw.Draw(image)
    for index, (label, value) in enumerate(values):
        column, row = index % 2, index // 2
        x, y = 22 + column * 264, 51 + row * 66
        rect(draw, x, y, 250, 58, PANEL, BORDER)
        text(draw, x + 14, y + 9, label, 9, MUTED, bold=True)
        text(draw, x + 14, y + 24, value, 25, TEXT, mono=True, bold=True)
        rect(draw, x + 220, y + 42, 16, 2, ACCENT)
    line(draw, 22, 185, 538, 185, BORDER)
    text(draw, 22, 192, "SOURCE  /  GITHUB PUBLIC API", 9, MUTED, mono=True)
    text(draw, 538, 192, "PROFILE SNAPSHOT", 9, MUTED, mono=True, right=True)
    save_animated_gif("stats.gif", image)


def generate_languages(repositories):
    totals = Counter()
    for repo in repositories:
        if repo["fork"]:
            continue
        for language, byte_count in request_json(repo["languages_url"]).items():
            totals[language] += byte_count

    top = totals.most_common(5)
    total_bytes = sum(totals.values())
    image = new_card()
    draw = ImageDraw.Draw(image)
    if not top or total_bytes == 0:
        text(draw, 22, 62, "NO LANGUAGE DATA IN PUBLIC REPOSITORIES YET", 12, MUTED)
    else:
        max_count = top[0][1]
        for index, (language, count) in enumerate(top):
            y = 57 + index * 23
            percent = count * 100 / total_bytes
            bar_width = 274 * count / max_count
            color = LANGUAGE_COLORS.get(language, MUTED)
            text(draw, 22, y, f"{index + 1:02}", 9, MUTED, mono=True)
            text(draw, 54, y - 1, language, 12, TEXT)
            rect(draw, 178, y, 274, 3, TRACK)
            rect(draw, 178, y, bar_width, 3, color)
            text(draw, 538, y, f"{percent:.1f}%", 10, MUTED, mono=True, right=True)
    line(draw, 22, 185, 538, 185, BORDER)
    text(draw, 22, 192, "LANGUAGES  /  PUBLIC, NON-FORK REPOSITORIES", 9, MUTED, mono=True)
    text(draw, 538, 192, "TOP FIVE BY SIZE", 9, MUTED, mono=True, right=True)
    save_animated_gif("languages.gif", image)


def main():
    profile = request_json(f"{API}/users/{USERNAME}")
    repositories = request_json(f"{API}/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated")
    generate_stats(profile, repositories)
    generate_languages(repositories)
    print("Generated stats.gif and languages.gif")


if __name__ == "__main__":
    main()
