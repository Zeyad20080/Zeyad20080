"""Render the GitHub profile from the account's public repository catalog."""

import argparse
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Zeyad20080"
INK = "#eef1d8"
SOFT = "#a8c1b5"
GOLD = "#ffcb78"
MINT = "#7af4bd"
BOARD = "#0e2528"


def public_repositories():
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "zeyad-profile"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    repositories = []
    for page in range(1, 101):
        url = f"https://api.github.com/users/{OWNER}/repos?per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=20) as result:
            batch = json.load(result)
        if not isinstance(batch, list):
            raise ValueError("GitHub returned an unexpected repository response")
        repositories.extend(batch)
        if len(batch) < 100:
            return repositories
    raise RuntimeError("Repository pagination exceeded the expected page limit")


def catalog(rows):
    repos = [
        repo for repo in rows
        if not (repo.get("private") or repo.get("fork") or repo.get("archived"))
        and repo["name"].casefold() != OWNER.casefold()
    ]
    return sorted(repos, key=lambda repo: repo["created_at"], reverse=True)


def font(size, bold=False):
    name = "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"
    ubuntu = Path("/usr/share/fonts/truetype/dejavu") / name
    local = "/System/Library/Fonts/Menlo.ttc"
    return ImageFont.truetype(str(ubuntu if ubuntu.exists() else local), size)


def panel(repos, languages, output):
    image = Image.new("RGB", (900, 420), "#0a171a")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((5, 5, 894, 414), 22, fill=BOARD, outline="#365957", width=2)
    for x in range(25, 899, 24):
        for y in range(25, 411, 24):
            draw.point((x, y), fill="#356062")

    def text(x, y, value, size, fill=INK, bold=False):
        draw.text((x, y), value, fill=fill, font=font(size, bold), anchor="lt")

    def trace(points, color):
        draw.line(points, fill=color, width=2, joint="curve")
        for x, y in (points[0], points[-1]):
            draw.ellipse((x-4, y-4, x+4, y+4), fill=BOARD, outline=color, width=2)

    for points in (
        [(565, 65), (598, 65), (616, 47), (856, 47)],
        [(558, 267), (610, 267), (626, 283), (854, 283)],
        [(51, 271), (85, 271), (96, 282), (305, 282)],
        [(490, 280), (522, 280), (538, 264)],
    ):
        trace(points, "#41766c")
    draw.rounded_rectangle((603, 71, 860, 256), 13, fill="#142f32", outline="#537c69", width=2)
    draw.ellipse((737, 91, 809, 163), fill="#db9e64")
    draw.polygon([(624, 223), (680, 142), (729, 218)], fill="#537867")
    draw.polygon([(668, 223), (735, 123), (803, 222)], fill="#9abb92")
    draw.polygon([(737, 123), (803, 222), (758, 222)], fill="#658e79")
    draw.polygon([(774, 223), (811, 163), (843, 223)], fill="#6e9580")
    draw.line((618, 223, 846, 223), fill=GOLD, width=2)
    for x, end in [(638, 665), (687, 731), (744, 765), (791, 829)]:
        draw.line((x, 234, end, 234), fill="#4e887f", width=2)

    text(44, 39, "CAIRO  /  ENGINEERING WORKBENCH", 17, MINT, True)
    text(41, 83, "ZEYAD", 66, INK, True)
    text(41, 148, "OSAMA", 66, INK, True)
    text(46, 232, "C++  /  DIGITAL LOGIC  /  PYTHON", 17, SOFT)
    for x, label, value, color in (
        (44, "PUBLIC PROJECTS", str(len(repos)).zfill(2), MINT),
        (320, "REPO LANGUAGES", str(len(languages)).zfill(2), MINT),
        (596, "NEWEST PROJECT", repos[0]["name"] if repos else "—", GOLD),
    ):
        draw.rounded_rectangle((x, 306, x+259, 382), 9, fill="#173436", outline="#476964", width=1)
        text(x+15, 320, label, 13, SOFT, True)
        shown = value if len(value) <= 21 else value[:20] + "…"
        text(x+15, 344, shown, 24 if len(shown) <= 15 else 17, color, True)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, optimize=True)


def plain(value):
    clean = escape(" ".join(value.split()), quote=False)
    for character in "|[]*`_~\\":
        clean = clean.replace(character, f"&#{ord(character)};")
    return clean


def render(rows, root):
    repos = catalog(rows)
    languages = Counter(repo["language"] for repo in repos if repo.get("language"))
    panel(repos, languages, root / "assets" / "cairo-board.png")
    newest = ["| Repository | Language | Description |", "| :-- | :-- | :-- |"]
    for repo in repos[:6]:
        name = repo["name"]
        url = f"https://github.com/{OWNER}/{quote(name, safe='')}"
        linked = f'<a href="{url}">{plain(name)}</a>'
        language = plain(repo.get("language") or "—")
        description = plain(repo.get("description") or "—")
        newest.append(f"| {linked} | {language} | {description} |")
    projects = "\n".join(newest) if repos else "No public projects yet."
    language_mix = " · ".join(
        f"{plain(lang)} ({count})"
        for lang, count in sorted(languages.items(), key=lambda pair: (-pair[1], pair[0]))[:6]
    ) or "No primary languages reported yet."
    template = (ROOT / "profile" / "README.template.md").read_text(encoding="utf-8")
    readme = template.replace("{{LANGUAGES}}", language_mix).replace("{{PROJECTS}}", projects)
    (root / "README.md").write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, help="Local GitHub API response for offline checks")
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    data = json.loads(args.fixture.read_text(encoding="utf-8")) if args.fixture else public_repositories()
    render(data, args.output)
