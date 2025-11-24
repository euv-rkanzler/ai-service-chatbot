import requests
import hashlib
import re
import urllib.robotparser
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter
from langdetect import DetectorFactory, detect
from queue import Queue
from tenacity import retry, stop_after_attempt, wait_exponential
import threading
import pathspec
import logging
from logger import setup_logger
from normalizeurl import normalize
from sqlalchemy.orm import Session
from db import SessionLocal
import crud
from config import settings

# Get URL configs
db_url_configs = crud.get_all_url_configs(db=SessionLocal())

# Instantiate the logger
logger = setup_logger(level=logging.DEBUG)

# Instantiate the queue
crawler_queue = Queue()

# Add all URL's from url_configs table to the queue
for url_config in db_url_configs:
    crawler_queue.put(url_config.url)

# Define a thread-safe set for visited URLs
visited_urls = set()
visited_lock = threading.Lock()

# Set maximum crawl limit
max_crawl = 20

# Activate thread lock to prevent race conditions
data_lock = threading.Lock()

# Initialize session
session = requests.Session()

# Enforce consistent results for language detection
DetectorFactory.seed = 0

# Markdown converter
def md(soup, **options):
    return MarkdownConverter(**options).convert_soup(soup)

# Implement a request retry
@retry(
    stop=stop_after_attempt(4),  # Max retries
    wait=wait_exponential(multiplier=5, min=4, max=5) # Exponential backoff
)

# Skip non-HTML links
def skip_url(url: str):
    skip_extensions = (
        ".xml", ".json", ".pdf", ".jpg", ".jpeg", ".png", ".gif",
        ".tif", ".svg", ".zip", ".rar", ".mp4", ".mp3", ".ico"
    )
    return url.lower().endswith(skip_extensions)

# gitignore-style pattern matching
def ignore_path(url: str, wildcard_pattern: str = None):
    if not wildcard_pattern:
        return False

    url_parsed = requests.compat.urlparse(url)
    spec = pathspec.PathSpec.from_lines('gitwildmatch', wildcard_pattern.splitlines())

    if spec.match_file(url_parsed.path):
        logger.info("Exclude Link: %s", url)
        return True

    return False

def clean_title(title: str = "untitled"):
    if title == "untitled":
        return title

    # Replace non-alphanumeric characters with underscores
    title = "".join(char if char.isalnum() else "_" for char in title)
    # Replace multiple consecutive underscores with single underscore
    title = re.sub(r'_+', '_', title)
    # Truncate to 64 characters maximum
    title = title[:64]

    return title

def is_empty_markdown(markdown, min_length=50):
    if not markdown or not markdown.strip():
        return True
    if len(markdown.strip()) < min_length:
        return True
    if all(phrase in markdown.lower() for phrase in ["impressum", "kontakt", "sitemap"]):
        return True
    return False

def md5_hash(data: str):
    hash = hashlib.md5(data.encode('utf-8')).hexdigest()
    return hash

def find_config_url(url: str, url_configs: list):
    """
    Find the closest matching url from the url_configs table.

    Args:
        url (str): URL to search for
        url_configs (list): SQLAlchemy list of rows

    Returns:
        The closest matching url from the url_configs table as SQLAlchemy row, or None if no match
    """
    best_match = None
    best_length = -1

    for url_config in url_configs:
        target_url = url_config.url
        # Check if url starts with target_url
        if url.startswith(target_url) or url == target_url:
            # Check if this is a better (longer) match
            if len(target_url) > best_length:
                best_length = len(target_url)
                best_match = url_config

    return best_match

# Check robots.txt rules for the URL
def is_allowed(url: str, user_agent: str = "*"):
    rp = urllib.robotparser.RobotFileParser()
    url_parsed = requests.compat.urlparse(url)
    robots_url = f"{url_parsed.scheme}://{url_parsed.netloc}/robots.txt"

    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except:
        logger.warning("robots.txt not accessible, proceeding with: %s", url)
        return False

# Check for redirects
def get_redirect(url: str):
    headers = {
        "User-Agent": settings.app_title,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Connection": "keep-alive",
        # Try to access header data only
        "Range": "bytes=0-0"
    }

    try:
        response = session.get(url=url, headers=headers, allow_redirects=False)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        logger.warning("HTTP error occurred: %s", e)
        return None
    except requests.exceptions.RequestException as e:
        logger.warning("A request error occurred: %s", e)
        return None

    if response.is_redirect:
        location = response.headers.get("Location", "")
        if not location.startswith("http"):
            location = requests.compat.urljoin(response.url, location)

        logger.debug("Redirect: %s to: %s", url, location)
        return location

    return None

def fetch_url(url: str):
    headers = {
        "User-Agent": settings.app_title,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Connection": "keep-alive"
    }

    try:
        response = session.get(url=url, headers=headers)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        logger.warning("HTTP error occurred: %s", e)
        return None
    except requests.exceptions.RequestException as e:
        logger.warning("A request error occurred: %s", e)
        return None

    # Fetch only real HTML pages
    content_type = response.headers.get("Content-Type", "")
    if "text/html" in content_type:
        return response
    else:
        return None

def crawler():
    # Set a crawl counter to track the crawl depth
    crawl_count = 0

    while (not crawler_queue.empty()) and crawl_count < max_crawl:
        if not crawler_queue.empty():
            current_url = crawler_queue.get()
        else:
            break

        # Check for redirects before scraping
        location = get_redirect(current_url)
        if location:
            current_url = location

        with visited_lock:
            if current_url in visited_urls:
                logger.debug("Page already visited: %s", current_url)
                continue

            # Add the current URL to the URL set
            visited_urls.add(current_url)

        if not is_allowed(current_url):
            logger.warning("Crawling not allowed for URL: %s", current_url)
            continue

        # Request the target URL
        response = fetch_url(current_url)
        if not response:
            continue

        # Parse the HTML
        soup = BeautifulSoup(response.content, "html.parser")

        # Collect all the links
        for link_element in soup.find_all("a", href=True):
            url = link_element["href"].strip()
            # Check if the URL is absolute or relative
            if not url.startswith("http"):
                absolute_url = requests.compat.urljoin(current_url, url)
            else:
                absolute_url = url

            logger.debug("Found Link: [%s](%s) on Page: %s", link_element.get_text(strip=True), absolute_url, current_url)

            # Normalize URL
            absolute_url = normalize(absolute_url)

            with visited_lock:
                # Ensure the crawled link belongs to the target domain and hasn't been visited
                url_config = find_config_url(url=absolute_url, url_configs=db_url_configs)
                if url_config:
                    if (not ignore_path(url=absolute_url, wildcard_pattern=url_config.wildcard_pattern) # Skip excluded paths
                        and absolute_url not in visited_urls
                        and not skip_url(absolute_url) # Skip non-HTML links
                    ):
                        logger.debug("Queue Link: [%s](%s)", link_element.get_text(strip=True), absolute_url)
                        crawler_queue.put(absolute_url)

        # Get page title
        page_title = soup.title.get_text(strip=True)
        if not page_title:
            page_title = "Untitled"

        # Remove head, script, style, and other tags that don't carry useful content from body
        for tag in soup.find_all(["head", "script", "noscript", "style"]):
            tag.decompose()

        # Convert HTML to markdown
        markdown_text = md(soup)

        if is_empty_markdown(markdown_text):
            logger.info("Skipping: %s no meaningful content after extraction.", current_url)
            continue

        markdown_hash = md5_hash(markdown_text)

        # Check if content is already indexed
        db_document = crud.get_document(
            db=SessionLocal(),
            attr="markdown_hash",
            value=markdown_hash
        )

        if db_document:
            if db_document.url != current_url:
                logger.info("Duplicate Content: %s == %s)", db_document.url, current_url)
                continue

        # Check if content has change since last run
        db_document = crud.get_document(
            db=SessionLocal(),
            attr="url",
            value=current_url
        )

        if db_document:
            if db_document.markdown_hash == markdown_hash:
                logger.debug("Latest content already indexed: %s)", current_url)
                continue

        # Safe language detection
        language = detect(markdown_text)
        logger.debug("Detected Language: [%s](%s)", language, current_url)

        # Determine url_config ID
        url_config = find_config_url(url=current_url, url_configs=db_url_configs)
        url_config_id = url_config.id

        # Save page in document table
        document = {
            "url_config_id": url_config_id,
            #"vector_file_id":
            #"old_file_id":
            "url": current_url,
            "title": page_title,
            "safe_title": clean_title(page_title),
            "language": language,
            #"summary":
            #"tags":
            "markdown_content": markdown_text,
            "markdown_hash": markdown_hash,
            #"page_type":
        }

        crud.add_document(db=SessionLocal(), document=document)

        # Update the crawl count
        crawl_count += 1

# Specify the number of threads to use
num_workers = 4
threads = []

# Start worker threads
for _ in range(num_workers):
    thread = threading.Thread(target=crawler, daemon=True)
    threads.append(thread)
    thread.start()

# Wait for all threads to finish
for thread in threads:
    thread.join()