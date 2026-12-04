from datetime import timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

FEED = "https://putl.online/rss.xml"
START = "<!-- BLOG_POSTS:START -->"
END = "<!-- BLOG_POSTS:END -->"

request = Request(FEED, headers={
    "User-Agent": "heysuiyi-profile-rss/1.0 (+https://github.com/heysuiyi/heysuiyi)",
    "Accept": "application/rss+xml, application/xml;q=0.9",
})
with urlopen(request, timeout=30) as response:
    feed = ElementTree.fromstring(response.read())

rows = []
seen = set()
for item in feed.findall("./channel/item"):
    title = " ".join((item.findtext("title") or "").split())
    link = (item.findtext("link") or "").strip()
    url = urlsplit(link)
    if not title or url.scheme != "https" or url.netloc != "putl.online":
        continue
    if not url.path.startswith("/blog/") or url.path == "/blog/" or url.query or url.fragment:
        continue
    if link in seen:
        continue
    seen.add(link)
    label = re.sub(r"([\\<>&*_`\[\]~])", r"\\\1", title)
    href = quote(link, safe=":/%")
    published = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone.utc)
    rows.append(f"- [{label}]({href}) · {published:%Y-%m-%d}")
    if len(rows) == 5:
        break

if not rows:
    raise SystemExit("No blog articles found in the RSS feed.")

readme = Path("README.md")
before, marker, rest = readme.read_text(encoding="utf-8").partition(START)
_, end, after = rest.partition(END)
if not marker or not end or START in after or END in after or END in before:
    raise SystemExit("Expected one pair of blog post markers in README.md.")

readme.write_text(before + START + "\n" + "\n".join(rows) + "\n" + END + after, encoding="utf-8")
