#!/usr/bin/env python3
"""Patch HyperOS 4 font XMLs to use SF Pro Text VF + classic PingFang SC (4 static weights)."""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BACKUP_XML = ROOT / "backup-20261124-172403" / "xml"
BUILD_ETC = ROOT / "build" / "etc"

SF_FILE = "MiSansVF_Overlay.ttf"
SF_PS = "SFPro-Regular"
PF_PS = "MiSansVF"

# Classic PingFang SC static slots.  The fonts are renamed internally to MiSans
# so Flutter/Skia's matchFamilyStyle("MiSans") actually finds them.
PF_STATIC = [
    ("300", PF_PS, "MiSansLaoVF.ttf"),
    ("400", PF_PS, "MiSansLatinVF.ttf"),
    ("500", PF_PS, "AndroidClock.ttf"),
    ("600", PF_PS, "RobotoStatic-Regular.ttf"),
    ("700", PF_PS, "RobotoStatic-Regular.ttf"),
    ("900", PF_PS, "RobotoStatic-Regular.ttf"),
]
PF_SLOTS = {slot for _, _, slot in PF_STATIC}

# Real families for the names the MiuiHome Flutter AOT requests.  The stock XML
# only has <alias> entries for these; Skia ignores aliases and falls back to Noto.
LABEL_FAMILIES = [
    ("mipro-regular", "400", "MiSansLatinVF.ttf"),
    ("mipro-medium", "500", "AndroidClock.ttf"),
    ("mipro-demibold", "600", "RobotoStatic-Regular.ttf"),
    ("mipro-semibold", "600", "RobotoStatic-Regular.ttf"),
]


def set_vf(font, filename, ps):
    font.text = filename
    font.set("postScriptName", ps)
    font.set("supportedAxes", "wght")
    font.attrib.pop("index", None)


def replace_in_family(family, filename, ps):
    for font in family.findall("font"):
        set_vf(font, filename, ps)


def global_replace(root, old, new, ps):
    count = 0
    for family in root.findall("family"):
        for font in family.findall("font"):
            if (font.text or "").strip() == old:
                set_vf(font, new, ps)
                count += 1
    return count


def find_family(root, name=None, lang=None, ctype=None):
    for family in root.findall("family"):
        if name is not None and family.get("name") != name:
            continue
        if lang is not None and family.get("lang") != lang:
            continue
        if ctype is not None and family.get("customizationType") != ctype:
            continue
        return family
    return None


def first_zh_hans(root, only_with_file=None):
    for family in root.findall("family"):
        lang = family.get("lang") or ""
        if "zh-Hans" not in lang:
            continue
        if only_with_file is not None:
            texts = [(f.text or "").strip() for f in family.findall("font")]
            if only_with_file not in texts:
                continue
        return family
    return None


def set_static_pf_family(family):
    for font in list(family.findall("font")):
        family.remove(font)
    for weight, ps, slot in PF_STATIC:
        font = ET.SubElement(
            family,
            "font",
            {"weight": weight, "style": "normal", "postScriptName": ps},
        )
        font.text = slot


def insert_pf_family_before(root, before):
    family = ET.Element("family", {"lang": "zh-Hans"})
    set_static_pf_family(family)
    root.insert(list(root).index(before), family)
    return family


def ensure_misans_family(root):
    """Give launcher/MIUIX a MiSans family that directly contains classic PingFang.

    A named family with only SF Pro falls back to Noto for CJK in the launcher's
    Skia font manager, which is why icon labels such as 日历 had the wrong glyphs.
    """
    family = find_family(root, name="MiSans")
    if family is None:
        family = ET.Element("family", {"name": "MiSans"})
        set_static_pf_family(family)
        sans = find_family(root, name="sans-serif")
        index = list(root).index(sans) + 1 if sans is not None else len(list(root))
        root.insert(index, family)
    else:
        set_static_pf_family(family)
    return family


def ensure_misans_aliases(root):
    existing = {alias.get("name") for alias in root.findall("alias")}
    for alias_name in ("MiSans VF", "MiSansVF"):
        if alias_name not in existing:
            ET.SubElement(root, "alias", {"name": alias_name, "to": "MiSans"})


def ensure_label_families(root):
    existing_families = {family.get("name") for family in root.findall("family")}
    aliases = {alias.get("name"): alias for alias in root.findall("alias")}
    anchor = find_family(root, name="MiSans")
    for family_name, weight, slot in LABEL_FAMILIES:
        alias = aliases.get(family_name)
        if alias is not None:
            root.remove(alias)
        if family_name in existing_families:
            continue
        family = ET.Element("family", {"name": family_name})
        font = ET.SubElement(
            family,
            "font",
            {"weight": weight, "style": "normal", "postScriptName": PF_PS},
        )
        font.text = slot
        index = list(root).index(anchor) + 1 if anchor is not None else len(list(root))
        root.insert(index, family)
        existing_families.add(family_name)


def normalize_axes(root):
    """Standard 100-900 VF axes for SF Pro; static PingFang slots carry no axes."""
    for family in root.findall("family"):
        for font in family.findall("font"):
            filename = (font.text or "").strip()
            weight = font.get("weight")
            if filename == SF_FILE:
                if not weight:
                    continue
                try:
                    value = int(weight)
                except ValueError:
                    continue
                axes = [axis for axis in font.findall("axis") if axis.get("tag") == "wght"]
                if axes:
                    for axis in axes:
                        axis.set("stylevalue", str(value))
                else:
                    ET.SubElement(font, "axis", {"tag": "wght", "stylevalue": str(value)})
                font.set("supportedAxes", "wght")
            elif filename in PF_SLOTS:
                font.attrib.pop("supportedAxes", None)
                for axis in list(font.findall("axis")):
                    font.remove(axis)


def patch_common(root):
    n_latin = global_replace(root, "MiSansLatinVF.ttf", SF_FILE, SF_PS)
    n_vf = global_replace(root, "MiSansVF.ttf", SF_FILE, SF_PS)
    return n_latin, n_vf


def patch_hyper(root):
    counts = patch_common(root)
    sans = find_family(root, name="sans-serif")
    if sans is not None:
        replace_in_family(sans, SF_FILE, SF_PS)
    condensed = find_family(root, name="sans-serif-condensed")
    if condensed is not None:
        replace_in_family(condensed, SF_FILE, SF_PS)
    zh = first_zh_hans(root, only_with_file=SF_FILE)
    if zh is None:
        raise SystemExit("hyper: no MiSans zh-Hans family found")
    set_static_pf_family(zh)
    ensure_misans_family(root)
    ensure_misans_aliases(root)
    ensure_label_families(root)
    normalize_axes(root)
    return counts


def patch_miui(root):
    counts = patch_common(root)
    sans = find_family(root, name="sans-serif")
    if sans is not None:
        replace_in_family(sans, SF_FILE, SF_PS)
    condensed = find_family(root, name="sans-serif-condensed")
    if condensed is not None:
        replace_in_family(condensed, SF_FILE, SF_PS)
    before = first_zh_hans(root)
    if before is None:
        raise SystemExit("miui: no zh-Hans family found")
    if not any((f.text or "").strip() in PF_SLOTS for f in before.findall("font")):
        insert_pf_family_before(root, before)
    ensure_misans_family(root)
    ensure_misans_aliases(root)
    ensure_label_families(root)
    normalize_axes(root)
    return counts


def patch_variable_config(root):
    counts = patch_common(root)
    en = find_family(root, lang="en", ctype="new-locale-family")
    if en is not None:
        replace_in_family(en, SF_FILE, SF_PS)
    zh = find_family(root, lang="zh-Hans", ctype="new-locale-family")
    if zh is not None:
        set_static_pf_family(zh)
    fallback = find_family(root, name="misans-for-fallback")
    if fallback is not None:
        replace_in_family(fallback, SF_FILE, SF_PS)
    miuiex = find_family(root, name="miuiex")
    if miuiex is not None:
        for font in miuiex.findall("font"):
            weight = font.get("weight") or "400"
            try:
                value = int(weight)
            except ValueError:
                value = 400
            if value >= 700:
                slot, ps = "RobotoStatic-Regular.ttf", PF_PS
            else:
                slot, ps = "MiSansLatinVF.ttf", PF_PS
            font.text = slot
            font.set("postScriptName", ps)
            font.attrib.pop("supportedAxes", None)
            for axis in list(font.findall("axis")):
                font.remove(axis)
    normalize_axes(root)
    return counts


def finish(tree, src, dst):
    ET.indent(tree, space="    ")
    tree.write(dst, encoding="utf-8", xml_declaration=True)
    root = ET.parse(dst).getroot()
    texts = [(f.text or "").strip() for f in root.iter("font")]
    pf_total = sum(texts.count(s) for s in PF_SLOTS)
    print(f"{src}: SF={texts.count(SF_FILE)} PF={pf_total} "
          f"MiSansVF={texts.count('MiSansVF.ttf')} "
          f"PF_Reg={texts.count('MiSansLatinVF.ttf')}")


def run():
    BUILD_ETC.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("hyper_fonts.xml", patch_hyper),
        ("hyper_font_fallback.xml", patch_hyper),
        ("miui_fonts.xml", patch_miui),
        ("miui_font_fallback.xml", patch_miui),
        ("mi_fonts_customization.xml", patch_variable_config),
        ("misans_variable_fonts.xml", patch_variable_config),
    ]
    for name, fn in jobs:
        t = ET.parse(BACKUP_XML / name)
        fn(t.getroot())
        finish(t, name, BUILD_ETC / name)


if __name__ == "__main__":
    run()
