import hashlib
import os
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = os.environ.get("TARGET_URL", "https://example.com")
HASH_FILE = "last_hash.txt"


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
        page.goto(url, wait_until="networkidle", timeout=30000)
        html = page.content()
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()

    clean_text = " ".join(soup.stripped_strings)
    return hashlib.sha256(clean_text.encode("utf-8")).hexdigest()


def main():
    current_hash = get_page_hash(URL)
    last_hash = ""

    if os.path.exists(HASH_FILE):
        with open(HASH_FILE, "r", encoding="utf-8") as f:
            last_hash = f.read().strip()

    with open(HASH_FILE, "w", encoding="utf-8") as f:
        f.write(current_hash)

    if not last_hash:
        print("First run: saved initial page hash.")
    elif current_hash != last_hash:
        print(f"ALERT: Page changed! ({URL})")
        with open("changed.flag", "w", encoding="utf-8") as f:
            f.write("changed")
    else:
        print("No changes detected.")


if __name__ == "__main__":
    main()
