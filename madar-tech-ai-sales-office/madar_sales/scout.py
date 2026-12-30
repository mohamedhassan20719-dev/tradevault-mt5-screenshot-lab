import json
import re
import urllib.request
import urllib.parse
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))
def clean_html(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", value).strip()
    return re.sub(r"\\s+", " ", value).strip()

def fetch_feed(feed):
    request = urllib.request.Request(feed["url"], headers={
        "User-Agent": "Mozilla/5.0 (compatible; MadarTechSalesOffice/2.0; +https://github.com/)"
    })
    with urllib.request.urlopen(request, timeout=18) as response:
        raw = response.read(2_000_000)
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
        "query": search["query"], "tags": "comment", "hitsPerPage": 40
    })
    url = "https://hn.algolia.com/api/v1/search_by_date?" + params
    request = urllib.request.Request(url, headers={
        "User-Agent": "MadarTechSalesOffice/2.0 (public research; https://github.com/)"
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read(2_000_000).decode("utf-8"))
    items = []
    for hit in payload.get("hits", []):
        comment = clean_html(hit.get("comment_text", ""))
        object_id = str(hit.get("objectID", ""))
        if not comment or not object_id.isdigit():
            continue
        items.append({
            "source": search["name"], "title": comment[:280],
            "summary": clean_html(hit.get("story_title", ""))[:500],
            "url": "https://news.ycombinator.com/item?id=" + object_id,
            "published": hit.get("created_at", ""),
            "source_type": "community",
            "author": hit.get("author", ""),
            "evidence_type": "public_comment"
        })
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
    unique = {}
    for item in items:
        unique[item["url"]] = item
    return list(unique.values()), errors
