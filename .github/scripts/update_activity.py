"""Render public repository activity; fail before writing on any API failure."""
import json
import html
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "amar-n67"
START = "<!-- ACTIVITY:START -->"
END = "<!-- ACTIVITY:END -->"


def api(path, params=None):
    url = "https://api.github.com/" + path.lstrip("/")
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


def discover():
    # List the owner's public repositories directly, without search indexing delay.
    return sorted((r for r in pages(f"users/{OWNER}/repos", type="owner", sort="full_name")
                   if not r["private"] and r["owner"]["login"].lower() == OWNER.lower()
                   ), key=lambda r: r["name"].lower())


def collect(metadata):
    repo = metadata["name"]
    path = f"repos/{OWNER}/{repo}"
    if metadata["private"]:
        raise RuntimeError("Refusing to publish private repository activity")
    branches = list(pages(path + "/branches"))
    shas = set()
    latest = None
    latest_sha = None
    for branch in branches:
        # Freeze each traversal to the captured tip, including branch names with slashes.
        for commit in pages(path + "/commits", sha=branch["commit"]["sha"]):
            shas.add(commit["sha"])
            date = commit["commit"]["committer"]["date"]
            if latest is None or date > latest:
                latest = date
                latest_sha = commit["sha"]
    tags = len(list(pages(path + "/tags")))
    releases = len(list(pages(path + "/releases")))
    issues = pulls = 0
    for issue in pages(path + "/issues", state="open"):
        if "pull_request" in issue:
            pulls += 1
        else:
            issues += 1
    return repo, shas, len(branches), latest, tags, releases, issues, pulls, latest_sha


def render(rows, pulled_at=None, learning_repos=(), repositories=()):
    pulled_at = pulled_at or datetime.now(timezone.utc)
    local_time = pulled_at.astimezone(ZoneInfo('Asia/Kolkata')).strftime('%d %B %Y, %H:%M:%S IST')
    union = set().union(*(row[1] for row in rows))
    denominator = sum(len(row[1]) for row in rows)
    lines = [START, "", f"**Last successfully pulled:** {local_time}", "", f"**{len(repositories)} public repositories · {len(union):,} unique commits · {sum(r[2] for r in rows)} branches · {len(rows)} original projects · {len(learning_repos)} learning forks**",
             "", "| Project | Unique commits | Branches | Commit share | Tags | Releases | Open issues | Open PRs | Latest commit (IST) |",
             "| :--- | ---: | ---: | :--- | ---: | ---: | ---: | ---: | :--- |"]
    for repo, shas, branches, latest, tags, releases, issues, pulls, latest_sha in rows:
        latest_ist = (datetime.fromisoformat(latest.replace("Z", "+00:00"))
                      .astimezone(ZoneInfo("Asia/Kolkata"))
                      .strftime("%d %B %Y, %H:%M:%S IST")) if latest else "—"
        latest_display = f"[{latest_ist}](https://github.com/{OWNER}/{repo}/commit/{latest_sha})" if latest_sha else latest_ist
        share = len(shas) / denominator if denominator else 0
        filled = round(share * 20)
        bar = "█" * filled + "░" * (20 - filled)
        lines.append(f"| [{repo}](https://github.com/amar-n67/{repo}) | {len(shas):,} | {branches} | `{bar}` {share:.1%} | {tags} | {releases} | {issues} | {pulls} | {latest_display} |")
    lines += ["", "Owned public repositories are discovered automatically. The activity totals cover original projects, all authors and all current branches. Your own projects and forked repositories appear in separate dropdowns below; upstream commits are not counted as original project activity. The profile repository itself is excluded to prevent updater commits from triggering endless README changes. Commit SHAs are deduplicated within each project and across projects for the headline total. Bars show each project's share of the sum of project counts.",
              "", "Polled every 10 minutes (GitHub scheduling delays may apply). [Run manually / view status](https://github.com/amar-n67/amar-n67/actions/workflows/update-activity.yml). The last-pulled timestamp is updated after each successful complete API fetch, even when counts are unchanged. All displayed dates and times use IST (Asia/Kolkata, UTC+05:30). Latest commit dates link to the source commits. Counts reflect commits pushed to GitHub; local-only commits and unfinished edits are not included.",
              "", "[View native GitHub contribution calendar](https://github.com/amar-n67#js-contribution-activity)", "", END]
    own_projects = [repo for repo in repositories if not repo.get("fork", False) and repo["name"].lower() != OWNER.lower()]
    directory = ["", "<details>", f"<summary><strong>📂 Show / hide my projects ({len(own_projects)})</strong></summary>", ""]
    def repository_table(items):
        table = ["| Repository | Type | Languages / stack | Latest push (IST) | Description |", "| :--- | :--- | :--- | :--- | :--- |"]
        for repo in sorted(items, key=lambda r: r["name"].lower()):
            kind = "Fork" if repo.get("fork", False) else ("Profile" if repo["name"].lower() == OWNER.lower() else "Original")
            description = html.escape(repo.get("description") or "—").replace("|", "&#124;").replace("\n", " ")
            project_stacks = {"showtime": "C# · ASP.NET Core MVC · Razor · PostgreSQL · JavaScript · CSS", "hospitalflow": "C# · ASP.NET Core 10 · PostgreSQL (PL/pgSQL) · JavaScript · HTML · CSS"}
            language = html.escape(project_stacks.get(repo["name"].lower(), repo.get("language") or "Not reported"))
            pushed = repo.get("pushed_at")
            pushed_ist = (datetime.fromisoformat(pushed.replace("Z", "+00:00")).astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y, %H:%M:%S IST")) if pushed else "—"
            table.append(f"| [{repo['name']}](https://github.com/{OWNER}/{repo['name']}) | {kind} | {language} | {pushed_ist} | {description} |")
        return table
    directory += repository_table(own_projects)
    directory += ["", "</details>", ""]
    forks = [r for r in repositories if r.get("fork", False)]
    if forks:
        directory += ["", "<details>", f"<summary><strong>📚 Show / hide all forked repositories ({len(forks)})</strong></summary>", "",
                      "Click the highlighted heading again to collapse this list.", ""]
        directory += repository_table(forks)
        directory += ["", "</details>", ""]
    directory += ["", "The first dropdown lists original projects only, excluding forks and the profile repository. The second dropdown lists forks. Private repositories are not exposed. Forks retain upstream authorship; upstream commit history is excluded from original-project activity totals.", ""]
    lines[-1:-1] = directory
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
    repositories = discover()
    originals = [repo for repo in repositories if not repo.get("fork", False) and repo["name"].lower() != OWNER.lower()]
    learning = [repo for repo in repositories if repo.get("fork", False)]
    rows = [collect(repo) for repo in originals]
    updated = replace(original, render(rows, learning_repos=learning, repositories=repositories))
    if updated != original:
        readme.write_text(updated)


    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        summary = ["## Verified GitHub activity", "", "| Repository | Unique commits | Branches | Latest commit SHA |", "| --- | ---: | ---: | --- |"]
        for row in rows:
            summary.append(f"| {row[0]} | {len(row[1])} | {row[2]} | {row[8] or chr(8212)} |")
        Path(summary_path).write_text("\n".join(summary) + "\n")
    for row in rows:
        print(f"Verified {row[0]}: {len(row[1])} unique commits, {row[2]} branches, latest {row[8]}", flush=True)
