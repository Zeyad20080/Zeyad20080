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


def plain(value):
    clean = escape(" ".join(value.split()), quote=False)
    for character in "|[]*`_~\\":
        clean = clean.replace(character, f"&#{ord(character)};")
    return clean


def render(rows, root):
    repos = featured(rows)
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
