#!/usr/bin/env python3
"""Extract and pin the variable fonts used by the HyperOS font module."""
import hashlib
import io
import os

from fontTools.subset import Options, Subsetter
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
    head = font["head"]
    upm = head.unitsPerEm
    bbox_ratio = (head.yMax - head.yMin) / upm
    print(f"[{label}] family={name.getDebugName(1)!r} ps={name.getDebugName(6)!r} "
          f"glyphs={len(font.getGlyphOrder())} cmap={len(cmap)} cjk={cjk} axes={axes} "
          f"head=({head.yMin},{head.yMax}) ratio={bbox_ratio:.3f}")


def strip_pua_sf_symbols(font):
    """Strip PUA SF Symbols (.large/.medium/.small) so head.yMin/yMax stay normal on Android."""
    cmap = font.getBestCmap()
    keep_unicodes = [
        cp for cp in cmap
        if not ((0xE000 <= cp <= 0xF8FF and cp != 0xF8FF) or (0xF0000 <= cp <= 0x10FFFF))
    ]
    opts = Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = True
    opts.recalc_bounds = True
    opts.recalc_timestamp = False
    opts.drop_tables = []

    subsetter = Subsetter(options=opts)
    subsetter.populate(unicodes=keep_unicodes)
    subsetter.subset(font)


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


def set_pingfang_metadata(font, subfamily, weight_class, is_bold):
    """Apply MiSans family/PS metadata and accurate OS/2 + head flags for Flutter/Skia."""
    family = "MiSans"
    ps = "MiSansVF"
    values = {
        1: family,
        2: subfamily,
        3: f"{family} {subfamily};1.000",
        4: f"{family} {subfamily}",
        6: ps,
        16: family,
        17: subfamily,
    }
    name = font["name"]
    records = [(r.platformID, r.platEncID, r.langID) for r in name.names]
    for name_id, value in values.items():
        for platform_id, plat_enc_id, lang_id in records:
            name.setName(value, name_id, platform_id, plat_enc_id, lang_id)

    font["OS/2"].usWeightClass = weight_class
    fs = font["OS/2"].fsSelection
    mac = font["head"].macStyle
    if is_bold:
        # Bit 5 = BOLD (0x20), clear REGULAR (0x40) and ITALIC (0x01)
        font["OS/2"].fsSelection = (fs & ~0x41) | 0x20
        font["head"].macStyle = (mac & ~0x02) | 0x01
    else:
        # Bit 6 = REGULAR (0x40), clear BOLD (0x20) and ITALIC (0x01)
        font["OS/2"].fsSelection = (fs & ~0x21) | 0x40
        font["head"].macStyle = mac & ~0x03


def main():
    # PingFang UI SC static weights missing from Classic PingFang (200 Thin, 700 Bold, 850 Heavy).
    pf_src = os.path.join(SRC, "pingfang", "PingFangUI.ttc")
    extra_weights = [
        ("Thin", 200.0, 200, False),
        ("Bold", 700.0, 700, True),
        ("Heavy", 850.0, 900, True),
    ]
    for sub, wght_val, weight_cls, is_bold in extra_weights:
        pf = TTFont(pf_src, fontNumber=0)
        inst = instantiateVariableFont(pf, {"wdth": 100, "wght": wght_val}, inplace=False)
        set_pingfang_metadata(inst, sub, weight_cls, is_bold)
        describe(inst, f"PingFangSC-{sub}")
        pf_out = os.path.join(OUT, f"PingFangSC-{sub}.ttf")
        inst.save(pf_out)
        inst.close()
        pf.close()
        print("saved", pf_out, os.path.getsize(pf_out), sha256(pf_out))

    # SF Pro: pin opsz=17 (Text), keep BOTH wght (1..1000) and wdth (30..150) for condensed!
    sf_src = os.path.join(SRC, "sfpro", "SF-Pro.ttf")
    sf = TTFont(sf_src)
    describe(sf, "SF Pro before")
    sf = instantiateVariableFont(sf, {"opsz": 17}, inplace=False)
    buf = io.BytesIO()
    sf.save(buf)
    buf.seek(0)
    sf.close()
    sf = TTFont(buf)
    strip_pua_sf_symbols(sf)
    rename_sfpro(sf)
    sf_out = os.path.join(OUT, "SFProText-VF.ttf")
    sf.save(sf_out)
    sf.close()
    with TTFont(sf_out, lazy=True) as chk:
        describe(chk, "SF Pro after")
    print("saved", sf_out, os.path.getsize(sf_out), sha256(sf_out))


if __name__ == "__main__":
    main()
