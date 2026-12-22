import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://www.tn.gov.in/"
TARGET_URL = "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Connection": "keep-alive",
}


def build_session() -> requests.Session:
    """Create a requests Session with automatic retries and connection reuse."""
    session = requests.Session()
    session.headers.update(HEADERS)

    retry_strategy = Retry(
        total=3,
        backoff_factor=1.5,  # Waits 1.5s, 3s, 6s between retries
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def clean_text(text: str) -> str:
    """Collapse whitespace, newlines, and non-breaking spaces."""
    if not text:
        return ""
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_html(session: requests.Session, url: str) -> str:
    """Fetch HTML using the shared session with a generous timeout."""
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return response.text


def scrape_scheme_detail(session: requests.Session, url: str) -> str:
    """Fetch and clean the actual scheme details, stripping accessibility/UI chrome."""
    if not url:
        return ""
    try:
        html = fetch_html(session, url)
        soup = BeautifulSoup(html, "html.parser")

        # Remove standard non-content tags
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
            tag.decompose()

        # Remove accessibility menus, toolbars, breadcrumbs, and sidebars by id/class
        noise_pattern = re.compile(
            r"access|toolbar|breadcrumb|sidebar|skip|menu|widget|font|contrast|share|print",
            re.I,
        )
        for tag in list(soup.find_all(True)):
            # Guard against already-decomposed child tags
            if not tag.attrs:
                continue
            attr_str = " ".join(
                filter(None, [tag.get("id", ""), " ".join(tag.get("class", []))])
            )
            if attr_str and noise_pattern.search(attr_str):
                tag.decompose()

        # Strategy 1: Prefer the largest <table> if it has substantial text
        tables = soup.find_all("table")
        if tables:
            best_table = max(tables, key=lambda t: len(clean_text(t.get_text(" "))))
            table_text = clean_text(best_table.get_text(" | "))
            if len(table_text) > 100:
                return table_text

        # Strategy 2: Fall back to the cleaned page body
        body_text = clean_text(soup.body.get_text(" ")) if soup.body else ""

        # Trim any leftover accessibility prefix text just in case
        marker = "Reset All Settings"
        if marker in body_text:
            body_text = body_text.split(marker, 1)[-1].strip()

        return body_text
    except Exception as exc:
        print(f"  [WARN] Failed to fetch {url}: {exc}")
        return ""

def scrape_schemes(url: str = TARGET_URL, max_items: int | None = None) -> list[dict]:
    """Scrape scheme listings and follow each detail_url for full content."""
    session = build_session()
    print(f"Fetching list page: {url}")
    html = fetch_html(session, url)
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    links = []
    seen_urls = set()

    for link in soup.find_all("a", href=True):
        href = link["href"]
        text = clean_text(link.get_text(" "))
        if ("scheme_details" in href.lower() or "detail" in href.lower()) and len(text) > 5:
            full_url = urljoin(BASE_URL, href)
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            links.append({"title": text, "detail_url": full_url})

    if max_items:
        links = links[:max_items]

    print(f"Found {len(links)} scheme links. Fetching details...")
    schemes = []
    for idx, item in enumerate(links, start=1):
        print(f"  [{idx}/{len(links)}] {item['title']}")
        detail_text = scrape_scheme_detail(session, item["detail_url"])
        schemes.append({
            "title": item["title"],
            "detail_url": item["detail_url"],
            "content": detail_text,
        })
        time.sleep(1.0)  # Polite delay to avoid connection drops

    return schemes


if __name__ == "__main__":
    data = scrape_schemes(max_items=None)
    non_empty = [d for d in data if d["content"]]
    print(f"\nScraped {len(data)} schemes ({len(non_empty)} with content).")

    out_path = Path(__file__).resolve().parent.parent / "schemes_detailed.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Saved preview data to: {out_path}")

    if non_empty:
        print("\nFirst non-empty item preview (first 600 chars):")
        print(json.dumps({
            "title": non_empty[0]["title"],
            "detail_url": non_empty[0]["detail_url"],
            "content_preview": non_empty[0]["content"][:1200],
        }, indent=2, ensure_ascii=False))