import json
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def scrape_details():
    with open("schemes_raw.json", "r", encoding="utf-8") as f:
        raw = json.load(f)

    # Keep only actual scheme detail links and deduplicate
    seen = set()
    targets = []
    for item in raw:
        link = item.get("link", "")
        if "scheme_details.php?id=" in link and link not in seen:
            seen.add(link)
            targets.append(item)

    print(f"Found {len(targets)} unique scheme detail pages.")

    detailed_schemes = []
    for i, item in enumerate(targets, 1):
        title = item.get("title", "").strip()
        url = item["link"]
        print(f"[{i}/{len(targets)}] Fetching: {title[:60]}...")

        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # Remove nav, header, footer, scripts to keep only scheme content
            for tag in soup(["script", "style", "nav", "header", "footer"]):
                tag.decompose()

            # Prefer table/main content if available, else cleaned body text
            main = soup.find("main") or soup.find(id="content") or soup.body
            text = main.get_text("\n", strip=True) if main else ""

            # Clean extra blank lines
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            clean_text = "\n".join(lines)

            detailed_schemes.append({
                "title": title,
                "url": url,
                "details": clean_text
            })
            time.sleep(0.3)  # polite delay
        except Exception as e:
            print(f"   Error fetching {url}: {e}")

    with open("schemes_clean.json", "w", encoding="utf-8") as f:
        json.dump(detailed_schemes, f, indent=2, ensure_ascii=False)

    print(f"\nDone! Saved {len(detailed_schemes)} full schemes to schemes_clean.json")
    if detailed_schemes:
        print("\nSample snippet from first scheme:")
        print(detailed_schemes[0]["title"])
        print(detailed_schemes[0]["details"][:400], "...")

if __name__ == "__main__":
    scrape_details()