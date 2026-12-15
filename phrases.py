"""Preserve HTML nodes when translations change the word order around inline markup."""
import re
from bs4 import NavigableString, Tag

MARKER = re.compile(r"(\{\d+\})")


def blocks(doc):
    for block in doc.select("p, li, td, th, dd, dt"):
        if block.find_parent(["pre", "code", "script", "style", "kbd", "svg", "math"]):
            continue
        if block.find_parent(class_="ll-discontinued"):
            continue
        if not all(type(c) is NavigableString or
                   isinstance(c, Tag) and c.name in ("a", "b", "strong", "em", "i", "code", "kbd", "span", "sup", "sub")
                   for c in block.children):
            continue
        parts, slots = [], []
        for child in block.children:
            if isinstance(child, Tag):
                parts.append("{%d}" % len(slots))
                slots.append(child)
            else:
                parts.append(str(child))
        sentence = re.sub(r"\s+", " ", "".join(parts)).strip()
        if slots and re.search("[a-zA-Z]{2}", sentence):
            labels = [re.sub(r"\s+", " ", x.get_text(strip=True)) for x in slots]
            yield block, "\n".join([sentence, *labels]), slots


def arrange(block, translation, slots):
    pieces = MARKER.split(translation)
    numbers = [int(s[1:-1]) for s in pieces[1::2]]
    if sorted(numbers) != list(range(len(slots))):
        raise ValueError(f"Missing or repeated inline content in {translation!r}")
    block.clear()
    for pos, part in enumerate(pieces):
        if part:
            block.append(slots[int(part[1:-1])] if pos % 2 else part)
