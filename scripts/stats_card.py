"""Build assets/github-stats.svg from GitHub's API.

Usage: GH_TOKEN=<token> python scripts/stats_card.py <username>

The token must belong to the profile owner: GitHub only lets the owner's
own token see this account's pull requests and issues.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://api.github.com"


def get(path: str, token: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "User-Agent": "profile-stats-card"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def search_count(q: str, token: str) -> int:
    return get("/search/issues?per_page=1&q=" + urllib.parse.quote(q), token)["total_count"]


def collect(user: str, token: str) -> list[tuple[str, str, int]]:
    gql = get("/graphql", token, {"query": """query($u:String!){user(login:$u){
        repositoriesContributedTo(privacy:PUBLIC,contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
        repositories(privacy:PUBLIC,ownerAffiliations:OWNER,first:100){totalCount nodes{stargazerCount}}}}""",
                                    "variables": {"u": user}})["data"]["user"]
    repos = gql["repositories"]
    return [
        ("🔀", "Pull requests", search_count(f"author:{user} type:pr is:public", token)),
        ("✅", "Merged PRs", search_count(f"author:{user} type:pr is:public is:merged", token)),
        ("🐛", "Issues opened", search_count(f"author:{user} type:issue is:public", token)),
        ("🌍", "Repos contributed to", gql["repositoriesContributedTo"]["totalCount"]),
        ("📦", "Public repos", repos["totalCount"]),
        ("⭐", "Stars earned", sum(n["stargazerCount"] for n in repos["nodes"])),
    ]


def render(rows: list[tuple[str, str, int]]) -> str:
    w, h = 495, 220
    cells = []
    for i, (emoji, label, value) in enumerate(rows):
        col, row = i % 2, i // 2
        x, y = 30 + col * 235, 78 + row * 46
        delay = 0.15 * i
        cells.append(
            f'<g transform="translate({x},{y})"><g class="stat" style="animation-delay:{delay:.2f}s">'
            f'<text class="emoji" x="0" y="0">{emoji}</text>'
            f'<text class="label" x="28" y="0">{label}</text>'
            f'<text class="value" x="205" y="0" text-anchor="end">{value}</text></g></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub stats">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="#7F00FF"/><stop offset="0.5" stop-color="#E100FF"/><stop offset="1" stop-color="#00C9FF"/></linearGradient></defs>
<style>
.title{{font:700 20px 'Segoe UI',Ubuntu,sans-serif;fill:url(#g)}}
.label{{font:500 14px 'Segoe UI',Ubuntu,sans-serif;fill:#a9b1d6}}
.value{{font:700 16px 'Segoe UI',Ubuntu,sans-serif;fill:#ffffff}}
.emoji{{font:14px sans-serif}}
.stat{{opacity:0;animation:fade .6s ease-out forwards}}
@keyframes fade{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1}}}}
.bar{{animation:grow 1.2s ease-out forwards;transform-box:fill-box;transform-origin:left;transform:scaleX(0)}}
@keyframes grow{{to{{transform:scaleX(1)}}}}
</style>
<rect width="{w}" height="{h}" rx="10" fill="#1a1b27"/>
<text class="title" x="30" y="40">GitHub Stats</text>
<rect class="bar" x="30" y="50" width="435" height="3" rx="1.5" fill="url(#g)"/>
{chr(10).join(cells)}
</svg>
'''


def main() -> None:
    user = sys.argv[1]
    token = os.environ["GH_TOKEN"]
    rows = collect(user, token)
    os.makedirs("assets", exist_ok=True)
    with open("assets/github-stats.svg", "w") as f:
        f.write(render(rows))
    for _, label, value in rows:
        print(f"{label}: {value}")


if __name__ == "__main__":
    main()
