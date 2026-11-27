#!/usr/bin/env python3
"""Summarize HyperOS font XMLs and find unused /system/fonts slots."""
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP = os.path.join(BASE, "backup-20261124-172403")
XMLDIR = os.path.join(BACKUP, "xml")
FONT_LIST = os.path.join(BACKUP, "fonts_list.txt")

XMLS = [
    "hyper_fonts.xml",
    "hyper_font_fallback.xml",
    "miui_fonts.xml",
    "miui_font_fallback.xml",
    "mi_fonts_customization.xml",
    "misans_variable_fonts.xml",
]

KEY_NAMES = {"sans-serif", "sans-serif-medium", "sans-serif-light", "sans-serif-thin",
             "sans-serif-black", "sans-serif-condensed", "serif", "monospace"}


def family_desc(f):
    fonts = f.findall("font")
    first = fonts[0].text.strip() if fonts else ""
    last = fonts[-1].text.strip() if fonts else ""
    return {
        "name": f.get("name"),
        "lang": f.get("lang"),
        "ctype": f.get("customizationType"),
        "n": len(fonts),
        "first": first,
        "last": last,
    }


def main():
    refs = Counter()
    per_file_fams = {}
    roots = {}

    for fn in XMLS:
        p = os.path.join(XMLDIR, fn)
        if not os.path.exists(p):
            print("MISSING", fn)
            continue
        root = ET.parse(p).getroot()
        roots[fn] = root
        fams = root.findall("family")
        per_file_fams[fn] = fams
        for f in fams:
            for font in f.findall("font"):
                if font.text:
                    refs[font.text.strip()] += 1
        print("=" * 30, fn)
        print("root:", root.tag, root.attrib, "families:", len(fams),
              "aliases:", len(root.findall("alias")))
        for i, f in enumerate(fams):
            d = family_desc(f)
            key = (d["name"] in KEY_NAMES or
                   (d["lang"] and "zh" in d["lang"]) or
                   (d["name"] and ("MiSans" in d["name"] or "Roboto" in d["name"])) or
                   d["ctype"])
            if key or i < 6:
                print(f"  [{i}]", d)
        aliases = [(a.get("name"), a.get("to"), a.get("weight")) for a in root.findall("alias")]
        print("  aliases:", aliases)
        print()

    # Full dump of the two small config files
    for fn in ("misans_variable_fonts.xml", "mi_fonts_customization.xml"):
        root = roots.get(fn)
        if root is None:
            continue
        print("=" * 30, fn, "FAMILIES")
        for f in root.findall("family"):
            print("  ", family_desc(f))
            for font in f.findall("font"):
                print("      font:", font.attrib, (font.text or "").strip())
        print()

    # System font files and reference counts
    names = []
    sizes = {}
    with open(FONT_LIST, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            m = re.match(r"^[-l][rwx-]{9}\s+\d+\s+\S+\s+\S+\s+(\d+)\s+\S+\s+\S+\s+(.+)$", line)
            if not m:
                continue
            size = int(m.group(1))
            rest = m.group(2)
            name = rest.split(" -> ", 1)[0].strip()
            if name.startswith("."):
                continue
            names.append(name)
            sizes[name] = size

    print("=" * 30, "FONT FILE REFERENCE COUNTS")
    print("total files:", len(names), "referenced names:", len(refs))
    unused = [n for n in names if refs.get(n, 0) == 0]
    unused.sort(key=lambda n: sizes.get(n, 0))
    print("unused files:", len(unused))
    for n in unused:
        print(f"  UNUSED {n}\t{sizes.get(n, 0)}")
    print()
    print("referenced-but-missing:", [n for n in refs if n not in sizes][:50])
    print()
    print("top referenced:")
    for n, c in refs.most_common(30):
        print(f"  {c:3d} {n}")


if __name__ == "__main__":
    main()
