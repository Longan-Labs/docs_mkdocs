"""Check the web build after multilingual.py. No network access required."""
from collections import Counter
import gzip
import json
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup
from multilingual import LANGS, ROOT, prefix, messages

SITE = ROOT / "build/international"
BASE = "https://docs.longan-labs.cc/"


def locations(path):
    xml = path.read_bytes()
    assert gzip.decompress(path.with_suffix(".xml.gz").read_bytes()) == xml
    urls = [el.text for el in ET.fromstring(xml).findall("{*}url/{*}loc")]
    assert len(urls) == len(set(urls))
    return set(urls)


def check():
    urls = locations(SITE / "sitemap.xml")
    assert f"Sitemap: {BASE}sitemap.xml" in (SITE / "robots.txt").read_text("utf8")
    assert all(u.startswith(BASE) and u.endswith("/") for u in urls)
    titles, descriptions, stats = Counter(), Counter(), Counter()
    for lang in LANGS:
        folder = SITE / prefix(lang)
        home = BASE + prefix(lang)
        index = (folder / "index.html").read_text("utf8")
        if lang != "en":
            assert locations(folder / "sitemap.xml") == {u for u in urls if u.startswith(home)}
        ui = messages(lang)
        entries = json.loads((folder / "search/search_index.json").read_text("utf8"))["docs"]
        assert any(item["location"] == "1030011/" and "Serial CAN Lite" in item["title"] for item in entries)
        assert all(urljoin(home, item["location"].split("#")[0]) in urls for item in entries)
        for path in [folder / "index.html", *folder.glob("*/index.html")]:
            url = BASE + path.relative_to(SITE).as_posix().removesuffix("index.html")
            if url not in urls or (lang == "en" and path.parent.name in LANGS):
                continue
            html = path.read_text("utf8")
            head = BeautifulSoup(html.split("</head>")[0], "html.parser")
            assert len(head.select("title")) == len(head.select("meta[name=description]")) == 1
            title = head.title.text.strip()
            desc = head.select_one("meta[name=description]")["content"]
            titles[title] += 1
            descriptions[desc] += 1
            assert title and desc and not head.select("meta[name=robots]")
            assert head.select_one("link[rel=canonical]")["href"] == url
            assert head.select_one('meta[property="og:url"]')["content"] == url
            assert head.select_one('meta[property="og:description"]')["content"] == desc
            assert head.select_one('meta[name="twitter:description"]')["content"] == desc
            assert len(re.findall(r"<h1\b", html)) == 1, url
            info = json.loads(head.select_one('script[type="application/ld+json"]').string)
            assert info["url"] == url and info["description"] == desc
            assert info["inLanguage"] == ("zh-Hans" if lang == "zh" else lang)
            stats[info["@type"]] += 1
            if "image" in info:
                image = info["image"]
                assert image.startswith("https://") and " " not in image
                assert head.select_one('meta[property="og:image"]')["content"] == image
                if image.startswith(BASE):
                    assert (SITE / image.removeprefix(BASE)).is_file(), image
            if info["@type"] == "TechArticle":
                crumbs = info["mainEntityOfPage"]["breadcrumb"]["itemListElement"]
                nav = BeautifulSoup(html.split('<nav class="ll-crumbs"', 1)[1].split("</nav>")[0], "html.parser")
                assert crumbs[-1]["item"] == url and crumbs[0]["item"] == home
                assert [urljoin(url, a["href"]) for a in nav.select("a")] == [c["item"] for c in crumbs[:-1]]
                for crumb in crumbs[:-1]:
                    anchor = urlsplit(crumb["item"]).fragment
                    assert not anchor or f'id="{anchor}"' in index
                if path.parent.name.isdigit():
                    assert path.parent.name in title and info["about"]["identifier"] == path.parent.name
                assert ("ll-discontinued" in html) == (ui["Discontinued"] in desc), url
                stats["notices"] += int("ll-discontinued" in html)
    for path in SITE.rglob("*.html"):
        if path.name not in ("index.html", "404.html"):
            continue
        if BASE + path.relative_to(SITE).as_posix().removesuffix("index.html") not in urls:
            assert 'content="noindex,follow"' in path.read_text("utf8"), path
            stats["excluded"] += 1
    assert len(titles) == len(descriptions) == len(urls) == 378, (titles.most_common(1), descriptions.most_common(1))
    assert stats["TechArticle"] == 364 and stats["notices"] == 39 * len(LANGS)
    print(len(urls), "unique titles and descriptions", dict(stats))


if __name__ == "__main__":
    check()
