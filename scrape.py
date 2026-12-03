# scrape.py
# This program visits sistersofcode.org, follows the links to the other pages
# on the same website, and saves the text it finds into a file.

import json                                     # lets us save data to a file
import requests                                 # downloads web pages
from bs4 import BeautifulSoup                   # reads the text inside web pages
from urllib.parse import urljoin, urlparse      # helpers for working with links

START_URL = "https://www.sistersofcode.org/"    # the page we start from
DOMAIN = urlparse(START_URL).netloc             # the website name, so we stay on this site
MAX_PAGES = 400                                 # safety limit so it never runs forever
SKIP_WORDS = ["/hashtags/", "/tags/"]           # skip these repeated tag pages

# Read the sitemap so we also visit pages that are hard to reach by links
def get_links(url):
    # Return every web address listed in a sitemap file
    response = requests.get(url, timeout=15)
    response.raise_for_status()  # stop with an error if the download failed
    soup = BeautifulSoup(response.text, "html.parser")
    return [tag.get_text(strip=True) for tag in soup.find_all("loc")]

to_visit = [START_URL]   # pages waiting to be visited
for link in get_links(START_URL + "sitemap.xml"):
    if link.endswith(".xml"):            # a smaller sitemap, so open it too
        to_visit += get_links(link)
    else:                                # a normal page
        to_visit.append(link)
visited = set()          # pages we have already visited
pages = []               # the text we collect from each page

while to_visit and len(visited) < MAX_PAGES:
    url = to_visit.pop(0)              # take the next page from the waiting list 
    if url in visited:                 # skip it if we already did it
        continue
    visited.add(url)
    print("Reading:", url)

    # Download the page (if it fails, skip it instead of crashing)
    try:
        response = requests.get(url, timeout=15)
    except requests.RequestException as error:
        print("  Could not load:", error)
        continue

    # Only keep normal web pages (not images or PDFs)
    if response.status_code != 200:
        continue
    if "text/html" not in response.headers.get("Content-Type", ""):
        continue

    soup = BeautifulSoup(response.text, "html.parser")

    # Find every link on the page and add new pages from the same website
    for link in soup.find_all("a", href=True):
        full_link = urljoin(url, link["href"]).split("#")[0]
        # Skip any link that contains one of the SKIP_WORDS
        if any(word in full_link for word in SKIP_WORDS):
            continue
        if urlparse(full_link).netloc == DOMAIN and full_link not in visited:
            to_visit.append(full_link)

    # Remove parts that are not useful text (code, styles, menus, footers)
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    # Get the clean text and store it with its web address
    text = soup.get_text(separator="\n", strip=True)
    pages.append({"url": url, "text": text})

# Save everything into a file called site_data.json
with open("site_data.json", "w", encoding="utf-8") as file:
    json.dump(pages, file, ensure_ascii=False, indent=2)

print("Done! Saved", len(pages), "pages.")


# ---- Check: which pages in the sitemap did we miss? ----

def get_links(url):
    # Return every web address listed in a sitemap file
    response = requests.get(url, timeout=15)
    response.raise_for_status()  # stop with an error if the download failed
    soup = BeautifulSoup(response.text, "html.parser")
    return [tag.get_text(strip=True) for tag in soup.find_all("loc")]

# The main sitemap may list pages, or list smaller sitemaps
all_pages = []
for link in get_links("https://www.sistersofcode.org/sitemap.xml"):
    if link.endswith(".xml"):            # a smaller sitemap, so open it too
        all_pages += get_links(link)
    else:                                # a normal page
        all_pages.append(link)

# The pages we just collected
saved = {page["url"].rstrip("/") for page in pages}

# Keep only the pages that are not saved yet
missing = [url for url in all_pages if url.rstrip("/") not in saved]

print("Pages in sitemap:", len(all_pages))
print("Missing pages:", len(missing))
for url in missing:
    print(url)