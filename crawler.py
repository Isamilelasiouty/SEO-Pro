import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from collections import deque
import re


class WebCrawler:
    SKIP_EXTENSIONS = (
        '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg',
        '.css', '.js', '.ico', '.xml', '.txt', '.zip', '.rar',
        '.mp4', '.mp3', '.woff', '.woff2', '.ttf', '.eot', '.otf',
        '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'
    )
    SKIP_PATTERNS = ('#', 'mailto:', 'tel:', 'javascript:', 'whatsapp:', 'data:')

    def __init__(self, base_url, max_pages=100, delay=0.3):
        self.base_url = base_url.rstrip('/')
        parsed = urlparse(base_url)
        self.domain = parsed.netloc
        self.scheme = parsed.scheme
        self.max_pages = max_pages
        self.delay = delay
        self.visited = set()
        self.queue = deque([base_url])
        self.sitemap_urls = []

        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ar;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

        self.robots_content = self._fetch_robots_txt()
        self.disallowed_paths = self._parse_robots()
        self._load_sitemap()

        # Seed queue from sitemap
        for surl in self.sitemap_urls:
            if surl not in self.visited and self._is_same_domain(surl):
                self.queue.append(surl)

    # ── robots.txt ────────────────────────────────────────────────
    def _fetch_robots_txt(self):
        try:
            r = requests.get(f"{self.base_url}/robots.txt", headers=self.headers, timeout=8)
            return r.text if r.status_code == 200 else None
        except Exception:
            return None

    def _parse_robots(self):
        disallowed = []
        if not self.robots_content:
            return disallowed
        current_agent = None
        for line in self.robots_content.splitlines():
            line = line.strip()
            if line.lower().startswith('user-agent:'):
                agent = line.split(':', 1)[1].strip()
                current_agent = agent
            elif line.lower().startswith('disallow:') and current_agent in ('*', 'Googlebot'):
                path = line.split(':', 1)[1].strip()
                if path:
                    disallowed.append(path)
        return disallowed

    # ── Sitemap ───────────────────────────────────────────────────
    def _load_sitemap(self):
        candidates = [
            f"{self.base_url}/sitemap.xml",
            f"{self.base_url}/sitemap_index.xml",
            f"{self.base_url}/wp-sitemap.xml",
            f"{self.base_url}/post-sitemap.xml",
            f"{self.base_url}/page-sitemap.xml",
        ]
        if self.robots_content:
            for line in self.robots_content.splitlines():
                if line.lower().startswith('sitemap:'):
                    url = line.split(':', 1)[1].strip()
                    candidates.insert(0, url)

        for sm_url in candidates:
            urls = self._parse_sitemap(sm_url)
            if urls:
                self.sitemap_urls = urls
                break

    def _parse_sitemap(self, url, depth=0):
        if depth > 3:
            return []
        urls = []
        try:
            r = requests.get(url, headers=self.headers, timeout=10)
            if r.status_code != 200:
                return []
            # Try xml parser, fall back to lxml
            try:
                soup = BeautifulSoup(r.content, 'lxml-xml')
            except Exception:
                soup = BeautifulSoup(r.content, 'html.parser')

            # Sitemap index — recurse into sub-sitemaps
            for sitemap_tag in soup.find_all('sitemap'):
                loc = sitemap_tag.find('loc')
                if loc:
                    urls.extend(self._parse_sitemap(loc.get_text(strip=True), depth + 1))

            # Regular sitemap
            for url_tag in soup.find_all('url'):
                loc = url_tag.find('loc')
                if loc:
                    u = loc.get_text(strip=True)
                    if self._is_same_domain(u) and u not in urls:
                        urls.append(u)
        except Exception:
            pass
        return urls

    # ── Helpers ───────────────────────────────────────────────────
    def _is_same_domain(self, url):
        try:
            return urlparse(url).netloc == self.domain
        except Exception:
            return False

    def _is_valid_url(self, url):
        try:
            parsed = urlparse(url)
            if parsed.netloc != self.domain:
                return False
            if parsed.scheme not in ('http', 'https'):
                return False
            path_lower = parsed.path.lower()
            if any(path_lower.endswith(ext) for ext in self.SKIP_EXTENSIONS):
                return False
            if any(p in url for p in self.SKIP_PATTERNS):
                return False
            return True
        except Exception:
            return False

    def _is_blocked(self, url):
        path = urlparse(url).path
        for dis in self.disallowed_paths:
            if path.startswith(dis):
                return True
        return False

    def _normalise(self, url):
        """Remove fragment and trailing slash."""
        url = url.split('#')[0]
        url = url.rstrip('/')
        return url

    # ── Main crawl generator ──────────────────────────────────────
    def crawl(self):
        count = 0
        session = requests.Session()
        session.headers.update(self.headers)

        while self.queue and count < self.max_pages:
            raw_url = self.queue.popleft()
            url = self._normalise(raw_url)

            if url in self.visited:
                continue
            if not self._is_valid_url(url):
                continue
            if self._is_blocked(url):
                continue

            self.visited.add(url)

            try:
                resp = session.get(url, timeout=15, allow_redirects=True)
                content_type = resp.headers.get('content-type', '')
                if 'text/html' not in content_type:
                    continue

                soup = BeautifulSoup(resp.content, 'html.parser')

                # Discover new links
                for link in soup.find_all('a', href=True):
                    candidate = self._normalise(urljoin(url, link['href']))
                    if candidate not in self.visited and self._is_valid_url(candidate):
                        self.queue.append(candidate)

                yield {
                    'url': url,
                    'final_url': resp.url,
                    'html': resp.text,
                    'soup': soup,
                    'status_code': resp.status_code,
                    'content_length': len(resp.content),
                    'response_headers': dict(resp.headers),
                    'has_robots_txt': self.robots_content is not None,
                    'has_sitemap': len(self.sitemap_urls) > 0,
                    'sitemap_count': len(self.sitemap_urls),
                    'error': None,
                }
                count += 1
                time.sleep(self.delay)

            except Exception as exc:
                yield {
                    'url': url,
                    'final_url': url,
                    'html': '',
                    'soup': None,
                    'status_code': 0,
                    'content_length': 0,
                    'response_headers': {},
                    'has_robots_txt': self.robots_content is not None,
                    'has_sitemap': len(self.sitemap_urls) > 0,
                    'sitemap_count': len(self.sitemap_urls),
                    'error': str(exc),
                }
                count += 1
