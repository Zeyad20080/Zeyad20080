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
GREEN = "#6ee7a0"
BLUE = "#7cc4ff"
SCREEN = "#0d1117"

# Projects shown on the profile, in this order. Descriptions are Markdown.
# One that stops being public is hidden.
FEATURED = {
    "PYTHON": "Python exercises and course assignments.",
    "task-tracker-": "Task tracker web page.",
    "paradise": "[Website](https://zeyad20080.github.io/paradise/) I made for my school in 2021.",
}

# Private projects, listed first by name only because a link would show visitors a 404.
UNLINKED = {
    "GridRunner": "C++ board game, made with a team. The repo is private.",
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
    # Drawn at twice the display size so it stays sharp on high-density screens.
    image = Image.new("RGB", (1800, 400), SCREEN)
    draw = ImageDraw.Draw(image)

    def text(x, y, value, fill=INK, bold=False):
        draw.text((x, y), value, fill=fill, font=font(38, bold), anchor="ls")
        return x + draw.textlength(value, font=font(38, bold))

    def command(y, value):
        x = text(56, y, "zeyad@cairo", GREEN, bold=True)
        return text(x, y, ":~$ " + value)

    command(92, "whoami")
    text(56, 150, "Zeyad Osama, computer engineering student")
    command(208, "ls projects")
    x = 56
    for name in [*UNLINKED, *(repo["name"] for repo in repos)]:
        x = text(x, 266, name, BLUE, bold=True) + 46
    x = command(324, "")
    draw.rectangle((x, 291, x+22, 333), fill=INK)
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
    lines = [f"- **{plain(name)}**: {summary}" for name, summary in UNLINKED.items()]
    for repo in repos:
        name = repo["name"]
        url = f"https://github.com/{OWNER}/{quote(name, safe='')}"
        lines.append(f"- [**{plain(name)}**]({url}): {FEATURED[name]}")
    projects = "\n".join(lines) if lines else "No public projects yet."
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
