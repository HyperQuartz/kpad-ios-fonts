#!/usr/bin/env python3
"""Package the SukiSU font module with executable boot scripts."""
import hashlib
import os
from pathlib import Path
import re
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
    ("files/fonts/PingFangSC-Light.ttf", FONTS_DIR / "PingFangSC-Light.ttf", 0o644),
    ("files/fonts/PingFangSC-Regular.ttf", FONTS_DIR / "PingFangSC-Regular.ttf", 0o644),
    ("files/fonts/PingFangSC-Medium.ttf", FONTS_DIR / "PingFangSC-Medium.ttf", 0o644),
    ("files/fonts/PingFangSC-Semibold.ttf", FONTS_DIR / "PingFangSC-Semibold.ttf", 0o644),
    ("files/etc/hyper_fonts.xml", ETC_DIR / "hyper_fonts.xml", 0o644),
    ("files/etc/hyper_font_fallback.xml", ETC_DIR / "hyper_font_fallback.xml", 0o644),
    ("files/etc/miui_fonts.xml", ETC_DIR / "miui_fonts.xml", 0o644),
    ("files/etc/miui_font_fallback.xml", ETC_DIR / "miui_font_fallback.xml", 0o644),
    ("files/etc/mi_fonts_customization.xml", ETC_DIR / "mi_fonts_customization.xml", 0o644),
    ("files/etc/misans_variable_fonts.xml", ETC_DIR / "misans_variable_fonts.xml", 0o644),
]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel, src_path, mode in FILES:
            if not src_path.is_file():
                raise SystemExit(f"missing required file: {src_path}")
            info = zipfile.ZipInfo.from_file(src_path, rel)
            info.external_attr = (mode & 0o7777) << 16
            with open(src_path, "rb") as fh:
                zf.writestr(info, fh.read())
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


if __name__ == "__main__":
    main()
