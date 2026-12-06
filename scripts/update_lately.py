"""Rebuild the "Lately" list in index.html from the Expanse blog's RSS feed."""
import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://expanse.sh/rss.xml"
PAGE = Path(__file__).resolve().parent.parent / "index.html"
LIMIT = 8


def blog_items(xml_bytes):
    items = []
    for item in ET.fromstring(xml_bytes).iter("item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not title or not url.startswith("https://expanse.sh/blog/"):
            continue
        date = parsedate_to_datetime(item.findtext("pubDate"))
        items.append((
            date.strftime("%Y-%m-%d"),
            f'    <li data-blog data-date="{date:%Y-%m-%d}">{date:%b %Y}: '
            f'<a href="{html.escape(url)}">{html.escape(title)}</a></li>',
        ))
    if not items:
        raise SystemExit("no posts in the feed, leaving the page as it is")
    return items


def rebuild(page, posts):
    block = re.search(r"(<!-- lately:start[^\n]*-->\n)(.*?)(<!-- lately:end -->)", page, re.S)
    if not block:
        raise SystemExit("lately markers are missing from index.html")
    by_hand = [
        (re.search(r'data-date="([\d-]+)"', line).group(1), line)
        for line in block.group(2).splitlines()
        if "data-date=" in line and "data-blog" not in line
    ]
    newest = sorted(posts + by_hand, key=lambda entry: entry[0], reverse=True)[:LIMIT]
    # keep every hand written line in the file, even ones past the limit
    kept = newest + [entry for entry in by_hand if entry not in newest]
    body = "".join(line + "\n" for _, line in kept)
    return page[: block.start(2)] + body + page[block.end(2) :]


def main():
    request = urllib.request.Request(FEED, headers={"User-Agent": "blog-list-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        posts = blog_items(response.read())
    old = PAGE.read_text(encoding="utf-8")
    new = rebuild(old, posts)
    if new != old:
        PAGE.write_text(new, encoding="utf-8")
        print("updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()
