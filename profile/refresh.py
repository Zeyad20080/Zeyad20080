"""Render the GitHub profile from the account's public repository catalog."""

import argparse
from html import escape
import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Zeyad20080"
SIGNAL = "zeyad"
MASK = "#10346b"  # blue solder mask
GOLD = "#f2c14e"  # plated copper
SILK = "#f4f6fa"  # silkscreen
FAINT = "#8fabd6"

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


def banner(output):
    """Draw SIGNAL's ASCII bits as a waveform and the price walk they produce."""
    bits = [int(bit) for char in SIGNAL for bit in f"{ord(char):08b}"]
    left, step = 126, 18
    right = left + step * len(bits)
    prices = [0]
    for bit in bits:
        prices.append(prices[-1] + (1 if bit else -1))
    low, high = min(prices), max(prices)

    def price_y(price):
        return round(448 - (price - low) * 118 / (high - low), 1)

    def line(x1, y1, x2, y2, color, extra=""):
        return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" {extra}/>'

    def label(x, y, value, color=SILK, size=14, extra=""):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{escape(value)}</text>'

    clock = f"M{left} 178" + "".join(f"h{step // 2}v-18h{step // 2}v18" for _ in bits)
    data = f"M{left} {232 - 30 * bits[0]}" + "".join(
        f"V{232 - 30 * bit}h{step}" for bit in bits
    )
    walk = "M" + "L".join(f"{left + i * step} {price_y(p)}" for i, p in enumerate(prices))

    marks = []
    for i, char in enumerate(SIGNAL):
        x = left + i * step * 8
        marks.append(line(x, 122, x, 456, FAINT, 'stroke-dasharray="1 5" opacity=".7"'))
        marks.append(label(x + step * 4, 136, f"{char}  0x{ord(char):02x}", SILK, 15, 'text-anchor="middle"'))
    marks.append(line(right, 122, right, 456, FAINT, 'stroke-dasharray="1 5" opacity=".7"'))

    candles = []
    for i in range(0, len(bits), 4):
        window = prices[i:i + 5]
        x = left + i * step + step * 2
        top, bottom = price_y(max(window[0], window[-1])), price_y(min(window[0], window[-1]))
        fill = GOLD if window[-1] > window[0] else MASK
        candles.append(line(x, price_y(max(window)), x, price_y(min(window)), GOLD, 'stroke-width="2"'))
        candles.append(
            f'<rect x="{x - 13}" y="{top}" width="26" height="{max(round(bottom - top, 1), 2)}" '
            f'fill="{fill}" stroke="{GOLD}" stroke-width="2"/>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 480" role="img" aria-label="Zeyad Osama. The bits of the name zeyad as a digital signal, turned into a price chart.">
<style>
text {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "DejaVu Sans Mono", monospace; }}
.cover {{ transform: scaleX(0); transform-origin: 890px 0; }}
.probe {{ opacity: 0; }}
@media (prefers-reduced-motion: no-preference) {{
  .cover {{ animation: reveal 6s linear; }}
  .probe {{ animation: sweep 6s linear; }}
}}
@keyframes reveal {{ from {{ transform: scaleX(1); }} to {{ transform: scaleX(0); }} }}
@keyframes sweep {{ from {{ opacity: 1; transform: translateX(0); }} to {{ opacity: 1; transform: translateX({890 - left + 4}px); }} }}
</style>
<rect width="900" height="480" rx="10" fill="{MASK}"/>
{label(32, 62, "Zeyad Osama", SILK, 36, 'font-weight="700"')}
{label(32, 90, "Computer engineering student, Cairo", FAINT, 16)}
<g fill="none" stroke-linejoin="round">
{"".join(marks)}
<path d="{clock}" stroke="{FAINT}" stroke-width="1.5"/>
<path d="{data}" stroke="{GOLD}" stroke-width="3"/>
<path d="{walk}" stroke="{FAINT}" stroke-width="1.5"/>
{"".join(candles)}
</g>
<rect class="cover" x="{left - 4}" y="112" width="{890 - left + 4}" height="350" fill="{MASK}"/>
<path class="probe" d="M{left - 4} 112V462" stroke="{SILK}" stroke-width="1.5"/>
<rect x="{left - 4}" y="262" width="{right - left + 8}" height="38" fill="{MASK}"/>
{label(32, 174, "clock", FAINT)}
{label(32, 222, "data", GOLD)}
{label(32, 286, "c++", FAINT)}
{label(left, 286, "for (bool bit : data) price += bit ? 1 : -1;", SILK, 17)}
{label(32, 394, "price", GOLD)}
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
    banner(root / "assets" / "signal.svg")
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
