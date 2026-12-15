"""Search metadata for the public hardware guides, generated at build time."""
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup

# Keep translation order in sync with multilingual.LANGS.
LABELS = {
    "boot": ["CAN FD bootloader", "CAN FD 引导程序", "Chargeur de démarrage", "Bootloader einrichten", "Gestor de arranque", "Avvio con bootloader", "ブートローダー"],
    "dual": ["Dual CAN FD setup", "双路 CAN FD 配置", "Deux bus CAN FD", "Zwei CAN-FD-Busse", "Dos buses CAN FD", "Due bus CAN FD", "2 系統の CAN FD 設定"],
    "ir": ["IR remote codes", "红外遥控码", "Codes infrarouges", "IR-Tastencodes", "Códigos infrarrojos", "Codici a infrarossi", "赤外線リモコンコード"],
    "sound": ["Sound commands", "声音指令", "Commandes sonores", "Tonbefehle", "Comandos de sonido", "Comandi sonori", "音声コマンド"],
    "driver": ["Driver installation", "驱动安装", "Installation du pilote", "Treiberinstallation", "Instalar el controlador", "Installazione driver", "ドライバーの導入"],
    "web": ["W5500 web server", "W5500 网络服务器", "Serveur web W5500", "W5500-Webserver", "Servidor web W5500", "Server web W5500", "W5500 ウェブサーバー"],
    "lora": ["LoRaWAN setup", "LoRaWAN 配置", "Configuration LoRaWAN", "LoRaWAN einrichten", "Configurar LoRaWAN", "Configurazione LoRaWAN", "LoRaWAN の設定"],
    "AT": ["AT commands", "AT 指令", "Commandes AT", "AT-Befehle", "Comandos AT", "Comandi AT", "AT コマンド"],
    "registers": ["I2C registers", "I2C 寄存器", "Registres I2C", "I2C-Register", "Registros I2C", "Registri I2C", "I2C レジスター"],
    "setup": ["Arduino IDE setup", "Arduino IDE 配置", "Configuration Arduino IDE", "Arduino IDE einrichten", "Configuración de Arduino IDE", "Configurazione di Arduino IDE", "Arduino IDE の設定"],
    "termination": ["CAN termination", "CAN 终端电阻", "Terminaison CAN", "CAN-Abschluss", "Terminación CAN", "Terminazione CAN", "CAN 終端抵抗"],
    "monitor": ["Serial Monitor", "串口监视器", "Moniteur série", "Serieller Monitor", "Monitor serie", "Monitor seriale", "シリアルモニター"],
    "wiring": ["Connections", "接线示意", "Raccordement", "Anschlüsse", "Conexiones", "Collegamenti", "配線"],
}
IMAGE_LABELS = [
    (r"i2c-address", "I2C Address"),
    (r"(?:arduino|arduno)-ide|install-ide", "setup"),
    (r"pin-(?:map|out|defines)|pinout", "Pinout"),
    (r"part-?list", "Part List"),
    (r"hardware-overview|hw\d*$", "Hardware Overview"),
    (r"hs-can-termination|120-?ohm", "termination"),
    (r"db9|db-?9-setup", "DB9 connector"),
    (r"serial-monitor", "monitor"),
    (r"connection|hw-connect", "wiring"),
]


class GuideSEO:
    def __init__(self, lang, langs, ui):
        self.ui = ui
        self.lang = lang
        self.column = list(langs).index(lang)
        self.copy = {}
        path = Path(__file__).parent / "i18n" / "seo.txt"
        for line in path.read_text("utf8").splitlines():
            if not line or line.startswith("#"):
                continue
            slug, topic, *texts = line.split("|")
            if slug in self.copy or len(texts) != len(langs) or not all(texts):
                raise ValueError(f"Invalid SEO copy for {slug}")
            self.copy[slug] = (topic, texts[self.column])

    def name(self, page):
        return {
            "1030011": "Serial CAN Lite",
            "lora_e5": "LoRa-E5 CAN FD",
            "1040006": "Grove AHT20 Temperature and Humidity Sensor" if self.lang == "en" else page.title,
        }.get(page.file.name, page.title)

    def label(self, key):
        if key in LABELS:
            return LABELS[key][self.column]
        return self.ui.get(key, key)

    def images(self, page):
        # Work on the individual image tags only. Re-serializing an entire
        # article can change legacy viewer markup, code blocks and anchor IDs.
        name = self.name(page)
        primary = None
        number = 0

        def annotate(match):
            nonlocal primary, number
            img = BeautifulSoup(match[0], "html.parser").img
            if not img or not img.get("src"):
                return match[0]
            src = img["src"]
            stem = Path(urlsplit(src).path).stem.lower().replace("_", "-")
            number += 1
            if number == 1 and page.file.name not in {"1030017", "1030011"}:
                primary = src
            if number > 1 and not img.has_attr("loading"):
                img["loading"] = "lazy"
            if not img.get("alt") and not img.has_attr("role"):
                label = next((label for pattern, label in IMAGE_LABELS if re.search(pattern, stem)), None)
                if label:
                    img["alt"] = f"{name} — {self.label(label)}"
                elif number == 1 and primary:
                    img["alt"] = name
                elif stem == "can-4":
                    img["alt"] = self.ui["Serial CAN Bus Module"]
            return str(img)

        page.content = re.sub(r'<img\b[^>]*>', annotate, page.content, flags=re.I)
        return primary

    def context(self, page, editions, home, site_name):
        slug = page.file.name
        topic, text = self.copy[slug]
        name = self.name(page)
        url = editions[self.lang]["canonical"]
        tag = editions[self.lang]["tag"]
        guide = not page.is_homepage and slug != "license"
        title = name
        photo = None
        if guide:
            topic = self.label(topic)
            ref = f" ({slug})" if slug.isdigit() else ""
            title = name + ref
            if topic and topic not in name and len(title + topic) <= 54:
                title += " · " + topic
            status = self.ui["Discontinued"] if "ll-discontinued" in page.content else ""
            text = name + ref + (f" · {status}" if status else "") + " — " + text
            photo = self.images(page)
        elif page.is_homepage:
            title = self.ui["Longan Labs documentation"] + " · CANBed, Arduino, CAN FD"
            photo = "images/1030018/main.png"
        else:
            title = "MIT " + self.ui["License"]
        if self.lang == "en":
            title = page.meta.get("title") or title
            if page.meta.get("title") and slug.isdigit():
                title = title.replace(name, f"{name} ({slug})", 1)
            if page.meta.get("description"):
                text = page.meta["description"]
        page.meta["description"] = text
        schema = {
            "@context": "https://schema.org", "@type": "TechArticle" if guide else "WebSite" if page.is_homepage else "WebPage",
            "name": site_name if page.is_homepage else name, "url": url,
            "description": text, "inLanguage": tag,
            "publisher": {"@type": "Organization", "name": "Longan Labs", "url": "https://longan-labs.cc/"},
        }
        crumbs = []
        if guide:
            schema["headline"] = title
            schema["about"] = {"@type": "Thing", "name": name}
            if slug.isdigit():
                schema["about"]["identifier"] = slug
            crumbs = [{"name": self.ui["Product guides"], "url": home, "href": "../"}]
            if page.parent:
                crumbs.append({"name": page.parent.title, "url": home + "#" + page.parent.slug,
                               "href": "../#" + page.parent.slug})
            crumbs.append({"name": name, "url": url})
            schema["mainEntityOfPage"] = {"@type": "WebPage", "@id": url, "breadcrumb": {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": pos, "name": step["name"], "item": step["url"]}
                    for pos, step in enumerate(crumbs, 1)
                ],
            }}
        if photo:
            image = urljoin(url, photo)
            if urlsplit(image).hostname in {"docs.longan-labs.cc", "raw.githubusercontent.com", "github.com"}:
                schema["image"] = image
        return dict(title=title, description=text, url=url, schema=schema, crumbs=crumbs, guide=guide)
