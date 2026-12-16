import hashlib
import os
from bs4 import BeautifulSoup
import requests

URL = os.environ.get("TARGET_URL", "https://example.com")
HASH_FILE = "last_hash.txt"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def get_page_hash(url):
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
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

    # Always save the newest page snapshot first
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
