"""作品リンクから OGP 画像 URL を生成。Python 3、追加ライブラリ不要。"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlsplit
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'ogp-data.js'
PREFIX = 'window.OGP_IMAGES = '
class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.active = False; self.link = None; self.urls = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'section': self.active = a.get('id') in {'game','development','collaboration','r18'}
        if self.active and tag == 'a' and {'media','thumb'} <= set(a.get('class','').split()):
            self.link = [a.get('href',''), False]
        if tag == 'img' and self.link is not None: self.link[1] = True
    def handle_endtag(self, tag):
        if tag == 'a' and self.link is not None:
            url, explicit = self.link
            if not explicit and valid(url) and urlsplit(url).hostname != 'example.com': self.urls.add(url)
            self.link = None
        if tag == 'section': self.active = False
class Meta(HTMLParser):
    def __init__(self): super().__init__(); self.values = {}
    def handle_starttag(self, tag, attrs):
        if tag == 'meta':
            a = dict(attrs); key = a.get('property') or a.get('name')
            if key and a.get('content'): self.values.setdefault(key.lower(), a['content'])
def valid(url):
    try: return urlsplit(url).scheme in ('https','http') and bool(urlsplit(url).hostname)
    except ValueError: return False

def main():
    links = Links(); links.feed((ROOT/'index.html').read_text(encoding='utf-8'))
    try: old = json.loads(OUT.read_text(encoding='utf-8').removeprefix(PREFIX).strip().rstrip(';'))
    except (OSError, ValueError): old = {}
    result = {}
    for url in sorted(links.urls):
        try:
            with urlopen(Request(url, headers={'User-Agent':'ZalthorPortfolioPreview/1.0'}), timeout=15) as r:
                parser = Meta(); parser.feed(r.read(2_000_000).decode(r.headers.get_content_charset() or 'utf-8', errors='replace'))
                for key in ('og:image:secure_url','og:image','twitter:image','twitter:image:src'):
                    if parser.values.get(key):
                        image = urljoin(r.geturl(), parser.values[key]);
                        if valid(image): result[url] = image; break
        except Exception as e:
            print(f'取得失敗: {url}: {e}')
            if url in old: result[url] = old[url]
    OUT.write_text(PREFIX + json.dumps(result, ensure_ascii=True, indent=2) + ';\n', encoding='utf-8')
    print(f'{len(result)}/{len(links.urls)} 件の画像URLを保存')
if __name__ == '__main__': main()
