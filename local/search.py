"""
本地搜索模块 - 多引擎回退（Bing优先，国内友好）
"""
import re
import logging
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

logger = logging.getLogger(__name__)


def _run_with_timeout(func, timeout):
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(func)
        try:
            return future.result(timeout=timeout)
        except FutureTimeout:
            future.cancel()
            return None
        except Exception:
            return None


class SearchResult:
    def __init__(self, title="", url="", snippet="", site_name="", summary=""):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.site_name = site_name
        self.summary = summary


class SearchClient:
    def __init__(self, ctx=None):
        self.ctx = ctx

    def web_search(self, query, count=3, need_summary=True):
        results = _search_response()
        results.web_items = []

        # Bing first (works in China)
        ok = _run_with_timeout(lambda: _try_bing(query, count, results), timeout=12)
        if ok:
            return results

        # DuckDuckGo as fallback (with hard timeout to prevent hang)
        ok = _run_with_timeout(lambda: _try_duckduckgo(query, count, results), timeout=8)
        if ok:
            return results

        return results


def _search_response():
    class Response:
        web_items = []
    return Response()


def _fix_url(url):
    """Fix protocol-relative URLs and DuckDuckGo redirect URLs"""
    if not url:
        return url
    if url.startswith("//"):
        url = "https:" + url
    if "duckduckgo.com/l/?uddg=" in url:
        m = re.search(r'uddg=([^&]+)', url)
        if m:
            decoded = urllib.parse.unquote(m.group(1))
            if decoded.startswith("http"):
                return decoded
    return url


def _extract_domain(url):
    m = re.search(r'https?://([^/]+)', url)
    return m.group(1) if m else ""


def _try_duckduckgo(query, count, results):
    """Use ddgs (renamed from duckduckgo_search) or fallback"""
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        with DDGS(timeout=10) as ddgs:
            items = list(ddgs.text(query, max_results=count))
            if items:
                for r in items:
                    url = _fix_url(r.get("href", ""))
                    results.web_items.append(SearchResult(
                        title=r.get("title", ""),
                        url=url,
                        snippet=r.get("body", ""),
                        site_name=_extract_domain(url),
                        summary="",
                    ))
                return True
    except ImportError:
        pass
    except Exception as e:
        logger.debug(f"DDGS failed: {e}")
    return False


def _try_bing(query, count, results):
    """Scrape Bing search results (works in China)"""
    try:
        import requests
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}&count={count}"
        resp = requests.get(url, headers=headers, timeout=15)

        link_pattern = re.compile(
            r'<li[^>]*class=["\'][^"\']*b_algo[^"\']*["\'][^>]*>.*?<a[^>]*href=["\']([^"\']+)["\']',
            re.DOTALL | re.IGNORECASE
        )
        title_pattern = re.compile(
            r'<a[^>]*href=["\'][^"\']+["\'][^>]*>(.*?)</a>',
            re.DOTALL
        )
        snippet_pattern = re.compile(
            r'<p[^>]*class=["\'][^"\']*b_lineclamp[^"\']*["\']|<div[^>]*class=["\'][^"\']*b_caption[^"\']*["\']',
            re.DOTALL
        )

        blocks = re.split(r'<li[^>]*class=["\'][^"\']*b_algo', resp.text)
        cnt = 0

        for block in blocks[1:]:
            if cnt >= count:
                break

            link_m = re.search(r'<a[^>]*href=["\']([^"\']+)["\']', block)
            title_m = re.search(r'<a[^>]*href=["\'][^"\']+["\'][^>]*>(.*?)</a>', block, re.DOTALL)
            snippet_m = re.search(r'<(?:p|div)[^>]*class=["\'][^"\']*b_(?:lineclamp|caption)[^"\']*["\'][^>]*>(.*?)</(?:p|div)>', block, re.DOTALL)

            if not link_m:
                continue

            raw_url = link_m.group(1)
            url = _fix_url(raw_url)

            title = re.sub(r'<[^>]+>', '', title_m.group(1)).strip() if title_m else ""
            snippet = re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip() if snippet_m else ""

            if url and (title or snippet):
                results.web_items.append(SearchResult(
                    title=title or query,
                    url=url,
                    snippet=snippet,
                    site_name=_extract_domain(url),
                    summary="",
                ))
                cnt += 1

        if cnt > 0:
            return True
    except Exception as e:
        logger.debug(f"Bing search failed: {e}")
    return False
