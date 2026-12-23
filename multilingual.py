"""Build the seven editions together. Run from the MkDocs repository root."""
import argparse
import gzip
import json
import posixpath
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup, NavigableString
from mkdocs.commands.build import build
from mkdocs.config import load_config
from mkdocs.plugins import BasePlugin
from mkdocs.structure.files import InclusionLevel
from phrases import blocks, arrange
from guide_seo import GuideSEO

LANGS = dict(en="English", zh="简体中文", fr="Français", de="Deutsch",
             es="Español", it="Italiano", ja="日本語")
ROOT = Path(__file__).resolve().parent
I18N = ROOT / "i18n"
EXTRA_GUIDES = {"1030011.md"}
SKIP = ("script", "style", "pre", "code", "kbd", "samp", "svg", "math", "button")


def messages(lang):
    result = {}
    for line in (I18N / "common.txt").read_text("utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        row = line.split("|")
        if len(row) != len(LANGS) or row[0] in result:
            raise ValueError(line)
        result[row[0]] = row[list(LANGS).index(lang)]
    return result


def prefix(lang):
    return "" if lang == "en" else lang + "/"


class Edition(BasePlugin):
    def __init__(self, lang, base):
        self.lang = lang
        self.base = base
        self.ui = messages(lang)
        self.seo = GuideSEO(lang, LANGS, self.ui)
        self.text = {}
        self.phrases = {}
        if lang != "en":
            self.text = json.loads((I18N / f"{lang}.json").read_text("utf8"))
            self.phrases = self.text.pop("@paragraphs", {})
            # Common terms take precedence over the automatic first draft.
            self.common = {key.casefold(): val for key, val in self.ui.items()}
        self.guides = set(EXTRA_GUIDES)

    def tr(self, key):
        return self.common.get(key.casefold(), self.text.get(key, key))

    def on_config(self, config):
        config.extra["alternate"] = True  # our per-page alternate.html supplies the links
        config.extra["ui"] = self.ui
        config.extra["edition"] = self.lang
        for section in config.nav:
            for entries in section.values():
                if isinstance(entries, str):
                    self.guides.add(entries)
                else:
                    self.guides.update(next(iter(item.values())) for item in entries)
        if {Path(guide).stem for guide in self.guides} != set(self.seo.copy):
            raise ValueError("Check guide coverage in i18n/seo.txt")
        if self.lang != "en":
            config.site_description = self.ui["Find pinouts, setup instructions and example code for your hardware."]

    def on_files(self, files, **kwargs):
        if self.lang != "en":
            for file in files.documentation_pages():
                if file.src_uri not in self.guides:
                    file.inclusion = InclusionLevel.EXCLUDED

    def on_nav(self, nav, **kwargs):
        for item in nav:
            if item.is_section:
                item.slug = item.title.lower().replace(" ", "-")
                item.cards = item.title == "Cards"
                item.title = self.ui.get(item.title, item.title)
        for page in nav.pages:
            page.model = page.title
            page.title = self.ui.get(page.title, page.title)

    def on_page_content(self, html, *, page, **kwargs):
        if page.file.src_uri not in self.guides:
            page.meta["search"] = {"exclude": True}
            return html
        if page.file.src_uri == "1030011.md":
            page.title = self.seo.name(page)
        if self.lang == "en" or page.file.src_uri == "license.md":
            return html
        doc = BeautifulSoup(html, "html.parser")
        if page.is_homepage:
            page.meta["title"] = self.ui["Longan Labs documentation"]
            for paragraph, key in zip((p for p in doc.find_all("p") if p.get_text(strip=True)), ["For help", "Report a correction", "Built with", "Copyright", "Third-party content"], strict=True):
                # Insert the original links without parsing translated text as markup.
                links = paragraph.find_all("a")
                for link in links:
                    link.string = self.ui.get(link.text, link.text)
                paragraph.clear()
                for part in re.split(r"(\{\d\})", self.ui[key]):
                    paragraph.append(links[int(part[1])] if re.fullmatch(r"\{\d\}", part) else part)
        else:
            for link in doc.select('a[href^="https://longan-labs.cc/products/"]'):
                link["href"] = link["href"].replace(".cc/products/", f".cc/{self.lang}/products/")
            for nav in doc.select("nav.ll-shortcuts"):
                nav["aria-label"] = page.title + " · " + self.ui["Resources"]
            notice = doc.select_one(".ll-discontinued")
            if notice:
                message = notice.find_all("p")[-1]
                email = message.find("a")
                message.clear()
                before, after = self.ui["Batch quote"].split("{0}")
                message.append(before)
                message.append(email)
                message.append(after)
        # Capture English labels before translating links. Translate the sentence
        # surrounding each inline element as a whole, then reinsert the elements.
        grouped = [] if page.is_homepage else [
            (block, self.phrases[key], slots) for block, key, slots in blocks(doc)
            if key in self.phrases
        ]
        for node in list(doc.find_all(string=True)):
            if type(node) is not NavigableString or node.find_parent(SKIP):
                continue
            if page.is_homepage and not node.find_parent(["h2", "h3"]):
                continue
            key = node.strip()
            if key and (value := self.tr(key)) != key:
                node.replace_with(node.replace(key, value))
        for block, translation, slots in grouped:
            arrange(block, translation, slots)
        for link in doc.select("a.headerlink"):
            link["title"] = self.ui["Permanent link"]
        headings = {h["id"]: h.get_text().rstrip("¶").strip() for h in doc.select("h1[id],h2[id],h3[id],h4[id],h5[id],h6[id]")}

        def localize_toc(items):
            for item in items:
                item.title = headings.get(item.id, item.title)
                localize_toc(item.children)
        localize_toc(page.toc)
        return str(doc)

    def on_page_context(self, context, *, page, **kwargs):
        if page.file.src_uri not in self.guides:
            return
        current = prefix(self.lang) + page.url
        directory = posixpath.dirname(current)
        links = {}
        for code, name in LANGS.items():
            path = prefix(code) + page.url
            href = posixpath.relpath(path or ".", directory or ".")
            if not path or path.endswith("/"):
                href += "/"
            links[code] = dict(name=name, href=href, canonical=self.base + path,
                               tag="zh-Hans" if code == "zh" else code)
        context["editions"] = links
        if context["config"].use_directory_urls:
            context["seo"] = self.seo.context(page, links, self.base + prefix(self.lang),
                                               context["config"].site_name)


def combine_maps(output, canonical_urls):
    file = output / "sitemap.xml"
    tree = ET.parse(file)
    for code in list(LANGS)[1:]:
        tree.getroot().extend(ET.parse(output / code / "sitemap.xml").getroot())
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    def save(tree, path):
        # MkDocs otherwise advertises today's build date as the content date.
        for entry in list(tree.getroot()):
            if entry.findtext("{*}loc") not in canonical_urls:
                tree.getroot().remove(entry)
            else:
                for stamp in entry.findall("{*}lastmod"):
                    entry.remove(stamp)
        tree.write(path, encoding="utf-8", xml_declaration=True)
        path.with_suffix(".xml.gz").write_bytes(gzip.compress(path.read_bytes(), mtime=0))

    save(tree, file)
    for code in list(LANGS)[1:]:
        local = output / code / "sitemap.xml"
        save(ET.parse(local), local)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    output = ROOT / "build" / ("preview" if args.offline else "international")
    config_path = str(ROOT / ("offline.yml" if args.offline else "mkdocs.yml"))
    canonical_urls = set()
    for lang in LANGS:
        config = load_config(config_path, strict=True, site_dir=str(output / prefix(lang)))
        base = config.site_url
        config.site_url += prefix(lang)
        config.theme["language"] = lang
        # Match literal hardware names (e.g. Elite) in scripts that also use Latin terms.
        if lang in ("zh", "ja"):
            config.plugins["material/search"].config["pipeline"] = ["stopWordFilter"]
        config.plugins["edition"] = Edition(lang, base)
        config.plugins.on_startup(command="build", dirty=False)
        try:
            build(config)
            for slug in config.plugins["edition"].seo.copy:
                tail = "" if slug == "index" else slug + "/"
                canonical_urls.add(config.site_url + tail)
        finally:
            config.plugins.on_shutdown()
        print(lang, config.site_dir, flush=True)
    if not args.offline:
        combine_maps(output, canonical_urls)
        (output / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n", encoding="utf8"
        )


if __name__ == "__main__":
    main()
