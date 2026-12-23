"""Run after multilingual.py. Pass --browser for Playwright smoke tests."""
from pathlib import Path
from collections import Counter
from urllib.parse import urljoin
import json
import re
import sys
from bs4 import BeautifulSoup
from multilingual import LANGS, ROOT, prefix, messages

site = ROOT / 'build/international'


def check():
    def read(path):
        return BeautifulSoup(path.read_text("utf8"), "html.parser")

    locations = re.findall(r"<loc>(.*?)</loc>", (site / "sitemap.xml").read_text())
    assert len(locations) == len(set(locations))
    catalog = read(ROOT / 'can-products.md')
    offers = {row.small.text: row.select_one('td:last-child').text
              for row in catalog.select('.ll-can tbody tr')}
    assert len(offers) == len(catalog.select('.ll-can tbody tr')) > 0
    assert all(re.fullmatch(r'\$[0-9]+\.[0-9]{2}', price) for price in offers.values())
    can_guides = {p.stem for p in (ROOT / 'docs').glob('*.md')
                  if '--8<-- "can-products.md"' in p.read_text('utf8')}
    assert can_guides and set(offers) <= can_guides
    count = 0
    for code in LANGS:
        folder = site / prefix(code)
        ui = messages(code)
        home = read(folder / 'index.html')
        assert len(home.select('#ll-list li')) == 51
        assert len(home.select('#ll-list .ll-status')) == 17
        elite = home.select_one('#ll-list a[href="1030022/"]')
        assert "CANBed Elite" in elite.text and not elite.select_one(".ll-status"), code
        assert home.select_one("h1").text == ui["Longan Labs documentation"]
        index = json.loads((folder / 'search/search_index.json').read_text('utf8'))
        assert any(ui['Introduction'] in entry['title'] for entry in index['docs'])
        assert all((folder / entry['location'].split('#')[0] / 'index.html').exists() for entry in index['docs'])
        discontinued = 0
        for page in [Path('index.html'), *(Path(a['href'])/'index.html' for a in home.select('#ll-list a')),
                     Path('1030011/index.html'), Path('license/index.html')]:
            doc = read(folder / page)
            here = doc.select_one('[rel=canonical]')['href']
            assert here in locations and doc.html["lang"] == code, (here, doc.html['lang'])
            assert len(doc.select('link[hreflang]')) == 8
            links = doc.select(".ll-languages a")
            assert len(links) == 7
            for link in links:
                dest = urljoin(here, link["href"])
                assert dest in locations and dest == doc.select_one(f'link[hreflang="{link["lang"]}"]')["href"]
                assert dest.endswith('/' + prefix(link['data-lang-link']) + str(page.parent).replace('.', '') + ('/' if page.parent != Path('.') else ''))
            notice = doc.select_one('.ll-discontinued')
            if page.parent.name in can_guides:
                assert len(doc.select('#can-bus-products-list-of-longan-labs')) == 1, here
                rows = doc.select('.ll-can tbody tr')
                assert len(rows) == len(offers) and {r.small.text for r in rows} == set(offers), here
                for row in rows:
                    sku = row.small.text
                    assert row.a['href'] == f'https://longan-labs.cc/{prefix(code)}products/{sku}', here
                    assert row.select_one('td:last-child').text == offers[sku], here
                assert not (notice and page.parent.name in offers), here
            if page.parent.name == "1030022":
                shop = f"https://longan-labs.cc/{prefix(code)}products/1030022"
                assert not notice and doc.select_one(f'nav.ll-shortcuts a[href="{shop}"]'), code
                assert any(entry["location"] == "1030022/" and "CANBed Elite" in entry["title"]
                           for entry in index["docs"]), code
            if notice:
                discontinued += 1
                assert notice.select_one('.admonition-title').text == ui['Discontinued']
                assert '100' in notice.text and notice.select_one('a[href="mailto:info@longan-labs.cc"]')
            if code != "en" and page.parent != Path("."):
                # Some legacy pages contain a self-closing viewer div followed by
                # an extra closing tag. Parse the complete article fragment.
                def article(path):
                    source = path.read_text("utf8").split("<article ", 1)[1]
                    return BeautifulSoup(source.split(">", 1)[1].split("</article>", 1)[0], "html.parser")
                def fingerprint(article):
                    return ([s.text for s in article.select('pre, code, kbd')],
                            [n['id'] for n in article.select('[id]')],
                            [img['src'] for img in article.select('img[src]')],
                            [re.sub('longan-labs.cc/[a-z]{2}/products/', 'longan-labs.cc/products/', a['href'])
                             for a in article.select('a[href]:not([data-lang-link])')])
                for i, (old,new) in enumerate(zip(fingerprint(article(site / page)), fingerprint(article(folder / page)))):
                    assert old == new, (code, page, i, list((Counter(old)-Counter(new)).keys())[:1])
            count += 1
        assert discontinued == 39, (code, discontinued)
        print(code, 'OK', flush=True)
    print(count, 'pages checked,', len(locations), 'URLs in sitemap')


def browser():
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    from playwright.sync_api import sync_playwright
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):
            super().__init__(*a, directory=str(site), **kw)
        def log_message(self,*a): pass
        def copyfile(self,*a):
            try:
                super().copyfile(*a)
            except ConnectionError:
                pass  # a language redirect can cancel in-flight downloads
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True)
        for code in LANGS:
            width=1440 if code=='en' else 320
            p=b.new_page(viewport=dict(width=width,height=850),locale='zh-CN' if code=='zh' else code)
            p.set_default_timeout(5000)
            p.route('https://**/*', lambda r: r.abort())
            p.on('pageerror',lambda err: print('JS error:',err))
            p.goto(url,wait_until='commit')
            p.wait_for_url(url+prefix(code))
            p.wait_for_selector('#ll-query')
            assert p.locator('#ll-list li:visible').count()==51
            for term,n in [('CANBed',7),('Elite',1),('1030022',1),('1030018',1),('xyzxyz',0),('',51)]:
                p.fill('#ll-query',term)
                assert p.locator('#ll-list li:visible').count()==n, (code,term)
            assert p.evaluate('document.documentElement.scrollWidth')<=width,code
            if code == 'zh':
                p.fill('#ll-query','传感器')
                assert p.locator('#ll-list li:visible').count() >= 5
                p.fill('#ll-query','')
            p.locator('label[for="__search"]:visible').first.click() if width < 960 else p.locator('[data-md-component="search-query"]').click()
            search = p.locator('[data-md-component="search-query"]')
            p.wait_for_load_state("domcontentloaded")
            search.fill("Elite")
            p.wait_for_selector('.md-search-result__link[href*="1030022"]', timeout=25000)
            p.keyboard.press("Escape")
            p.locator('.ll-board div a').nth(1).click()
            path='1030018/#pin-out'
            p.wait_for_url(url+prefix(code)+path)
            p.locator('.ll-languages summary').click()
            assert p.evaluate('document.documentElement.scrollWidth')<=width,code
            other='ja' if code!='ja' else 'en'
            p.locator(f'.ll-languages a[data-lang-link="{other}"]').click()
            p.wait_for_url(url+prefix(other)+path)
            p.goto(url+'1030008/?from=test#reference', wait_until='commit')
            p.wait_for_url(url+prefix(other)+'1030008/?from=test#reference')
            p.close()
            print('browser',code,'OK',flush=True)
        b.close()
    server.shutdown()


if __name__ == '__main__':
    browser() if '--browser' in sys.argv else check()
