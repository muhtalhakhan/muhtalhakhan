"""Refresh the latest Learn with Talha posts in README.md.

Substack returns 403 to GitHub's runners, so the feed is read through rss2json.
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

SITE = "https://learnwithtalha.substack.com"
API = "https://api.rss2json.com/v1/api.json?rss_url=" + urllib.parse.quote(f"{SITE}/feed", safe="")
MAX_POSTS = 4
START, END = "<!-- BLOG-POST-LIST:START -->", "<!-- BLOG-POST-LIST:END -->"


def fetch(attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(API, headers={"User-Agent": "rss-reader"})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.load(response)
            if data.get("status") != "ok":
                raise ValueError(f"rss2json: {data.get('message')}")
            return data["items"]
        except (OSError, ValueError) as error:
            print(f"attempt {attempt} failed: {error}")
            if attempt == attempts:
                raise
            time.sleep(10 * attempt)


def line(post):
    title = " ".join(html.unescape(post["title"]).split())
    title = re.sub(r"([\\\[\]<>`*_])", r"\\\1", title)
    return f"- [{title}]({post['link']})"


# Only accept links to the newsletter itself, since the data comes via a third party.
link = re.compile(re.escape(SITE) + r"/p/[\w-]+")
posts = [p for p in fetch() if link.fullmatch(p["link"])]
if not posts:
    raise SystemExit("no posts found, README left unchanged")
posts.sort(key=lambda p: p["pubDate"], reverse=True)

readme = Path("README.md")
text = readme.read_text(encoding="utf-8")
before, rest = text.split(START, 1)
_, after = rest.split(END, 1)
body = "\n".join(line(p) for p in posts[:MAX_POSTS])
readme.write_text(f"{before}{START}\n{body}\n{END}{after}", encoding="utf-8")
print(body)
