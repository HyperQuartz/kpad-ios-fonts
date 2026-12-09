#!/usr/bin/env python3
"""Package the SukiSU font module with executable boot scripts and verify output."""
import hashlib
import io
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

REPO = Path(__file__).resolve().parent.parent
MODULE_DIR = REPO / "module"
ETC_DIR = REPO / "build" / "etc" if (REPO / "build" / "etc").exists() else REPO / "etc"
FONTS_DIR = REPO / "build" / "fonts"


def read_version():
    prop = (MODULE_DIR / "module.prop").read_text(encoding="utf-8")
    m = re.search(r"^version=(.+)$", prop, re.MULTILINE)
    return m.group(1).strip() if m else "v1.0.0"


OUT = REPO / "dist" / f"kpad-ios-fonts-{read_version()}.zip"

FILES = [
    ("module.prop", MODULE_DIR / "module.prop", 0o644),
    ("customize.sh", MODULE_DIR / "customize.sh", 0o644),
    ("post-fs-data.sh", MODULE_DIR / "post-fs-data.sh", 0o755),
    ("uninstall.sh", MODULE_DIR / "uninstall.sh", 0o755),
    ("files/fonts/SFProText-VF.ttf", FONTS_DIR / "SFProText-VF.ttf", 0o644),
    ("files/fonts/PingFangSC-Thin.ttf", FONTS_DIR / "PingFangSC-Thin.ttf", 0o644),
    ("files/fonts/PingFangSC-Light.ttf", FONTS_DIR / "PingFangSC-Light.ttf", 0o644),
    ("files/fonts/PingFangSC-Regular.ttf", FONTS_DIR / "PingFangSC-Regular.ttf", 0o644),
    ("files/fonts/PingFangSC-Medium.ttf", FONTS_DIR / "PingFangSC-Medium.ttf", 0o644),
    ("files/fonts/PingFangSC-Semibold.ttf", FONTS_DIR / "PingFangSC-Semibold.ttf", 0o644),
    ("files/fonts/PingFangSC-Bold.ttf", FONTS_DIR / "PingFangSC-Bold.ttf", 0o644),
    ("files/fonts/PingFangSC-Heavy.ttf", FONTS_DIR / "PingFangSC-Heavy.ttf", 0o644),
    ("files/etc/hyper_fonts.xml", ETC_DIR / "hyper_fonts.xml", 0o644),
    ("files/etc/hyper_font_fallback.xml", ETC_DIR / "hyper_font_fallback.xml", 0o644),
    ("files/etc/miui_fonts.xml", ETC_DIR / "miui_fonts.xml", 0o644),
    ("files/etc/miui_font_fallback.xml", ETC_DIR / "miui_font_fallback.xml", 0o644),
    ("files/etc/mi_fonts_customization.xml", ETC_DIR / "mi_fonts_customization.xml", 0o644),
    ("files/etc/misans_variable_fonts.xml", ETC_DIR / "misans_variable_fonts.xml", 0o644),
]


def verify_zip(zip_path):
    """Self-verify zip permissions, XML font filenames, axes, and fontTools metadata."""
    expected_mipro = {
        "mipro-thin", "mipro-extralight", "mipro-light", "mipro-normal",
        "mipro-regular", "mipro-medium", "mipro-demibold", "mipro-semibold",
        "mipro-bold", "mipro-heavy",
    }
    forbidden = ("MiSansVF_Overlay.ttf", "MiSansLaoVF.ttf", "AndroidClock.ttf", "RobotoStatic-Regular.ttf")
    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = {i.filename: i for i in zf.infolist()}
        for script in ("post-fs-data.sh", "uninstall.sh"):
            mode = (infos[script].external_attr >> 16) & 0o777
            assert mode == 0o755, f"{script} mode={oct(mode)} != 0o755"
        packaged_fonts = {
            name.split("files/fonts/", 1)[1]
            for name in infos
            if name.startswith("files/fonts/") and name.endswith(".ttf")
        }
        xml_names = [
            "hyper_fonts.xml", "hyper_font_fallback.xml",
            "miui_fonts.xml", "miui_font_fallback.xml",
            "mi_fonts_customization.xml", "misans_variable_fonts.xml",
        ]
        for xn in xml_names:
            root = ET.fromstring(zf.read(f"files/etc/{xn}").decode("utf-8"))
            fam_names = set()
            for fam in root.findall("family"):
                fname = fam.get("name") or ""
                lang = fam.get("lang") or ""
                if fname:
                    fam_names.add(fname)
                checked = (
                    fname in {"sans-serif", "sans-serif-condensed", "MiSans", "miuiex", "miuiex-light", "misans-for-fallback"}
                    or fname.startswith("mipro-")
                    or "zh-Hans" in lang
                )
                if checked:
                    for font in fam.findall("font"):
                        t = (font.text or "").strip()
                        assert t not in forbidden, f"{xn}: forbidden font {t} in {fname or lang}"
                        if t.startswith(("Noto", "Roboto")):
                            continue
                        assert t in packaged_fonts, f"{xn}: missing packaged font {t} in {fname or lang}"
                        if t == "SFProText-VF.ttf":
                            for ax in font.findall("axis"):
                                assert ax.get("tag") in {"wght", "wdth"}, f"{xn}: bad axis {ax.get('tag')} on SFPro"
            if xn != "misans_variable_fonts.xml" and any(n.startswith("mipro-") for n in fam_names):
                missing = expected_mipro - fam_names
                assert not missing, f"{xn}: missing mipro families {missing}"
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            print("verify: fontTools not installed, skipping TTF inspection")
            return
        with TTFont(io.BytesIO(zf.read("files/fonts/SFProText-VF.ttf")), lazy=True) as sf:
            axes = [a.axisTag for a in sf["fvar"].axes]
            assert axes == ["wdth", "wght"], f"SFPro axes={axes}"
            sf_size = infos["files/fonts/SFProText-VF.ttf"].file_size
            assert sf_size > 1_000_000, f"SFPro size={sf_size} <= 1000000"
            head = sf["head"]
            upm = head.unitsPerEm
            bbox_ratio = (head.yMax - head.yMin) / upm
            ymax_ratio = head.yMax / upm
            assert bbox_ratio < 1.4, f"SFPro head bbox_ratio={bbox_ratio:.3f} >= 1.4"
            assert ymax_ratio < 1.1, f"SFPro head ymax_ratio={ymax_ratio:.3f} >= 1.1"
        for wname, exp_w, exp_fs, exp_mac in [
            ("Thin", 200, 0x40, 0),
            ("Light", 300, 0x40, 0),
            ("Regular", 400, 0x40, 0),
            ("Medium", 500, 0x40, 0),
            ("Semibold", 600, 0x40, 0),
            ("Bold", 700, 0x20, 1),
            ("Heavy", 900, 0x20, 1),
        ]:
            with TTFont(io.BytesIO(zf.read(f"files/fonts/PingFangSC-{wname}.ttf")), lazy=True) as pf:
                assert pf["name"].getDebugName(1) == "MiSans"
                assert pf["name"].getDebugName(6) == "MiSansVF"
                assert pf["OS/2"].usWeightClass == exp_w
                assert pf["OS/2"].fsSelection == exp_fs
                assert pf["head"].macStyle == exp_mac
                cjk = sum(1 for cp in pf.getBestCmap() if 0x4E00 <= cp <= 0x9FFF)
                assert cjk > 20000, f"PingFangSC-{wname}.ttf cjk={cjk}"
    print("verify: ALL XML + fontTools assertions passed")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel, src_path, mode in FILES:
            if not src_path.is_file():
                raise SystemExit(f"missing required file: {src_path}")
            info = zipfile.ZipInfo.from_file(src_path, rel)
            info.external_attr = (mode & 0o7777) << 16
            data = src_path.read_bytes()
            if rel.endswith(".sh"):
                data = data.replace(b"\r\n", b"\n")
            zf.writestr(info, data)
    h = hashlib.sha256()
    with open(OUT, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    print("zip:", OUT)
    print("size:", os.path.getsize(OUT))
    print("sha256:", h.hexdigest())
    with zipfile.ZipFile(OUT) as zf:
        for info in zf.infolist():
            print(f"{info.filename}\t{info.file_size}\t{oct(info.external_attr >> 16)}")
    verify_zip(OUT)


if __name__ == "__main__":
    main()
