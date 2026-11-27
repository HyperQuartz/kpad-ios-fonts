#!/usr/bin/env python3
"""Extract and pin the variable fonts used by the HyperOS font module."""
import hashlib
import os

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "src")
OUT = os.path.join(BASE, "build", "fonts")
os.makedirs(OUT, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def describe(font, label):
    name = font["name"]
    cmap = font.getBestCmap()
    cjk = sum(1 for cp in cmap if 0x4E00 <= cp <= 0x9FFF)
    axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue)
            for a in font["fvar"].axes] if "fvar" in font else []
    print(f"[{label}] family={name.getDebugName(1)!r} ps={name.getDebugName(6)!r} "
          f"glyphs={len(font.getGlyphOrder())} cmap={len(cmap)} cjk={cjk} axes={axes}")


def rename_sfpro(font):
    """Make the SF Pro VF a drop-in MiSans replacement for MIUIX/Flutter."""
    name = font["name"]
    values = {
        1: "SF Pro",
        2: "Regular",
        3: "SF Pro;Regular;1.000",
        4: "SF Pro Regular",
        6: "SFPro-Regular",
        16: "SF Pro",
        17: "Regular",
    }
    records = [(r.platformID, r.platEncID, r.langID) for r in name.names]
    for name_id, value in values.items():
        for platform_id, plat_enc_id, lang_id in records:
            name.setName(value, name_id, platform_id, plat_enc_id, lang_id)


def main():
    # PingFang UI SC: pin wdth=100, keep wght.
    pf_src = os.path.join(SRC, "pingfang", "PingFangUI.ttc")
    pf = TTFont(pf_src, fontNumber=0)
    describe(pf, "PingFangUI face 0 before")
    pf = instantiateVariableFont(pf, {"wdth": 100, "wght": (100, 400, 900)}, inplace=False)
    describe(pf, "PingFangUI face 0 after")
    pf_out = os.path.join(OUT, "PingFangUISC-VF.ttf")
    pf.save(pf_out)
    print("saved", pf_out, os.path.getsize(pf_out), sha256(pf_out))

    # SF Pro: pin wdth=100 and opsz=17 (Text), keep wght.
    sf_src = os.path.join(SRC, "sfpro", "SF-Pro.ttf")
    sf = TTFont(sf_src)
    describe(sf, "SF Pro before")
    sf = instantiateVariableFont(sf, {"wdth": 100, "opsz": 17}, inplace=False)
    describe(sf, "SF Pro after")
    rename_sfpro(sf)
    describe(sf, "SF Pro renamed")
    sf_out = os.path.join(OUT, "SFProText-VF.ttf")
    sf.save(sf_out)
    print("saved", sf_out, os.path.getsize(sf_out), sha256(sf_out))


if __name__ == "__main__":
    main()
