"""Render the GitHub profile from the account's public repository catalog."""

import argparse
from html import escape
import json
import os
from pathlib import Path
import random
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Zeyad20080"
BOARD = "#e6e9e4"
CHIP = "#1b1d1f"
MARK = "#d5d8d3"
DIM = "#8b908c"
BUY = "#1c7c5a"
SELL = "#c8472f"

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


def simulate(levels=8, steps=24):
    """Run a small seeded order book; return the size of every level at every step."""
    rng = random.Random(8)
    book = [[rng.randint(3, 6) + level for level in range(levels)] for _ in range(2)]
    frames = [[side[:] for side in book]]
    for step in range(steps):
        side = book[step % 2]
        if step % 4 < 2:  # a market order takes from the best price
            side[0] -= min(side[0] - 1, rng.randint(2, 6))
        else:  # new limit orders refill it
            side[0] = min(16, side[0] + rng.randint(3, 8))
        for resting in book:
            level = rng.randrange(1, levels)
            resting[level] = max(2, min(16, resting[level] + rng.choice((-3, -2, 2, 3))))
        frames.append([side[:] for side in book])
    frames.append(frames[0])
    return frames


def banner(output):
    """Draw the order book as a chip: price levels are pins, order sizes their length."""
    frames = simulate()
    left, right, top, bottom = 305, 595, 46, 430
    unit, levels = 16, len(frames[0][0])

    def label(x, y, value, color, size=14, extra=""):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{escape(value)}</text>'

    pins, numbers, motion = [], [], []
    for side, (edge, direction, color, best) in enumerate(((left, -1, BUY, 100), (right, 1, SELL, 101))):
        for level in range(levels):
            y = 88 + level * 42
            name = f"p{side}{level}"
            sizes = [frame[side][level] for frame in frames]
            x = edge - 16 * unit if direction < 0 else edge
            pins.append(f'<rect id="{name}" class="pin" x="{x}" y="{y - 9}" width="{16 * unit}" height="18" fill="{color}"/>')
            stops = "".join(
                f"{100 * i / (len(sizes) - 1):.2f}%{{transform:scaleX({size / 16:.4f})}}"
                for i, size in enumerate(sizes)
            )
            motion.append(
                f"#{name}{{transform:scaleX({sizes[0] / 16:.4f});transform-origin:{edge}px 0;--run:{name}}}"
                f"@keyframes {name}{{{stops}}}"
            )
            price = best + direction * level
            anchor = "start" if direction < 0 else "end"
            numbers.append(label(edge - direction * 12, y + 5, str(price), DIM, 14, f'text-anchor="{anchor}"'))

    middle = (left + right) // 2
    center = 'text-anchor="middle"'
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 470" role="img" aria-label="Zeyad Osama, computer engineering student in Cairo. A chip whose pins are the buyers and sellers in an order book.">
<style>
text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "DejaVu Sans Mono", monospace; }}
{"".join(motion)}
@media (prefers-reduced-motion: no-preference) {{
  .pin {{ animation: var(--run) 20s ease-in-out 3; }}
}}
</style>
<rect width="900" height="470" rx="10" fill="{BOARD}"/>
{label(left - 16, 36, "buyers", BUY, 15, 'text-anchor="end"')}
{label(right + 16, 36, "sellers", SELL, 15)}
{"".join(pins)}
<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" rx="6" fill="{CHIP}"/>
<path d="M{middle - 18} {top}a18 18 0 0 0 36 0z" fill="{BOARD}"/>
{"".join(numbers)}
{label(middle, 170, "ZEYAD", MARK, 38, center + ' font-weight="700"')}
{label(middle, 212, "OSAMA", MARK, 38, center + ' font-weight="700"')}
{label(middle, 246, "computer engineering", DIM, 14, center)}
{label(middle, 264, "Cairo", DIM, 14, center)}
{label(middle - 63, 330, "if (bid >= ask)", MARK, 14)}
{label(middle - 46, 350, "trade();", MARK, 14)}
</svg>
"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")


def plain(value):
    clean = escape(" ".join(value.split()), quote=False)
    for character in "|[]*`_~\\":
        clean = clean.replace(character, f"&#{ord(character)};")
    return clean


def render(rows, root):
    repos = featured(rows)
    banner(root / "assets" / "chip.svg")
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
