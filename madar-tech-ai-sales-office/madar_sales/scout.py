import json
import re
import urllib.request
import urllib.parse
from pathlib import Path
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MQL5_JOB_URLS = [
    "https://www.mql5.com/en/job/expert?orderby=created&tab=new",
    "https://www.mql5.com/en/job/other?orderby=created&tab=new",
]

def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def clean_html(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", value).strip()

def _request(url, limit=2_000_000):
    request = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; MadarTechSalesOffice/3.0; public research)"
    })
    with urllib.request.urlopen(request, timeout=12) as response:
        return response.read(limit).decode("utf-8", errors="replace")

def fetch_feed(feed):
    raw = _request(feed["url"])
    xml_root = ET.fromstring(raw)
    entries = list(xml_root.findall(".//item"))[:50]
    entries += list(xml_root.findall(".//{http://www.w3.org/2005/Atom}entry"))[:50]
    items = []
    for entry in entries:
        def child_text(names):
            for name in names:
                node = entry.find(name)
                if node is not None and node.text:
                    return node.text
            return ""
        link = child_text(["link", "{http://www.w3.org/2005/Atom}link"])
        if not link:
            atom_link = entry.find("{http://www.w3.org/2005/Atom}link")
            if atom_link is not None:
                link = atom_link.attrib.get("href", "")
        title = clean_html(child_text(["title", "{http://www.w3.org/2005/Atom}title"]))
        summary = clean_html(child_text(["description", "summary", "{http://www.w3.org/2005/Atom}summary", "{http://www.w3.org/2005/Atom}content"]))
        published = child_text(["pubDate", "published", "updated", "{http://www.w3.org/2005/Atom}published"])
        if title and link.startswith(("https://", "http://")):
            items.append({
                "source": feed["name"], "title": title[:300],
                "summary": summary[:1600], "url": link,
                "published": published, "source_type": feed.get("type", "news")
            })
    return items

def fetch_hn_search(search):
    params = urllib.parse.urlencode({
        "query": search["query"], "tags": search.get("tags", "comment"),
        "hitsPerPage": 100
    })
    url = "https://hn.algolia.com/api/v1/search_by_date?" + params
    payload = json.loads(_request(url).encode("utf-8"))
    items = []
    for hit in payload.get("hits", []):
        comment = clean_html(hit.get("comment_text", "") or hit.get("story_text", "") or hit.get("title", ""))
        object_id = str(hit.get("objectID", ""))
        if not comment or not object_id.isdigit():
            continue
        is_story = hit.get("_tags") and "story" in hit.get("_tags", [])
        items.append({
            "source": search["name"], "title": comment[:500],
            "summary": clean_html(hit.get("story_title", ""))[:500],
            "url": "https://news.ycombinator.com/item?id=" + object_id,
            "published": hit.get("created_at", ""),
            "source_type": "community", "author": hit.get("author", ""),
            "evidence_type": "public_story" if is_story else "public_comment"
        })
    return items

class _Mql5PageParser(HTMLParser):
    SKIP_TAGS = {"script", "style", "noscript", "svg"}
    def __init__(self):
        super().__init__()
        self.links = {}
        self.text = []
        self.title = []
        self.time_values = []
        self._capture = None
        self._in_h1 = False
        self._skip_depth = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "a":
            href = attrs.get("href", "")
            match = re.search(r"^/en/job/(\\d+)(?:$|[/?#])", href)
            if match:
                self._capture = (match.group(1), href, [])
        if tag == "h1":
            self._in_h1 = True
        if tag == "time" and attrs.get("datetime"):
            self.time_values.append(attrs["datetime"])
    def handle_endtag(self, tag):
        if self._skip_depth:
            if tag in self.SKIP_TAGS:
                self._skip_depth -= 1
            return
        if tag == "a" and self._capture:
            job_id, href, words = self._capture
            self.links[job_id] = (href, clean_html(" ".join(words)))
            self._capture = None
        if tag == "h1":
            self._in_h1 = False
    def handle_data(self, data):
        if self._skip_depth:
            return
        value = data.strip()
        if value:
            self.text.append(value)
            if self._capture:
                self._capture[2].append(value)
            if self._in_h1:
                self.title.append(value)

def extract_mql5_description(parts):
    values = [clean_html(str(part)) for part in parts if clean_html(str(part))]
    lowered = [value.lower() for value in values]
    start = -1
    for marker in ("specification", "description"):
        if marker in lowered:
            start = lowered.index(marker) + 1
            break
    if start < 0:
        return ""
    end = len(values)
    for marker in ("responded", "project information", "similar orders", "rate the customer"):
        if marker in lowered[start:]:
            end = min(end, lowered.index(marker, start))
    return clean_html(" ".join(values[start:end]))[:3500]

def fetch_mql5_jobs(url, limit=12):
    listing = _Mql5PageParser()
    listing.feed(_request(url))
    items = []
    for job_id, (href, link_title) in list(listing.links.items())[:limit]:
        job_url = "https://www.mql5.com" + href
        try:
            page = _Mql5PageParser()
            page.feed(_request(job_url))
            title = clean_html(" ".join(page.title)) or link_title
            body = extract_mql5_description(page.text)
            full_text = clean_html(" ".join(page.text))
            published = page.time_values[0] if page.time_values else ""
            budget_match = re.search(r"Budget\\s+([0-9][0-9 .+\\-–]*\\s*USD)", full_text, re.IGNORECASE)
            if title and body:
                items.append({
                    "source": "MQL5 public freelance job board",
                    "title": title[:500], "summary": body,
                    "url": job_url, "published": published,
                    "budget": budget_match.group(1).strip() if budget_match else "",
                    "source_type": "marketplace_request",
                    "evidence_type": "public_paid_job_listing",
                    "contact_channel": "MQL5 platform only"
                })
        except Exception:
            # One stale/deleted job must not abort the whole daily research run.
            continue
    return items

def discover():
    feeds = load_json("config/feeds.json")
    searches = load_json("config/searches.json")
    items, errors = [], []
    for feed in feeds:
        try:
            items.extend(fetch_feed(feed))
        except Exception as exc:
            errors.append("{}: {}: {}".format(feed["name"], type(exc).__name__, exc))
    for search in searches:
        try:
            items.extend(fetch_hn_search(search))
        except Exception as exc:
            errors.append("{}: {}: {}".format(search["name"], type(exc).__name__, exc))
    for url in MQL5_JOB_URLS:
        try:
            items.extend(fetch_mql5_jobs(url))
        except Exception as exc:
            errors.append("MQL5 job board {}: {}: {}".format(url, type(exc).__name__, exc))
    unique = {}
    for item in items:
        unique[item["url"]] = item
    return list(unique.values()), errors
