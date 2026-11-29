"""Render public repository activity; fail before writing on any API failure."""
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REPOS = ("HospitalFlow", "-AmarShowsBook")
START = "<!-- ACTIVITY:START -->"
END = "<!-- ACTIVITY:END -->"


def api(path, params=None):
    url = "https://api.github.com/repos/amar-n67/" + path
    if params:
        url += "?" + urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-activity",
               "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        return json.load(response)


def pages(path, **params):
    page = 1
    while True:
        items = api(path, {**params, "per_page": 100, "page": page})
        yield from items
        if len(items) < 100:
            return
        page += 1


def collect(repo):
    metadata = api(repo)
    if metadata["private"]:
        raise RuntimeError("Refusing to publish private repository activity")
    branches = list(pages(repo + "/branches"))
    shas = set()
    latest = None
    for branch in branches:
        # Freeze each traversal to the captured tip, including branch names with slashes.
        for commit in pages(repo + "/commits", sha=branch["commit"]["sha"]):
            shas.add(commit["sha"])
            date = commit["commit"]["committer"]["date"]
            latest = max(latest or date, date)
    return repo, shas, len(branches), latest


def render(rows):
    union = set().union(*(row[1] for row in rows))
    denominator = sum(len(row[1]) for row in rows)
    lines = [START, "", f"**{len(union):,} unique commits · {sum(r[2] for r in rows)} branches · {len(rows)} projects**",
             "", "| Project | Unique commits | Branches | Commit share | Latest commit (UTC) |",
             "| :--- | ---: | ---: | :--- | :--- |"]
    for repo, shas, branches, latest in rows:
        share = len(shas) / denominator if denominator else 0
        filled = round(share * 20)
        bar = "█" * filled + "░" * (20 - filled)
        lines.append(f"| [{repo}](https://github.com/amar-n67/{repo}) | {len(shas):,} | {branches} | `{bar}` {share:.1%} | {latest or '—'} |")
    lines += ["", "All authors; all current branches. Commit SHAs are deduplicated within each project and across projects for the headline total. Bars show each project's share of the sum of project counts.",
              "", "Polled every 30 minutes (GitHub scheduling delays may apply). [Run manually / view status](https://github.com/amar-n67/amar-n67/actions/workflows/update-activity.yml). Latest commit dates are source commit dates, not polling times.",
              "", "[View native GitHub contribution calendar](https://github.com/amar-n67#js-contribution-activity)", "", END]
    return "\n".join(lines)


def replace(text, section):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("Expected exactly one activity marker pair")
    before, remaining = text.split(START)
    _, after = remaining.split(END)
    return before + section + after


if __name__ == "__main__":
    readme = Path("README.md")
    original = readme.read_text()
    updated = replace(original, render([collect(repo) for repo in REPOS]))
    if updated != original:
        readme.write_text(updated)
