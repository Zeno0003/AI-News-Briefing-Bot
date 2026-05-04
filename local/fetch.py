"""
本地网页抓取模块
"""
import re
import logging

logger = logging.getLogger(__name__)


class FetchResult:
    def __init__(self, status_code=0, title="", content=None):
        self.status_code = status_code
        self.title = title
        self.content = content or []


class TextPart:
    def __init__(self, text="", type="text"):
        self.text = text
        self.type = type


class FetchClient:
    """本地网页抓取客户端"""
    
    def __init__(self, ctx=None):
        self.ctx = ctx
    
    def fetch(self, url, **kwargs):
        """抓取网页内容"""
        import requests
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        
        try:
            resp = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
            
            if resp.status_code != 200:
                return FetchResult(
                    status_code=-1,
                    title="",
                    content=[]
                )
            
            html = resp.text
            
            title = _extract_title(html)
            text = _extract_text(html)
            
            if not text:
                return FetchResult(status_code=-1, title=title, content=[])
            
            return FetchResult(
                status_code=0,
                title=title,
                content=[TextPart(text=text, type="text")]
            )
            
        except Exception as e:
            logger.warning(f"抓取 {url} 失败: {e}")
            return FetchResult(status_code=-1, title="", content=[])


def _extract_title(html):
    """提取页面标题"""
    match = re.search(r'<title[^>]*>(.*?)</title>', html, re.DOTALL | re.IGNORECASE)
    if match:
        title = re.sub(r'<[^>]+>', '', match.group(1)).strip()
        return title[:200]
    return ""


def _extract_text(html):
    """从HTML提取纯文本"""
    body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
    if not body_match:
        body_match = re.search(r'(.*)', html, re.DOTALL)
    
    content = body_match.group(1) if body_match else html
    
    content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<nav[^>]*>.*?</nav>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<footer[^>]*>.*?</footer>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<header[^>]*>.*?</header>', '', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<code[^>]*>.*?</code>', ' ', content, flags=re.DOTALL | re.IGNORECASE)
    content = re.sub(r'<pre[^>]*>.*?</pre>', ' ', content, flags=re.DOTALL | re.IGNORECASE)
    
    content = re.sub(r'<br\s*/?>', '\n', content, flags=re.IGNORECASE)
    content = re.sub(r'</p>', '\n', content, flags=re.IGNORECASE)
    content = re.sub(r'</div>', '\n', content, flags=re.IGNORECASE)
    content = re.sub(r'</li>', '\n', content, flags=re.IGNORECASE)
    content = re.sub(r'</h\d>', '\n', content, flags=re.IGNORECASE)
    
    content = re.sub(r'<[^>]+>', ' ', content)
    content = re.sub(r'&nbsp;', ' ', content)
    content = re.sub(r'&amp;', '&', content)
    content = re.sub(r'&lt;', '<', content)
    content = re.sub(r'&gt;', '>', content)
    content = re.sub(r'&#?\w+;', ' ', content)
    
    content = re.sub(r'\n\s*\n', '\n', content)
    content = re.sub(r'[ \t]+', ' ', content)
    lines = [line.strip() for line in content.split('\n') if line.strip()]
    
    return '\n'.join(lines)
