import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import sys
from collections import deque

# Optional: robots.txt parser
try:
    from urllib.robotparser import RobotFileParser
    ROBOT_SUPPORT = True
except ImportError:
    ROBOT_SUPPORT = False

def is_same_domain(url, base_domain):
    """Check if the URL belongs to the same domain as the base."""
    parsed = urlparse(url)
    return parsed.netloc == base_domain or parsed.netloc == ''

def get_domain(url):
    """Extract domain from URL."""
    parsed = urlparse(url)
    return parsed.netloc

def can_fetch(user_agent, url, robots_parser=None):
    """Check robots.txt if available."""
    if not ROBOT_SUPPORT or robots_parser is None:
        return True
    return robots_parser.can_fetch(user_agent, url)

def crawl_for_images(start_url, max_pages=1000, delay=1, obey_robots=True):
    """
    Crawl a website starting from start_url and collect all image URLs.
    Args:
        start_url: The URL to start crawling from.
        max_pages: Maximum number of pages to crawl.
        delay: Seconds to wait between requests.
        obey_robots: Whether to respect robots.txt.
    Returns:
        A set of image URLs.
    """
    # Normalize start_url
    if not start_url.startswith(('http://', 'https://')):
        start_url = 'http://' + start_url

    base_domain = get_domain(start_url)
    user_agent = "Mozilla/5.0 (compatible; ImageCrawler/1.0)"

    # Setup robots.txt parser if needed
    robots_parser = None
    if obey_robots and ROBOT_SUPPORT:
        robots_url = urljoin(start_url, '/robots.txt')
        robots_parser = RobotFileParser()
        robots_parser.set_url(robots_url)
        try:
            robots_parser.read()
            print(f"Loaded robots.txt from {robots_url}")
        except Exception as e:
            print(f"Could not fetch robots.txt: {e}")

    # Queue for URLs to visit
    to_visit = deque([start_url])
    visited = set()
    images = set()

    while to_visit and len(visited) < max_pages:
        url = to_visit.popleft()
        if url in visited:
            continue

        # Check robots.txt
        if not can_fetch(user_agent, url, robots_parser):
            print(f"Skipping {url} (disallowed by robots.txt)")
            visited.add(url)
            continue

        print(f"Crawling: {url}")
        try:
            response = requests.get(url, headers={'User-Agent': user_agent}, timeout=10)
            if response.status_code != 200:
                print(f"  -> HTTP {response.status_code}, skipping")
                visited.add(url)
                continue

            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract images from current page
            for img in soup.find_all('img'):
                src = img.get('src')
                if not src:
                    continue
                # Make absolute URL
                img_url = urljoin(url, src)
                # Remove fragment and query parameters if desired (optional)
                # parsed = urlparse(img_url)
                # img_url = parsed.scheme + "://" + parsed.netloc + parsed.path
                images.add(img_url)

            # Find all links to follow (same domain)
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(url, href)
                # Only follow same-domain links
                if is_same_domain(full_url, base_domain) and full_url not in visited:
                    # Avoid adding duplicates to queue
                    if full_url not in to_visit:
                        to_visit.append(full_url)

            visited.add(url)
            time.sleep(delay)

        except Exception as e:
            print(f"Error crawling {url}: {e}")
            visited.add(url)

    return images

if __name__ == "__main__":
    # Get start URL from command line argument
    if len(sys.argv) < 2:
        print("Usage: python image_crawler.py <start_url> [max_pages]")
        sys.exit(1)

    start_url = sys.argv[1]
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    delay = 1  # seconds between requests

    print(f"Starting crawl from {start_url}, max pages: {max_pages}, delay: {delay}s")
    image_urls = crawl_for_images(start_url, max_pages=max_pages, delay=delay)

    # Save results to a file
    output_file = "image_urls.txt"
    with open(output_file, "w") as f:
        for url in sorted(image_urls):
            f.write(url + "\n")

    print(f"\nCrawl finished. Found {len(image_urls)} image URLs.")
    print(f"Results saved to {output_file}")