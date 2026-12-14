#!/usr/bin/env python3
"""Extract and pin the variable fonts used by the HyperOS font module."""
import argparse
import copy
import hashlib
import io
import os
import shutil
import tempfile

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.varLib import build as varlib_build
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


def build_lockscreen_clock_sfpro():
    """Synthesize 3-axis (wght, wdth, HGHT) SF Pro Display lockscreen clock font as MiSansRCF.ttf."""
    sf_src = os.path.join(SRC, "sfpro", "SF-Pro.ttf")
    digits = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    glyph_order = (
        [".notdef", "space"]
        + digits
        + [f"{d}.ss01" for d in digits]
        + [f"{d}.ss01.tf" for d in digits]
        + [f"{d}.tf" for d in digits]
        + ["colon", "colon.ss01"]
    )

    # Subset SF-Pro.ttf to only the needed glyphs for fast master instantiation.
    sf_base = TTFont(sf_src)
    opts = Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = False
    opts.recalc_bounds = True
    opts.recalc_timestamp = False
    subsetter = Subsetter(options=opts)
    subsetter.populate(
        glyphs=[".notdef", "space", "colon", "colon.uc"] + digits + [f"{d}.tnum" for d in digits],
        unicodes=[0x20] + list(range(0x30, 0x3A)) + [0x3A],
    )
    subsetter.subset(sf_base)
    base_buf = io.BytesIO()
    sf_base.save(base_buf)
    sf_base.close()
    base_bytes = base_buf.getvalue()

    scale = 740.0 / 1443.0  # Map SF-Pro cap height (1443 @ UPM 2048) -> 740 @ UPM 1000
    wght_map = {150.0: 200.0, 330.0: 460.0, 700.0: 860.0}
    wdth_map = {10.0: 96.0, 100.0: 148.0}
    hght_vals = [10.0, 100.0]

    fea_lines = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "feature ss01 {"]
    for d in digits:
        fea_lines.append(f"  sub {d} by {d}.ss01;")
    fea_lines.append("  sub colon by colon.ss01;")
    fea_lines.append("} ss01;")
    fea_lines.append("feature tnum {")
    for d in digits:
        fea_lines.append(f"  sub {d} by {d}.tf;")
        fea_lines.append(f"  sub {d}.ss01 by {d}.ss01.tf;")
    fea_lines.append("} tnum;")
    fea_lines.append("feature pnum {")
    for d in digits:
        fea_lines.append(f"  sub {d}.tf by {d};")
        fea_lines.append(f"  sub {d}.ss01.tf by {d}.ss01;")
    fea_lines.append("} pnum;")
    fea_code = "\n".join(fea_lines)

    def extract_simple_glyph(tt, gname, is_colon=False, stretch_hght=False):
        gset = tt.getGlyphSet()
        pen = TTGlyphPen(None)
        rec = DecomposingRecordingPen(gset)
        gset[gname].draw(rec)
        rec.replay(pen)
        g = pen.glyph()
        if g.numberOfContours <= 0:
            return Glyph()
        coords = list(g.coordinates)
        # Rescale from UPM 2048 -> 1000
        scaled = [(x * scale, y * scale) for (x, y) in coords]
        if stretch_hght:
            if is_colon and len(g.endPtsOfContours) == 2:
                # Keep colon dots compact (1.6x height) while expanding vertical separation to ~4.6x
                # centered at (-1697.0) = (753 + (-4147)) / 2
                y_mid_orig = 370.5
                y_mid_target = -1697.0
                new_scaled = []
                start = 0
                for end_pt in g.endPtsOfContours:
                    c_pts = scaled[start : end_pt + 1]
                    ys = [p[1] for p in c_pts]
                    c_center = 0.5 * (min(ys) + max(ys))
                    target_center = y_mid_target + (c_center - y_mid_orig) * 4.6
                    for px, py in c_pts:
                        new_scaled.append((px, target_center + (py - c_center) * 1.6))
                    start = end_pt + 1
                scaled = new_scaled
            else:
                # Stretch digits downward anchored at yTop = 753.0 -> yMin = -4147.0
                y_top = 753.0
                y_ratio = 4900.0 / 766.0
                scaled = [(px, y_top - (y_top - py) * y_ratio) for (px, py) in scaled]

        for idx, (px, py) in enumerate(scaled):
            g.coordinates[idx] = (int(round(px)), int(round(py)))
        g.recalcBounds(None)
        return g

    with tempfile.TemporaryDirectory() as tmpdir:
        ds = DesignSpaceDocument()
        for tag, name, mn, df, mx in [
            ("wght", "Weight", 150, 330, 700),
            ("wdth", "Width", 10, 10, 100),
            ("HGHT", "Height", 10, 100, 100),
        ]:
            ax = AxisDescriptor()
            ax.tag = tag
            ax.name = name
            ax.minimum = mn
            ax.default = df
            ax.maximum = mx
            ds.addAxis(ax)

        for mi_wght, sf_wght in wght_map.items():
            for mi_wdth, sf_wdth in wdth_map.items():
                for mi_hght in hght_vals:
                    inst = instantiateVariableFont(
                        TTFont(io.BytesIO(base_bytes)),
                        {"opsz": 28, "wght": sf_wght, "wdth": sf_wdth},
                        inplace=True,
                    )
                    stretch = mi_hght == 100.0

                    src_map = {".notdef": ".notdef", "space": "space"}
                    for d in digits:
                        src_map[d] = d
                        src_map[f"{d}.ss01"] = d
                        src_map[f"{d}.tf"] = f"{d}.tnum"
                        src_map[f"{d}.ss01.tf"] = f"{d}.tnum"
                    src_map["colon"] = "colon.uc"
                    src_map["colon.ss01"] = "colon.uc"

                    new_glyf = {}
                    new_hmtx = {}
                    for dst_name in glyph_order:
                        src_name = src_map[dst_name]
                        if dst_name == ".notdef":
                            g = Glyph()
                            new_glyf[dst_name] = g
                            new_hmtx[dst_name] = (500, 0)
                            continue
                        is_col = dst_name.startswith("colon")
                        g = extract_simple_glyph(inst, src_name, is_colon=is_col, stretch_hght=stretch)
                        adv, _ = inst["hmtx"][src_name]
                        adv_scaled = int(round(adv * scale))
                        lsb = g.xMin if g.numberOfContours > 0 else 0
                        new_glyf[dst_name] = g
                        new_hmtx[dst_name] = (adv_scaled, lsb)

                    for tbl in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX", "GPOS", "GSUB", "GDEF"):
                        if tbl in inst:
                            del inst[tbl]

                    inst.setGlyphOrder(glyph_order)
                    inst["glyf"].glyphs = new_glyf
                    inst["hmtx"].metrics = new_hmtx
                    inst["maxp"].numGlyphs = len(glyph_order)

                    # Rebuild clean cmap from scratch
                    mapping = {0x20: "space", 0x3A: "colon"}
                    for idx_d, d in enumerate(digits):
                        mapping[0x30 + idx_d] = d
                    cmap_tbl = newTable("cmap")
                    cmap_tbl.tableVersion = 0
                    st4 = CmapSubtable.newSubtable(4)
                    st4.platformID = 3
                    st4.platEncID = 1
                    st4.language = 0
                    st4.cmap = dict(mapping)
                    st12 = CmapSubtable.newSubtable(12)
                    st12.platformID = 0
                    st12.platEncID = 4
                    st12.language = 0
                    st12.cmap = dict(mapping)
                    cmap_tbl.tables = [st4, st12]
                    inst["cmap"] = cmap_tbl

                    inst["head"].unitsPerEm = 1000
                    inst["head"].macStyle = 0
                    inst["hhea"].ascent = 753
                    inst["hhea"].descent = -4147
                    inst["hhea"].lineGap = 0
                    inst["OS/2"].sTypoAscender = 753
                    inst["OS/2"].sTypoDescender = -4147
                    inst["OS/2"].sTypoLineGap = 0
                    inst["OS/2"].usWinAscent = 753
                    inst["OS/2"].usWinDescent = 4147
                    inst["OS/2"].usWeightClass = int(mi_wght)
                    inst["OS/2"].fsSelection = (inst["OS/2"].fsSelection & ~0x21) | 0x40
                    if "post" in inst:
                        inst["post"].formatType = 2.0
                        inst["post"].extraNames = []
                        inst["post"].mapping = {}

                    # Clean name table (only keep essential nameIDs 1..6, 16, 17 for platform 3/1)
                    name_tbl = inst["name"]
                    vals = {
                        1: "MiSans RC F",
                        2: "Regular",
                        3: "1.003;MiSans RC F",
                        4: "MiSans RC F",
                        5: "Version 1.003",
                        6: "MiSansRCF",
                        16: "MiSans RC F",
                        17: "Regular",
                    }
                    name_tbl.names = [
                        r for r in name_tbl.names
                        if r.nameID in vals and r.platformID == 3 and r.platEncID == 1 and r.langID == 0x409
                    ]
                    for nid, val in vals.items():
                        name_tbl.setName(val, nid, 3, 1, 0x409)

                    addOpenTypeFeaturesFromString(inst, fea_code)

                    m_path = os.path.join(tmpdir, f"master_{int(mi_wght)}_{int(mi_wdth)}_{int(mi_hght)}.ttf")
                    inst.save(m_path)
                    inst.close()

                    sd = SourceDescriptor()
                    sd.path = m_path
                    sd.location = {"Weight": mi_wght, "Width": mi_wdth, "Height": mi_hght}
                    ds.addSource(sd)

        vf, _, _ = varlib_build(ds)
        for drop_tbl in ("HVAR", "MVAR"):
            if drop_tbl in vf:
                del vf[drop_tbl]
        vf["hhea"].ascent = 753
        vf["hhea"].descent = -4147
        vf["OS/2"].sTypoAscender = 753
        vf["OS/2"].sTypoDescender = -4147
        vf["OS/2"].usWinAscent = 753
        vf["OS/2"].usWinDescent = 4147
        out_path = os.path.join(OUT, "MiSansRCF.ttf")
        vf.save(out_path)
        vf.close()

    # Verify synthesized VF
    with TTFont(out_path) as vf_chk:
        vf_cmap = vf_chk.getBestCmap()
        assert vf_cmap.get(0x20) == "space", f"bad space cmap: {vf_cmap.get(0x20)}"
        assert vf_cmap.get(0x3A) == "colon", f"bad colon cmap: {vf_cmap.get(0x3A)}"
        for idx_d, d in enumerate(digits):
            assert vf_cmap.get(0x30 + idx_d) == d, f"bad digit cmap {idx_d}: {vf_cmap.get(0x30 + idx_d)}"
    for coords in [
        {"wght": 455, "wdth": 10, "HGHT": 10},
        {"wght": 455, "wdth": 100, "HGHT": 10},
        {"wght": 455, "wdth": 10, "HGHT": 100},
        {"wght": 150, "wdth": 10, "HGHT": 10},
        {"wght": 700, "wdth": 10, "HGHT": 10},
    ]:
        chk = instantiateVariableFont(TTFont(out_path), coords, inplace=True)
        for gn in ("zero", "one", "eight", "colon", "colon.ss01", "zero.tf", "one.tf"):
            g = chk["glyf"][gn]
            w, _ = chk["hmtx"][gn]
            assert hasattr(g, "xMin"), f"empty {gn} at {coords}"
        z = chk["glyf"]["zero"]
        c = chk["glyf"]["colon"]
        print(f"[MiSansRCF verify] {coords} -> zero adv={chk['hmtx']['zero'][0]} bbox=({z.xMin},{z.yMin},{z.xMax},{z.yMax}) colon=({c.xMin},{c.yMin},{c.xMax},{c.yMax})")
        chk.close()
    print("saved", out_path, os.path.getsize(out_path), sha256(out_path))


def build_android_clock_sfpro():
    """Synthesize SF Pro Display tabular-numeral (tnum) AndroidClock.ttf."""
    sf_src = os.path.join(SRC, "sfpro", "SF-Pro.ttf")
    digits = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    sf = instantiateVariableFont(
        TTFont(sf_src),
        {"opsz": 28.0, "wght": 300.0, "wdth": 100.0},
        inplace=False,
    )
    opts = Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = False
    opts.recalc_bounds = True
    opts.recalc_timestamp = False
    subsetter = Subsetter(options=opts)
    subsetter.populate(
        glyphs=[".notdef", "space", "colon", "colon.uc"] + [f"{d}.tnum" for d in digits],
        unicodes=[0x20, 0x3A],
    )
    subsetter.subset(sf)

    # Remap ASCII '0'..'9' directly to tabular glyphs (*.tnum) and ':' to colon.uc
    mapping = {0x20: "space", 0x3A: "colon.uc"}
    for idx_d, d in enumerate(digits):
        mapping[0x30 + idx_d] = f"{d}.tnum"
    cmap_tbl = newTable("cmap")
    cmap_tbl.tableVersion = 0
    st4 = CmapSubtable.newSubtable(4)
    st4.platformID = 3
    st4.platEncID = 1
    st4.language = 0
    st4.cmap = dict(mapping)
    st12 = CmapSubtable.newSubtable(12)
    st12.platformID = 0
    st12.platEncID = 4
    st12.language = 0
    st12.cmap = dict(mapping)
    cmap_tbl.tables = [st4, st12]
    sf["cmap"] = cmap_tbl

    sf["hhea"].ascent = 2146
    sf["hhea"].descent = -555
    sf["OS/2"].sTypoAscender = 2146
    sf["OS/2"].sTypoDescender = -555
    sf["OS/2"].usWinAscent = 2146
    sf["OS/2"].usWinDescent = 555
    sf["OS/2"].usWeightClass = 400

    name_tbl = sf["name"]
    vals = {
        1: "Android Clock",
        2: "Regular",
        3: "1.000;AndroidClock;SFProDisplay",
        4: "Android Clock",
        5: "Version 1.000",
        6: "AndroidClock",
        16: "Android Clock",
        17: "Regular",
    }
    name_tbl.names = [
        r for r in name_tbl.names
        if r.nameID in vals and r.platformID == 3 and r.platEncID == 1 and r.langID == 0x409
    ]
    for nid, val in vals.items():
        name_tbl.setName(val, nid, 3, 1, 0x409)

    out_path = os.path.join(OUT, "AndroidClock.ttf")
    sf.save(out_path)
    sf.close()
    with TTFont(out_path, lazy=True) as chk:
        cm = chk.getBestCmap()
        advs = {chk["hmtx"][cm[0x30 + i]][0] for i in range(10)}
        assert len(advs) == 1, f"AndroidClock tnum widths not uniform: {advs}"
        print("saved", out_path, os.path.getsize(out_path), f"tnum_adv={advs}", sha256(out_path))


def prepare_sfmono():
    """Copy official Apple SF Mono OTF weights into build/fonts."""
    mono_src = os.path.join(SRC, "sfmono")
    mapping = [
        ("SF-Mono-Regular.otf", "SFMono-Regular.otf"),
        ("SF-Mono-Medium.otf", "SFMono-Medium.otf"),
        ("SF-Mono-Semibold.otf", "SFMono-Semibold.otf"),
        ("SF-Mono-Bold.otf", "SFMono-Bold.otf"),
    ]
    for src_name, dst_name in mapping:
        s = os.path.join(mono_src, src_name)
        d = os.path.join(OUT, dst_name)
        if not os.path.isfile(s):
            raise SystemExit(f"missing SF Mono source: {s}")
        shutil.copy2(s, d)
        print("saved", d, os.path.getsize(d), sha256(d))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--clock-only", action="store_true", help="Only build MiSansRCF.ttf lockscreen clock font")
    args = parser.parse_args()
    if args.clock_only:
        build_lockscreen_clock_sfpro()
        return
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

    # SF Pro: preserve variable opsz (17..28, default=17), wght (1..1000), and wdth (30..150)
    sf_src = os.path.join(SRC, "sfpro", "SF-Pro.ttf")
    sf = TTFont(sf_src)
    describe(sf, "SF Pro before")
    sf = instantiateVariableFont(sf, {"opsz": (17.0, 17.0, 28.0)}, inplace=False)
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
    build_lockscreen_clock_sfpro()
    build_android_clock_sfpro()
    prepare_sfmono()


if __name__ == "__main__":
    main()
