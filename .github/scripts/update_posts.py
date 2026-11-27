"""Rewrite the "Recent posts" list in README.md from the blog's Atom feed."""

import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

FEED_URL = "https://strukchinsky.ru/feed.xml"
README = Path(__file__).resolve().parents[2] / "README.md"
LIMIT = 5
START = "<!-- posts:start -->"
END = "<!-- posts:end -->"
ATOM = {"a": "http://www.w3.org/2005/Atom"}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def escape(text):
    return re.sub(r"([\\\[\]*_`])", r"\\\1", text).replace("<", "&lt;")


def first_sentence(text):
    text = " ".join(text.split())
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    return match.group(1) if match else text


def render(entry):
    title = entry.findtext("a:title", "", ATOM).strip()
    url = entry.find("a:link", ATOM).get("href")
    published = entry.findtext("a:published", "", ATOM) or entry.findtext("a:updated", "", ATOM)
    date = datetime.fromisoformat(published.replace("Z", "+00:00"))
    line = f"- **[{escape(title)}]({url})** · {date:%b} {date.day}, {date.year}"
    summary = entry.findtext("a:summary", "", ATOM).strip()
    if summary:
        line += f"<br>\n  {escape(first_sentence(summary))}"
    return date, line


def main():
    root = ET.fromstring(fetch(FEED_URL))
    posts = sorted((render(e) for e in root.findall("a:entry", ATOM)), reverse=True)
    if not posts:
        sys.exit(f"no entries in {FEED_URL}, leaving README unchanged")

    readme = README.read_text(encoding="utf-8")
    if readme.count(START) != 1 or readme.count(END) != 1:
        sys.exit(f"README.md must contain exactly one {START} and one {END}")

    body = "\n".join(line for _, line in posts[:LIMIT])
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    updated = pattern.sub(lambda _: f"{START}\n{body}\n{END}", readme)
    if updated != readme:
        README.write_text(updated, encoding="utf-8")
        print(f"updated README.md with {min(len(posts), LIMIT)} posts")
    else:
        print("README.md already up to date")


if __name__ == "__main__":
    main()
