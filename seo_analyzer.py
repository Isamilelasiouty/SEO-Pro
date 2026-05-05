import requests
import re
import string
from collections import Counter
from urllib.parse import urljoin, urlparse

# ── Stop words (EN + AR) ──────────────────────────────────────────────────────
_EN_STOP = {
    'the','a','an','and','or','but','in','on','at','to','for','of','with','by',
    'from','is','are','was','were','be','been','have','has','had','do','does',
    'did','will','would','could','should','may','might','this','that','these',
    'those','it','its','i','we','you','he','she','they','my','our','your','his',
    'her','their','as','if','then','so','not','no','up','out','more','also',
    'can','into','about','what','which','who','when','where','how','all','each',
    'over','after','before','between','both','just','other','than','only','new',
    'very','even','back','any','there','our','us','am','get','go','see','like',
}
_AR_STOP = {
    'في','من','إلى','على','عن','مع','هذا','هذه','ذلك','التي','الذي','كان',
    'كانت','أن','لا','ما','هو','هي','لم','قد','وهو','وهي','وقد','وكان',
    'إن','حتى','بعد','قبل','أو','وهذا','ومن','وفي','وعلى','كل','لكن',
    'إلى','إذا','ثم','له','لها','لهم','بين','عند','عندما','هذا','بها',
    'منه','منها','منهم','به','بهم','نحن','أنا','أنت','هم','هن','الذين',
}
STOPWORDS = _EN_STOP | _AR_STOP


class SEOAnalyzer:
    GOOGLEBOT_UA = (
        'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'
    )

    def analyze(self, page_data: dict, check_images=True, check_googlebot=True) -> dict:
        url = page_data.get('url', '')
        soup = page_data.get('soup')
        html = page_data.get('html', '')

        base = {
            'url': url,
            'status_code': page_data.get('status_code', 0),
            'has_robots_txt': page_data.get('has_robots_txt', False),
            'has_sitemap': page_data.get('has_sitemap', False),
            'sitemap_count': page_data.get('sitemap_count', 0),
            'is_wordpress': self._is_wordpress(html),
            'critical_issues': 0,
            'error': page_data.get('error'),
        }

        if not soup or not html:
            base['seo_score'] = 0
            return base

        # ── Title ─────────────────────────────────────────────────
        title_tag = soup.find('title')
        title = title_tag.get_text(strip=True) if title_tag else ''
        base['title'] = title
        base['title_length'] = len(title)
        base['has_title'] = bool(title)

        # ── Meta description ──────────────────────────────────────
        meta_desc_tag = (
            soup.find('meta', attrs={'name': 'description'}) or
            soup.find('meta', attrs={'name': 'Description'})
        )
        meta_desc = meta_desc_tag.get('content', '').strip() if meta_desc_tag else ''
        base['meta_description'] = meta_desc
        base['meta_desc_length'] = len(meta_desc)
        base['has_meta_desc'] = bool(meta_desc)

        # ── Headings ──────────────────────────────────────────────
        h1s = soup.find_all('h1')
        h2s = soup.find_all('h2')
        h3s = soup.find_all('h3')
        base['has_h1'] = bool(h1s)
        base['h1_count'] = len(h1s)
        base['h1_text'] = h1s[0].get_text(strip=True)[:120] if h1s else ''
        base['h2_count'] = len(h2s)
        base['h3_count'] = len(h3s)

        # ── Canonical ─────────────────────────────────────────────
        canon = soup.find('link', attrs={'rel': 'canonical'})
        base['has_canonical'] = bool(canon)
        base['canonical_url'] = canon.get('href', '') if canon else ''

        # ── Open Graph ────────────────────────────────────────────
        base['has_og'] = bool(soup.find('meta', attrs={'property': re.compile(r'^og:')}))
        base['has_og_image'] = bool(soup.find('meta', attrs={'property': 'og:image'}))

        # ── Twitter Card ─────────────────────────────────────────
        base['has_twitter_card'] = bool(soup.find('meta', attrs={'name': re.compile(r'^twitter:')}))

        # ── Schema markup ─────────────────────────────────────────
        base['has_schema'] = bool(soup.find('script', attrs={'type': 'application/ld+json'}))

        # ── Robots meta ───────────────────────────────────────────
        robots_meta = soup.find('meta', attrs={'name': re.compile(r'^robots$', re.I)})
        robots_content = robots_meta.get('content', '').lower() if robots_meta else ''
        base['robots_meta'] = robots_content
        base['is_noindex'] = 'noindex' in robots_content
        base['is_nofollow'] = 'nofollow' in robots_content

        # ── Viewport / mobile ─────────────────────────────────────
        base['has_viewport'] = bool(soup.find('meta', attrs={'name': re.compile(r'^viewport$', re.I)}))

        # ── Hreflang ──────────────────────────────────────────────
        base['has_hreflang'] = bool(soup.find('link', attrs={'rel': 'alternate', 'hreflang': True}))

        # ── Content ───────────────────────────────────────────────
        body = soup.find('body')
        if body:
            for tag in body.find_all(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                tag.decompose()
            raw_text = body.get_text(separator=' ', strip=True)
        else:
            raw_text = ''

        words = [
            w.strip(string.punctuation + '،؟')
            for w in raw_text.split()
            if len(w) > 2
        ]
        clean_words = [w.lower() for w in words if w.lower() not in STOPWORDS]
        base['word_count'] = len(clean_words)
        base['keywords'] = dict(Counter(clean_words).most_common(30))

        # ── Links ─────────────────────────────────────────────────
        base_domain = urlparse(url).netloc
        int_links, ext_links = 0, 0
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href.startswith(('http://', 'https://')):
                if urlparse(href).netloc == base_domain:
                    int_links += 1
                else:
                    ext_links += 1
            elif not href.startswith(('mailto:', 'tel:', '#', 'javascript:')):
                int_links += 1
        base['internal_links'] = int_links
        base['external_links'] = ext_links

        # ── Images ───────────────────────────────────────────────
        if check_images:
            imgs = self._analyze_images(soup, url, check_googlebot)
        else:
            imgs = self._analyze_images(soup, url, False)
        base['images'] = imgs
        base['images_count'] = len(imgs)
        base['images_missing_alt'] = sum(1 for i in imgs if not i.get('has_alt'))
        base['images_googlebot_blocked'] = sum(1 for i in imgs if i.get('googlebot_blocked'))
        base['images_lazy_loaded'] = sum(1 for i in imgs if i.get('has_lazy_load'))

        # ── WordPress extras ──────────────────────────────────────
        if base['is_wordpress']:
            base['wp_version'] = self._wp_version(html)

        # ── Score & critical count ────────────────────────────────
        base['seo_score'] = self._score(base)
        crit = 0
        if not base['has_title']:        crit += 1
        if not base['has_meta_desc']:    crit += 1
        if not base['has_h1']:           crit += 1
        if base['is_noindex']:           crit += 1
        if base['images_missing_alt'] > 3: crit += 1
        if base['status_code'] not in (200, 0): crit += 1
        base['critical_issues'] = crit

        return base

    # ── Private helpers ───────────────────────────────────────────

    def _analyze_images(self, soup, page_url, check_googlebot):
        results = []
        seen = set()
        for img in soup.find_all('img'):
            src = (
                img.get('src') or img.get('data-src') or
                img.get('data-lazy-src') or img.get('data-original') or ''
            )
            if not src or src.startswith('data:'):
                continue
            full_src = urljoin(page_url, src)
            if full_src in seen:
                continue
            seen.add(full_src)

            alt = img.get('alt', None)
            entry = {
                'src': full_src,
                'alt': alt,
                'has_alt': alt is not None and alt.strip() != '',
                'has_lazy_load': bool(
                    img.get('loading') == 'lazy' or
                    img.get('data-src') or img.get('data-lazy-src') or
                    img.get('data-original')
                ),
                'is_webp': full_src.lower().split('?')[0].endswith('.webp'),
                'googlebot_blocked': False,
                'status_code': 'N/A',
                'page_url': page_url,
            }

            if check_googlebot and full_src.startswith(('http://', 'https://')):
                try:
                    r = requests.head(
                        full_src,
                        headers={'User-Agent': self.GOOGLEBOT_UA},
                        timeout=5,
                        allow_redirects=True
                    )
                    entry['status_code'] = r.status_code
                    entry['googlebot_blocked'] = r.status_code in (401, 403)
                except Exception:
                    entry['googlebot_blocked'] = True
                    entry['status_code'] = 'Error'

            results.append(entry)
        return results

    def _is_wordpress(self, html):
        if not html:
            return False
        signals = ('wp-content', 'wp-includes', 'wp-json', 'wp-embed', 'wordpress')
        html_lower = html.lower()
        return sum(1 for s in signals if s in html_lower) >= 2

    def _wp_version(self, html):
        m = re.search(r'WordPress ([0-9.]+)', html)
        return m.group(1) if m else 'Unknown'

    def _score(self, d):
        score = 100

        # Title (20 pts)
        tl = d.get('title_length', 0)
        if not d.get('has_title'):       score -= 20
        elif tl < 30:                    score -= 10
        elif tl > 70:                    score -= 5
        elif not (50 <= tl <= 60):       score -= 3

        # Meta desc (15 pts)
        ml = d.get('meta_desc_length', 0)
        if not d.get('has_meta_desc'):   score -= 15
        elif ml < 80:                    score -= 7
        elif ml > 170:                   score -= 3

        # H1 (10 pts)
        if not d.get('has_h1'):          score -= 10
        elif d.get('h1_count', 0) > 1:  score -= 3

        # Canonical (5 pts)
        if not d.get('has_canonical'):   score -= 5

        # OG tags (5 pts)
        if not d.get('has_og'):          score -= 5

        # Schema (5 pts)
        if not d.get('has_schema'):      score -= 5

        # Viewport (5 pts)
        if not d.get('has_viewport'):    score -= 5

        # Content length (10 pts)
        wc = d.get('word_count', 0)
        if wc < 100:                     score -= 10
        elif wc < 300:                   score -= 5

        # Images alt (10 pts)
        total_imgs = d.get('images_count', 0)
        if total_imgs > 0:
            ratio = d.get('images_missing_alt', 0) / total_imgs
            score -= int(ratio * 10)

        # Noindex hard penalty
        if d.get('is_noindex'):          score -= 25

        return max(0, min(100, score))
