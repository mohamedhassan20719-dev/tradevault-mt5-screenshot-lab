import json
import re
import urllib.request
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def clean_html(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\\s+", " ", value).strip()

def fetch_feed(feed):
    request = urllib.request.Request(feed["url"], headers={
        "User-Agent": "Mozilla/5.0 (compatible; MadarTechSalesOffice/1.1; +https://github.com/)"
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

def discover():
    feeds = load_json("config/feeds.json")
    items, errors = [], []
    for feed in feeds:
        try:
            items.extend(fetch_feed(feed))
        except Exception as exc:
            errors.append(f'{feed["name"]}: {type(exc).__name__}: {exc}')
    unique = {}
    for item in items:
        unique[item["url"]] = item
    return list(unique.values()), errors
