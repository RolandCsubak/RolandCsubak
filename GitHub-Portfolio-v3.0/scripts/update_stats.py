"""Render public GitHub metrics as two static, repository-local SVG cards."""
import json
import os
import sys
from pathlib import Path
from html import escape
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

USER = os.getenv("PROFILE_USER", "RolandCsubak")
DEST = Path(__file__).resolve().parents[1] / "assets" / "statistics"
API = "https://api.github.com/"
TOKEN = os.getenv("GITHUB_TOKEN")

def request(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "portfolio-public-stats"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urlopen(Request(API + path, headers=headers), timeout=30) as response:
        return json.load(response), response.headers

def search_count(kind, query):
    data, _ = request(f"search/{kind}?" + urlencode({"q": query, "per_page": 1}))
    if data.get("incomplete_results"):
        raise RuntimeError(f"Incomplete GitHub search: {kind}")
    return int(data["total_count"])

def collect():
    profile, _ = request(f"users/{quote(USER)}")
    repos = []
    page = 1
    while True:
        batch, headers = request(f"users/{quote(USER)}/repos?type=owner&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    query = f"author:{USER} is:public"
    return {
        "public_repos": profile["public_repos"],
        "stars": sum(r["stargazers_count"] for r in repos if not r["fork"]),
        "forks": sum(r["forks_count"] for r in repos if not r["fork"]),
        "followers": profile["followers"],
        "since": profile["created_at"][:4],
        "commits": search_count("commits", query),
        "prs": search_count("issues", query + " is:pr"),
        "merged": search_count("issues", query + " is:pr is:merged"),
        "issues": search_count("issues", query + " is:issue"),
    }

def card(title, subtitle, metrics, color):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="840" height="320" viewBox="0 0 840 320" role="img">',
        '<title>' + escape(title + ": " + ", ".join(f"{label} {value}" for label, value in metrics)) + '</title>',
        '<path d="M2 2H816L838 24V318H24L2 296Z" fill="#101c29" stroke="#35495a" stroke-width="2"/>',
        f'<path d="M2 2H140M710 318H838" stroke="{color}" stroke-width="5"/>',
        f'<text x="30" y="53" font-family="Arial,sans-serif" font-size="37" font-weight="700" fill="#eef5f9">{escape(title)}</text>',
        f'<text x="31" y="88" font-family="Arial,sans-serif" font-size="22" fill="#afbdca">{escape(subtitle)}</text>',
    ]
    for i,(label,value) in enumerate(metrics):
        x=30+(i%2)*396
        y=108+(i//2)*99
        parts.extend([
            f'<rect x="{x}" y="{y}" width="383" height="88" rx="8" fill="#172738" stroke="#2b4254"/>',
            f'<text x="{x+18}" y="{y+34}" font-family="Arial,sans-serif" font-size="23" fill="#b8c8d5">{escape(label)}</text>',
            f'<text x="{x+18}" y="{y+72}" font-family="Arial,sans-serif" font-size="38" font-weight="700" fill="{color}">{escape(str(value))}</text>',
        ])
    parts.append('</svg>')
    return "\n".join(parts)+"\n"

def render(data):
    DEST.mkdir(parents=True, exist_ok=True)
    cards = {
        "overview.svg": card("GitHub overview", f"Public profile · Member since {data['since']}", [
            ("Repositories",data["public_repos"]),("Stars received",data["stars"]),("Repository forks",data["forks"]),("Followers",data["followers"])
        ],"#5ccff2"),
        "activity.svg": card("Public contributions", "GitHub search index · All-time", [
            ("Searchable commits",data["commits"]),("Pull requests",data["prs"]),("Merged PRs",data["merged"]),("Issues opened",data["issues"])
        ],"#62e6ba")
    }
    # All data is fetched before writing any card.
    for name,content in cards.items():
        (DEST/name).write_text(content,encoding="utf-8")

if __name__ == "__main__":
    render(collect())
