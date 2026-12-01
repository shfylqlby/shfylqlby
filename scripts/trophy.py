#!/usr/bin/env python3
"""Buat assets/trophy.svg dari data GitHub publik.

Cadangan untuk github-profile-trophy: tidak butuh token pribadi, cukup GITHUB_TOKEN
bawaan Actions (atau tanpa token, dengan batas laju API publik). Hanya membaca data
publik: pengikut, repo publik milik sendiri, bintang, commit, pull request, issue.

Pakai: python scripts/trophy.py <username> <output.svg>
"""
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from html import escape

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Ambang peringkat mengikuti github-profile-trophy (C paling rendah, SSS tertinggi).
RANKS = ["SSS", "SS", "S", "AAA", "AA", "A", "B", "C"]
TROPHIES = [
    # judul, kunci, ambang SSS..C, satuan
    ("Stars", "stars", [2000, 700, 200, 100, 50, 30, 10, 1], "bintang"),
    ("Commits", "commits", [4000, 2000, 1000, 500, 200, 100, 10, 1], "commit"),
    ("Followers", "followers", [1000, 400, 200, 100, 50, 20, 10, 1], "pengikut"),
    ("Repositories", "repos", [50, 45, 40, 35, 30, 20, 10, 1], "repo"),
    ("Pull Requests", "prs", [1000, 500, 200, 100, 50, 20, 10, 1], "PR"),
    ("Issues", "issues", [1000, 500, 200, 100, 50, 20, 10, 1], "issue"),
    ("Experience", "years", [10, 7, 5, 4, 3, 2, 1, 0.5], "tahun"),
]
WARNA = {  # warna piala per kelompok peringkat (tema dracula)
    "S": ("#ffd700", "#ffb86c"),
    "A": ("#e6e6e6", "#9ca3af"),
    "B": ("#cd7f32", "#a0522d"),
    "C": ("#cd7f32", "#8b5a2b"),
    "-": ("#6272a4", "#44475a"),
}


def get(path, accept="application/vnd.github+json"):
    req = urllib.request.Request(API + path, headers={"Accept": accept, "User-Agent": "profile-trophy"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def search_count(kind, q, accept="application/vnd.github+json"):
    return get(f"/search/{kind}?q={urllib.parse.quote(q)}&per_page=1", accept)["total_count"]


def data(user):
    u = get(f"/users/{user}")
    stars, page, repos = 0, 1, 0
    while True:
        batch = get(f"/users/{user}/repos?type=owner&per_page=100&page={page}")
        for r in batch:
            if not r.get("fork"):
                stars += r.get("stargazers_count", 0)
                repos += 1
        if len(batch) < 100:
            break
        page += 1
    dibuat = dt.datetime.fromisoformat(u["created_at"].replace("Z", "+00:00"))
    years = (dt.datetime.now(dt.timezone.utc) - dibuat).days / 365.25
    return {
        "stars": stars,
        "followers": u.get("followers", 0),
        "repos": repos,
        "commits": search_count("commits", f"author:{user}"),
        "prs": search_count("issues", f"author:{user} type:pr"),
        "issues": search_count("issues", f"author:{user} type:issue"),
        "years": round(years, 1),
    }


def rank(value, thresholds):
    for r, t in zip(RANKS, thresholds):
        if value >= t:
            return r
    return "-"


def angka(v):
    if isinstance(v, float):
        return f"{v:g}"
    return f"{v/1000:.1f}k" if v >= 1000 else str(v)


def kartu(x, judul, nilai, satuan, r):
    w1, w2 = WARNA.get(r[0] if r != "-" else "-", WARNA["-"])
    piala = (
        f'<path d="M{x+37} 22h36v14c0 13-8 22-18 22s-18-9-18-22z" fill="{w1}" stroke="{w2}" stroke-width="2"/>'
        f'<path d="M{x+37} 26h-8c0 9 4 14 10 15M{x+73} 26h8c0 9-4 14-10 15" fill="none" stroke="{w2}" stroke-width="3"/>'
        f'<rect x="{x+51}" y="58" width="8" height="8" fill="{w2}"/>'
        f'<rect x="{x+42}" y="66" width="26" height="6" rx="2" fill="{w2}"/>'
    )
    return (
        f'<g><rect x="{x+0.5}" y="0.5" width="109" height="109" rx="6" fill="#282a36" stroke="#00D9FF" stroke-opacity="0.35"/>'
        f'{piala}'
        f'<text x="{x+55}" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="#282a36">{escape(r)}</text>'
        f'<text x="{x+55}" y="87" text-anchor="middle" font-size="11" font-weight="700" fill="#00D9FF">{escape(judul)}</text>'
        f'<text x="{x+55}" y="101" text-anchor="middle" font-size="10" fill="#f8f8f2">{escape(angka(nilai))} {escape(satuan)}</text></g>'
    )


def svg(d):
    lebar, jarak = 110, 8
    total = len(TROPHIES) * lebar + (len(TROPHIES) - 1) * jarak
    isi = "".join(
        kartu(i * (lebar + jarak), judul, d[k], sat, rank(d[k], th))
        for i, (judul, k, th, sat) in enumerate(TROPHIES)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="110" viewBox="0 0 {total} 110" '
        f'font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif" role="img" aria-label="GitHub Trophies">'
        f'{isi}</svg>\n'
    )


def main():
    user, out = sys.argv[1], sys.argv[2]
    d = data(user)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg(d))
    print(f"trophy: {out} {json.dumps(d)}")


if __name__ == "__main__":
    main()
