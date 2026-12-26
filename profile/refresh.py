"""Render the GitHub profile from the account's public repository catalog."""

import argparse
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Zeyad20080"
INK = "#d8e0e6"
DIM = "#7d8b96"
GREEN = "#6ee7a0"
BLUE = "#7cc4ff"
SCREEN = "#0d1117"

# Projects shown on the profile, in this order. One that stops being public is hidden.
FEATURED = {
    "PYTHON": "Python exercises and course assignments",
    "task-tracker-": "Task tracker web page",
    "paradise": "Website I built in 2021 for Paradise Language School",
}

# Private projects, listed first by name only because a link would show visitors a 404.
UNLINKED = {
    "GridRunner": ("C++", "Grid-based board game, built as a team project (private repo)"),
}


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


def featured(rows):
    public = {
        repo["name"]: repo for repo in rows
        if not (repo.get("private") or repo.get("archived"))
    }
    return [public[name] for name in FEATURED if name in public]


def font(size, bold=False):
    name = "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"
    ubuntu = Path("/usr/share/fonts/truetype/dejavu") / name
    local = "/System/Library/Fonts/Menlo.ttc"
    return ImageFont.truetype(str(ubuntu if ubuntu.exists() else local), size)


def terminal(repos, output):
    image = Image.new("RGB", (900, 440), SCREEN)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 898, 438), 14, outline="#30363d", width=2)
    draw.line((2, 44, 897, 44), fill="#30363d", width=2)
    for x, color in ((26, "#ff5f57"), (50, "#febc2e"), (74, "#28c840")):
        draw.ellipse((x-7, 16, x+7, 30), fill=color)

    def text(x, y, value, fill=INK, size=19, bold=False):
        draw.text((x, y), value, fill=fill, font=font(size, bold), anchor="ls")
        return x + draw.textlength(value, font=font(size, bold))

    def command(y, value):
        x = text(32, y, "zeyad@cairo", GREEN, bold=True)
        x = text(x, y, ":~$ ", DIM)
        return text(x, y, value)

    text(392, 29, "zeyad — bash", DIM, 14)
    command(84, "g++ zeyad.cpp -o zeyad && ./zeyad")
    text(32, 142, "Zeyad Osama", size=40, bold=True)
    for y, label, value in (
        (184, "role", "Computer engineering student"),
        (214, "city", "Cairo, Egypt"),
        (244, "learning", "C++ and digital logic"),
        (274, "also", "Python and web development"),
    ):
        text(32, y, label, BLUE)
        text(172, y, value)
    command(326, "ls projects/")
    x = 32
    for name in [*UNLINKED, *(repo["name"] for repo in repos)]:
        x = text(x, 356, name + "/", BLUE, bold=True) + 34
    x = command(404, "")
    draw.rectangle((x, 387, x+11, 408), fill=INK)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, optimize=True)


def plain(value):
    clean = escape(" ".join(value.split()), quote=False)
    for character in "|[]*`_~\\":
        clean = clean.replace(character, f"&#{ord(character)};")
    return clean


def render(rows, root):
    repos = featured(rows)
    terminal(repos, root / "assets" / "terminal.png")
    table = ["| Project | Language | What it is |", "| :-- | :-- | :-- |"]
    for name, (language, summary) in UNLINKED.items():
        table.append(f"| {plain(name)} | {plain(language)} | {plain(summary)} |")
    for repo in repos:
        name = repo["name"]
        url = f"https://github.com/{OWNER}/{quote(name, safe='')}"
        language = plain(repo.get("language") or "—")
        table.append(f'| <a href="{url}">{plain(name)}</a> | {language} | {plain(FEATURED[name])} |')
    projects = "\n".join(table) if repos or UNLINKED else "No public projects yet."
    template = (ROOT / "profile" / "README.template.md").read_text(encoding="utf-8")
    readme = template.replace("{{PROJECTS}}", projects)
    (root / "README.md").write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, help="Local GitHub API response for offline checks")
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    data = json.loads(args.fixture.read_text(encoding="utf-8")) if args.fixture else public_repositories()
    render(data, args.output)
