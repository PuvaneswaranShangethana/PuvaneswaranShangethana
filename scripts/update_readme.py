"""Refresh the profile's two generated sections using public GitHub metadata."""
from __future__ import annotations

import html
import json
import os
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

USERNAME = os.environ.get("PROFILE_USERNAME", "PuvaneswaranShangethana")
PROJECT_LIMIT = 10
API = "https://api.github.com"
README = Path(__file__).resolve().parents[1] / "README.md"

def get_json(path: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-profile-readme-updater",
    }
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(API + path, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)

def public_repos(username: str) -> list[dict]:
    entries = []
    page = 1
    while True:
        params = urlencode({"type": "owner", "sort": "pushed",
                            "direction": "desc", "per_page": 100, "page": page})
        batch = get_json(f"/users/{quote(username, safe='')}/repos?{params}")
        if not isinstance(batch, list):
            raise ValueError("Unexpected repository API result.")
        entries.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return sorted(
        (r for r in entries
         if r.get("private") is False
         and r.get("owner", {}).get("login", "").lower() == username.lower()
         and not r.get("fork")
         and not r.get("archived")
         and r["name"].lower() != username.lower()),
        key=lambda r: (r.get("pushed_at") or r.get("created_at") or "", r["name"]),
        reverse=True,
    )

def language_totals(username: str, repos: list[dict]) -> Counter:
    totals = Counter()
    for repo in repos:
        # Build the endpoint instead of following arbitrary URLs from data.
        data = get_json(f"/repos/{quote(username, safe='')}/{quote(repo['name'], safe='')}/languages")
        if not isinstance(data, dict) or any(type(v) is not int or v < 0 for v in data.values()):
            raise ValueError("Unexpected language API result.")
        totals.update(data)
    return totals

def safe_text(value: object) -> str:
    value = " ".join(str(value or "").split())
    # Escape HTML and Markdown syntax; metadata must never become live markup.
    return re.sub(r"([\\`*_{}\[\]()#+.!|~])", r"\\\1", html.escape(value, quote=False))

def language_section(totals: Counter) -> str:
    if not totals or not sum(totals.values()):
        return "*No language data detected in eligible public repositories yet.*"
    total = sum(totals.values())
    rows = ["| Language | Share of detected code |", "| --- | ---: |"]
    for name, amount in sorted(totals.items(), key=lambda v: (-v[1], v[0].lower())):
        if amount:
            rows.append(f"| {safe_text(name)} | {amount / total:.1%} |")
    rows.append("\n*Based on GitHub's language byte totals across my own active public repositories. This reflects repository contents, not proficiency.*")
    return "\n".join(rows)

def project_section(username: str, repos: list[dict]) -> str:
    if not repos:
        return "*No eligible public repositories found yet.*"
    rows = ["| Repository | Description | Main language | Last push |",
            "| --- | --- | --- | --- |"]
    for repo in repos[:PROJECT_LIMIT]:
        name = repo["name"]
        link = f"https://github.com/{quote(username, safe='')}/{quote(name, safe='')}"
        desc = " ".join(str(repo.get("description") or "Project details in repository").split())
        if len(desc) > 180:
            desc = desc[:177].rstrip() + "..."
        pushed = (repo.get("pushed_at") or "")[:10]
        rows.append(f"| [{safe_text(name)}]({link}) | {safe_text(desc)} | "
                    f"{safe_text(repo.get('language') or '—')} | {safe_text(pushed or '—')} |")
    rows.append(f"\n*Showing up to {PROJECT_LIMIT} recently updated, non-fork, non-archived public repositories.*")
    return "\n".join(rows)

def replace_section(readme: str, name: str, content: str) -> str:
    start, end = f"<!-- AUTO_{name}_START -->", f"<!-- AUTO_{name}_END -->"
    if readme.count(start) != 1 or readme.count(end) != 1:
        raise ValueError(f"Missing or duplicate markers: {name}")
    before, remainder = readme.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{content.strip()}\n{end}{after}"

def main():
    original = README.read_text(encoding="utf-8")
    repos = public_repos(USERNAME)
    totals = language_totals(USERNAME, repos)
    updated = replace_section(original, "LANGUAGES", language_section(totals))
    updated = replace_section(updated, "PROJECTS", project_section(USERNAME, repos))
    # Do not touch the file when rendered data did not change.
    if updated != original:
        README.write_text(updated, encoding="utf-8")
        print(f"Refreshed {len(repos)} public repositories and {len(totals)} languages.")
    else:
        print("No README changes needed.")

if __name__ == "__main__":
    main()
