# Longan Docs translations

The English Markdown files remain the source. The six JSON dictionaries contain translations keyed by the exact English string. Shared UI labels and headings in `common.txt` take precedence, with one column per language in the order shown on the first line. Under `@paragraphs`, each key starts with the English sentence and continues with the text of each embedded element on separate lines. Keep each numbered placeholder exactly once. The builder reinserts the original HTML elements and links. Unmatched strings fall back to English. Check new copy before releasing a revision.

Build from the repository root with Python 3.12, MkDocs 1.6.1, Material 9.8.2 and Beautiful Soup 4.15.0. The browser check also uses Playwright and Edge.

```sh
python multilingual.py
python check_languages.py
python check_languages.py --browser
python multilingual.py --offline
```

- The web build is in `build/international/`. The preview in `build/preview/` uses HTML filenames. Opening the preview from disk skips browser language detection. The ordinary MkDocs command still builds English only.
- English keeps the original paths. Use the prefixes zh, fr, de, es, it and ja for other languages. Explicit translated URLs take precedence. Unprefixed pages use a saved selection or the first supported browser language. The preference is local to this origin. Shopify market settings remain independent.
- The navigation includes 51 guides. The older 1030011 guide remains directly accessible. The MIT text stays in English. The 11 legacy theme pages remain English only. Each edition builds its own search index. The root sitemap includes all editions.
- Initial local Argos translations were checked using back-translation, multilingual sentence embeddings, Qwen3-4B-Instruct-2507 and editorial corrections. No translation service or model is required for builds. Keep the machine translation notices and links to the English source. Resolve the CANBed input counts, serial CAN FD baud rate units and LoRa-E5 sensitivity sign against revision-specific technical sources before removing the warnings in `overrides/main.html`.
- This checkout uses sparse image files. Preserve the existing published assets when preparing a release. Check all legacy image URLs before deploying.

## Search metadata

Each line in seo.txt provides the source filename without .md, a short topic and seven descriptions in the order used by common.txt. Topics can be common.txt keys, localized labels in guide_seo.py or model numbers. Explicit English front matter titles and descriptions take precedence. Keep the model name, product ID and lifecycle notice out of the translated sentence. The web build supplies these from the guide and navigation.

Run python check_seo.py after the multilingual web build. It verifies page coverage, titles, descriptions, localized canonical links, sitemaps, social metadata and JSON-LD. Keep the 11 legacy theme examples accessible but outside web and site search. Only publish build/international with the existing production assets.

## CAN product comparison

Edit the shared table in `can-products.md` at the repository root. The English source guides include it with `--8<-- "can-products.md"`. Run the build from this directory. Check each SKU, online store URL, publication status and USD unit price in Shopify, then refresh the price check date in the snippet and all seven columns of `common.txt`. Keep discontinued guides available and omit their purchase links from this table. The table body is excluded from search so each SKU still leads readers to its own guide.

Run `python check_languages.py` after building to check each localized table against the snippet. This test does not fetch Shopify prices. Verify each linked storefront page separately.
