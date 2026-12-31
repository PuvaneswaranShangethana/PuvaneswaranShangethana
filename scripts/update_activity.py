#!/usr/bin/env python3
"""Refresh a local, self-hosted profile card using GitHub-reported activity."""
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "assets" / "activity.svg"
QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    followers { totalCount }
    repositories(privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) { totalCount }
    contributionsCollection(from:$from,to:$to) {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""

def fetch():
    owner = os.environ["PROFILE_OWNER"]
    token = os.environ["GH_TOKEN"]
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=364)
    body = json.dumps({"query": QUERY, "variables": {
        "login": owner, "from": start.isoformat(), "to": end.isoformat()
    }}).encode("utf-8")
    request = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "User-Agent": "Beyond-Boundaries-Profile",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise RuntimeError("GitHub activity query did not return complete user data")
    return result["data"]["user"], end.date().isoformat()

def render(user=None, refreshed=None):
    ready = user is not None
    metrics = [
        ("PUBLIC ORIGINAL REPOS", user["repositories"]["totalCount"] if ready else "—"),
        ("FOLLOWERS", user["followers"]["totalCount"] if ready else "—"),
        ("CONTRIBUTIONS / 365 DAYS", user["contributionsCollection"]["contributionCalendar"]["totalContributions"] if ready else "—"),
    ]
    colors = ["#20304a", "#234e64", "#267f91", "#42b9c2", "#91f0dd"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 345" role="img" aria-labelledby="title desc">',
        '<title id="title">Building in motion — GitHub activity</title>',
        '<desc id="desc">' + ("GitHub-reported public repository count, followers, and contribution activity." if ready else "Awaiting first activity workflow refresh. No metrics displayed yet.") + '</desc>',
        '<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#0c182b"/><stop offset="1" stop-color="#1d2544"/></linearGradient></defs>',
        '<rect x="1" y="1" width="1198" height="343" rx="22" fill="url(#g)" stroke="#3d5579" stroke-width="1.5"/>',
        '<path d="M33 27h64" stroke="#72e2ef" stroke-width="4" stroke-linecap="round"/>',
        '<text x="34" y="58" font-size="24" font-family="Arial,sans-serif" font-weight="700" fill="#f1f6ff">GitHub activity</text>',
    ]
    for i, (label, count) in enumerate(metrics):
        x = 34 + i * 390
        svg.append(f'<text x="{x}" y="100" fill="#9fb5d1" font-family="monospace" font-size="13">{escape(label)}</text>')
        value = f"{count:,}" if isinstance(count, int) else count
        svg.append(f'<text x="{x}" y="142" fill="#8ce5f1" font-family="Arial,sans-serif" font-size="36" font-weight="700">{escape(str(value))}</text>')
    svg.append('<text x="34" y="180" font-family="Arial,sans-serif" font-size="15" fill="#cfdaed">Contribution calendar · trailing year</text>')
    if ready:
        weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"][-54:]
        for col, week in enumerate(weeks):
            for day in week["contributionDays"]:
                date = datetime.fromisoformat(day["date"])
                row = (date.weekday() + 1) % 7  # Sunday at top
                count = int(day["contributionCount"])
                level = 0 if count == 0 else 1 if count <= 2 else 2 if count <= 5 else 3 if count <= 9 else 4
                x = 34 + col * 20.6
                y = 194 + row * 15
                svg.append(f'<rect x="{x:.1f}" y="{y}" width="16.5" height="12" rx="2" fill="{colors[level]}"><title>{escape(day["date"])}: {count} contributions</title></rect>')
        note = f"Last refreshed {refreshed} UTC · contribution counts as reported by GitHub"
    else:
        svg.append('<rect x="34" y="194" width="1132" height="103" rx="10" stroke="#4a6386" stroke-dasharray="6 7" fill="#111e32"/>')
        svg.append('<text x="600" y="250" text-anchor="middle" fill="#c8daee" font-family="Arial,sans-serif" font-size="17">Awaiting first activity refresh — no metrics yet</text>')
        note = "Run the profile activity workflow to populate this card."
    svg.append(f'<text x="34" y="326" font-size="12" fill="#a8bad3" font-family="Arial,sans-serif">{escape(note)}</text>')
    svg.append('</svg>')
    return "\n".join(svg) + "\n"

if __name__ == "__main__":
    user, refreshed = fetch()
    TARGET.write_text(render(user, refreshed), encoding="utf-8")
    print("Updated activity.svg")
