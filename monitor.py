import hashlib
import os
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = os.environ.get("TARGET_URL", "https://example.com")
HASH_FILE = "last_hash.txt"


def find_target_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()

    # Match "Pending Inspection" or "Pending Inspections" (singular or plural)
    heading = soup.find(string=re.compile(r"Pending Inspection", re.IGNORECASE))
    if not heading:
        return None

    target_table = heading.find_next("table")
    if target_table:
        return " ".join(target_table.stripped_strings)

    # Fallback: grab the parent container if LADBS uses <div> layout instead of <table>
    parent = heading.find_parent(["div", "section", "tr"])
    return " ".join(parent.stripped_strings) if parent else None


def get_page_hash(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        )
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=30000)

        # Wait briefly for dynamic tables or iframes to finish rendering
        page.wait_for_timeout(4000)

        # Check main page first, then any embedded iframes
        all_html = [page.content()]
        for frame in page.frames:
            try:
                all_html.append(frame.content())
            except Exception:
                pass

        browser.close()

    for html in all_html:
        target_text = find_target_text(html)
        if target_text:
            print(f"Monitored text: {target_text}")
            return hashlib.sha256(target_text.encode("utf-8")).hexdigest()

    # Diagnostic output if the heading still isn't found
    soup = BeautifulSoup(all_html[0], "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    preview = " ".join(soup.stripped_strings)[:1000]
    print(f"DEBUG - Page text seen by script: {preview}")
    raise ValueError("Could not find 'Pending Inspection' section on the page.")


def main():
    current_hash = get_page_hash(URL)
    last_hash = ""

    if os.path.exists(HASH_FILE):
        with open(HASH_FILE, "r", encoding="utf-8") as f:
            last_hash = f.read().strip()

    with open(HASH_FILE, "w", encoding="utf-8") as f:
        f.write(current_hash)

    if not last_hash:
        print("First run: saved initial section hash.")
    elif current_hash != last_hash:
        print(f"ALERT: Pending Inspections changed! ({URL})")
        with open("changed.flag", "w", encoding="utf-8") as f:
            f.write("changed")
    else:
        print("No changes detected in Pending Inspections.")


if __name__ == "__main__":
    main()
