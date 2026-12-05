#!/usr/bin/env python3
"""Repair the web-distribution PingFangSC TTFs into usable Android static fonts."""
from pathlib import Path
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "pingfang-classic"
OUT = ROOT / "build" / "fonts"
FONTS = [
    ("Light", 300),
    ("Regular", 400),
    ("Medium", 500),
    ("Semibold", 600),
]


def repair(weight_name, weight_class):
    OUT.mkdir(parents=True, exist_ok=True)
    src = SRC / f"PingFangSC-{weight_name}.ttf"
    dst = OUT / f"PingFangSC-{weight_name}.ttf"
    font = TTFont(src)
    ps = "MiSansVF"
    family = "MiSans"
    values = {
        1: family,
        2: weight_name,
        3: f"{family} {weight_name};1.000",
        4: f"{family} {weight_name}",
        6: ps,
        16: family,
        17: weight_name,
    }
    name = font["name"]
    records = [(r.platformID, r.platEncID, r.langID) for r in name.names]
    for name_id, value in values.items():
        for platform_id, plat_enc_id, lang_id in records:
            name.setName(value, name_id, platform_id, plat_enc_id, lang_id)
    font["OS/2"].usWeightClass = weight_class
    # Clear bold/italic flags; keep the regular bit set for all four 300..600 faces.
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~0x21) | 0x40
    font["head"].macStyle = font["head"].macStyle & ~0x03
    font.save(dst)
    font.close()
    with TTFont(dst, lazy=True) as check:
        cmap = check.getBestCmap()
        cjk = sum(1 for cp in cmap if 0x4E00 <= cp <= 0x9FFF)
        print(weight_name, "->", dst, dst.stat().st_size,
              "family=", check["name"].getDebugName(1),
              "ps=", check["name"].getDebugName(6),
              "weight=", check["OS/2"].usWeightClass,
              "cjk=", cjk)


if __name__ == "__main__":
    for weight_name, weight_class in FONTS:
        repair(weight_name, weight_class)
