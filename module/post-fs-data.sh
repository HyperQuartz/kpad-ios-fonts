#!/system/bin/sh
# iPadOS fonts for HyperOS 4: SF Pro Text VF (Latin, wght+wdth) + PingFang SC (7 static weights 200-900).
# Uses tmpfs Magic Mount on /product/fonts and mirrors symlinks into /system/fonts for Skia/Flutter.
MODDIR=${0%/*}
PUB=/data/fonts_public
OVL=$PUB/product_fonts
LOG=/data/local/tmp/kpad_ios_fonts_boot.log
STAMP=$PUB/.staged_prop

if [ -f "$LOG" ] && [ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 32768 ]; then
    mv -f "$LOG" "${LOG}.prev" 2>/dev/null
fi
exec >> "$LOG" 2>&1
echo "=== kpad_ios_fonts $(date) ==="

mkdir -p "$PUB" "$OVL"
chmod 0755 "$PUB" "$OVL"
chcon u:object_r:theme_data_file:s0 "$PUB" 2>/dev/null
chcon u:object_r:system_file:s0 "$OVL" 2>/dev/null || chcon u:object_r:theme_data_file:s0 "$OVL" 2>/dev/null

install_file() {
    src="$1"
    dst="$2"
    label="$3"
    [ -f "$src" ] || { echo "missing source: $src"; return 1; }
    if [ -f "$dst" ] && cmp -s "$src" "$dst"; then
        chcon "u:object_r:${label}:s0" "$dst" 2>/dev/null
        return 0
    fi
    rm -f "$dst"
    cp -f "$src" "$dst" || return 1
    chmod 0644 "$dst"
    chcon "u:object_r:${label}:s0" "$dst" 2>/dev/null || chcon u:object_r:theme_data_file:s0 "$dst" 2>/dev/null
    return 0
}

valid_font() {
    src="$1"
    [ -f "$src" ] || return 1
    size=$(wc -c < "$src")
    [ "$size" -gt 1000000 ] || return 1
    magic=$(od -An -tx1 -N4 "$src" | tr -d ' \n')
    case "$magic" in
        00010000|4f54544f|74727565) return 0 ;;
        *) return 1 ;;
    esac
}

FONT_WEIGHTS="Thin Light Regular Medium Semibold Bold Heavy"
XML_FILES="hyper_fonts.xml hyper_font_fallback.xml miui_fonts.xml miui_font_fallback.xml mi_fonts_customization.xml misans_variable_fonts.xml"

NEED_STAGE=0
if [ ! -f "$STAMP" ] || ! cmp -s "$MODDIR/module.prop" "$STAMP"; then
    NEED_STAGE=1
fi
if [ "$NEED_STAGE" -eq 0 ]; then
    [ -s "$OVL/SFProText-VF.ttf" ] && [ -s "$OVL/MiSansVF.ttf" ] || NEED_STAGE=1
    for wname in $FONT_WEIGHTS; do
        [ -s "$OVL/PingFangSC-${wname}.ttf" ] || { NEED_STAGE=1; break; }
    done
    for xfile in $XML_FILES; do
        [ -s "$PUB/$xfile" ] || { NEED_STAGE=1; break; }
    done
fi

OVL_READY=1
if [ "$NEED_STAGE" -eq 1 ]; then
    # Clean obsolete v1.0/v1.1 font files left directly in $PUB
    rm -f "$PUB"/*.ttf 2>/dev/null

    if valid_font "$MODDIR/files/fonts/SFProText-VF.ttf"; then
        if install_file "$MODDIR/files/fonts/SFProText-VF.ttf" "$OVL/SFProText-VF.ttf" system_file; then
            rm -f "$OVL/MiSansVF.ttf"
            ln "$OVL/SFProText-VF.ttf" "$OVL/MiSansVF.ttf" 2>/dev/null || \
                install_file "$MODDIR/files/fonts/SFProText-VF.ttf" "$OVL/MiSansVF.ttf" system_file || OVL_READY=0
        else
            OVL_READY=0
        fi
    else
        echo "missing/invalid font: SFProText-VF.ttf"
        OVL_READY=0
    fi

    for wname in $FONT_WEIGHTS; do
        f="PingFangSC-${wname}.ttf"
        if valid_font "$MODDIR/files/fonts/$f"; then
            install_file "$MODDIR/files/fonts/$f" "$OVL/$f" system_file || OVL_READY=0
        else
            echo "missing/invalid font: $f"
            OVL_READY=0
        fi
    done

    for xfile in $XML_FILES; do
        src="$MODDIR/files/etc/$xfile"
        if [ -f "$src" ] && head -c 64 "$src" | grep -q '<'; then
            install_file "$src" "$PUB/$xfile" system_file || OVL_READY=0
        else
            echo "missing/bad xml: $src"
            OVL_READY=0
        fi
    done

    if [ "$OVL_READY" -eq 1 ]; then
        cp -f "$MODDIR/module.prop" "$STAMP" 2>/dev/null
        chmod 0644 "$STAMP" 2>/dev/null
    fi
    echo "staged fonts+xmls ready=$OVL_READY"
else
    echo "stage stamp matched; fast-boot"
fi

make_private() {
    if [ -x /data/adb/ksu/bin/busybox ]; then
        /data/adb/ksu/bin/busybox mount --make-private "$1"
    else
        mount --make-private "$1" 2>/dev/null || mount -o private "$1"
    fi
}

MNT_OK=0
MIRROR=/dev/.kpad_pf_orig
if [ "$OVL_READY" -eq 1 ]; then
    rm -rf "$MIRROR" 2>/dev/null
    mkdir -p "$MIRROR"
    if mount --rbind /product/fonts "$MIRROR" 2>/dev/null || mount --bind /product/fonts "$MIRROR"; then
        make_private "$MIRROR"
        priv_rc=$?
        if [ "$priv_rc" -eq 0 ] && mount -t tmpfs -o mode=0755,size=16m tmpfs /product/fonts; then
            chcon u:object_r:system_file:s0 /product/fonts 2>/dev/null
            for f in "$MIRROR"/*; do
                [ -e "$f" ] || [ -L "$f" ] || continue
                base=${f##*/}
                [ "$base" = "MiSansVF.ttf" ] && continue
                if [ -L "$f" ]; then
                    ln -s "$(readlink "$f")" "/product/fonts/$base"
                    chcon -h u:object_r:system_file:s0 "/product/fonts/$base" 2>/dev/null
                elif [ -d "$f" ]; then
                    mkdir -p "/product/fonts/$base"
                    chmod 0755 "/product/fonts/$base"
                    chcon u:object_r:system_file:s0 "/product/fonts/$base" 2>/dev/null
                    mount --rbind "$f" "/product/fonts/$base" 2>/dev/null || mount --bind "$f" "/product/fonts/$base"
                else
                    touch "/product/fonts/$base"
                    chmod 0644 "/product/fonts/$base"
                    chcon u:object_r:system_file:s0 "/product/fonts/$base" 2>/dev/null
                    mount --bind "$f" "/product/fonts/$base"
                fi
            done
            for f in SFProText-VF.ttf MiSansVF.ttf PingFangSC-Thin.ttf PingFangSC-Light.ttf PingFangSC-Regular.ttf PingFangSC-Medium.ttf PingFangSC-Semibold.ttf PingFangSC-Bold.ttf PingFangSC-Heavy.ttf; do
                touch "/product/fonts/$f"
                chmod 0644 "/product/fonts/$f"
                chcon u:object_r:system_file:s0 "/product/fonts/$f" 2>/dev/null
                mount --bind "$OVL/$f" "/product/fonts/$f"
            done
            umount -l "$MIRROR" 2>/dev/null
            rmdir "$MIRROR" 2>/dev/null
            mount -o remount,ro /product/fonts 2>/dev/null
            if [ -s /product/fonts/SFProText-VF.ttf ] && [ -s /product/fonts/PingFangSC-Regular.ttf ] && [ -s /product/fonts/MiSansArabicVF.ttf ]; then
                MNT_OK=1
                echo "tmpfs magic-mount /product/fonts ok"
            fi
        else
            echo "tmpfs mount failed priv_rc=$priv_rc"
            umount -l "$MIRROR" 2>/dev/null
            rmdir "$MIRROR" 2>/dev/null
        fi
    fi
fi

if [ "$MNT_OK" -ne 1 ]; then
    echo "ERROR: magic-mount /product/fonts failed; keeping stock fonts untouched"
    exit 0
fi

# Mirror /system/fonts with tmpfs Magic Mount so Skia/Flutter resolves SFProText-VF.ttf
# and PingFangSC-*.ttf under /system/fonts/ (matching stock /system/fonts/MiSans*.ttf symlinks).
SMNT_OK=0
SMIRROR=/dev/.kpad_sf_orig
rm -rf "$SMIRROR" 2>/dev/null
mkdir -p "$SMIRROR"
if mount --rbind /system/fonts "$SMIRROR" 2>/dev/null || mount --bind /system/fonts "$SMIRROR"; then
    make_private "$SMIRROR"
    spriv_rc=$?
    if [ "$spriv_rc" -eq 0 ] && mount -t tmpfs -o mode=0755,size=16m tmpfs /system/fonts; then
        chcon u:object_r:system_file:s0 /system/fonts 2>/dev/null
        for f in "$SMIRROR"/*; do
            [ -e "$f" ] || [ -L "$f" ] || continue
            base=${f##*/}
            if [ -L "$f" ]; then
                ln -s "$(readlink "$f")" "/system/fonts/$base"
                chcon -h u:object_r:system_file:s0 "/system/fonts/$base" 2>/dev/null
            elif [ -d "$f" ]; then
                mkdir -p "/system/fonts/$base"
                chmod 0755 "/system/fonts/$base"
                chcon u:object_r:system_file:s0 "/system/fonts/$base" 2>/dev/null
                mount --rbind "$f" "/system/fonts/$base" 2>/dev/null || mount --bind "$f" "/system/fonts/$base"
            else
                touch "/system/fonts/$base"
                chmod 0644 "/system/fonts/$base"
                chcon u:object_r:system_file:s0 "/system/fonts/$base" 2>/dev/null
                mount --bind "$f" "/system/fonts/$base"
            fi
        done
        for f in SFProText-VF.ttf PingFangSC-Thin.ttf PingFangSC-Light.ttf PingFangSC-Regular.ttf PingFangSC-Medium.ttf PingFangSC-Semibold.ttf PingFangSC-Bold.ttf PingFangSC-Heavy.ttf; do
            rm -f "/system/fonts/$f"
            ln -s "/product/fonts/$f" "/system/fonts/$f"
            chcon -h u:object_r:system_file:s0 "/system/fonts/$f" 2>/dev/null
        done
        umount -l "$SMIRROR" 2>/dev/null
        rmdir "$SMIRROR" 2>/dev/null
        mount -o remount,ro /system/fonts 2>/dev/null
        if [ -s /system/fonts/SFProText-VF.ttf ] && [ -s /system/fonts/PingFangSC-Semibold.ttf ] && [ -s /system/fonts/Roboto-Regular.ttf ] && [ -L /system/fonts/MiSansVF.ttf ]; then
            SMNT_OK=1
            echo "tmpfs magic-mount /system/fonts ok"
        fi
    else
        echo "tmpfs /system/fonts mount failed spriv_rc=$spriv_rc"
        umount -l "$SMIRROR" 2>/dev/null
        rmdir "$SMIRROR" 2>/dev/null
    fi
fi

if [ "$SMNT_OK" -ne 1 ]; then
    echo "ERROR: magic-mount /system/fonts failed; rolling back /product/fonts"
    umount -l /product/fonts 2>/dev/null
    exit 0
fi

# Font configuration XMLs: system_ext (authoritative) and product (locale configs).
for pair in \
    "/system_ext/etc/hyper_fonts.xml:hyper_fonts.xml" \
    "/system_ext/etc/hyper_font_fallback.xml:hyper_font_fallback.xml" \
    "/system_ext/etc/miui_fonts.xml:miui_fonts.xml" \
    "/system_ext/etc/miui_font_fallback.xml:miui_font_fallback.xml" \
    "/product/etc/mi_fonts_customization.xml:mi_fonts_customization.xml" \
    "/product/etc/misans_variable_fonts.xml:misans_variable_fonts.xml"
do
    target=${pair%%:*}
    file=${pair##*:}
    if [ -e "$target" ] && [ -f "$PUB/$file" ]; then
        mount --bind "$PUB/$file" "$target"
        echo "xml bind $target rc=$?"
    else
        echo "missing target or staged xml: $target"
    fi
done

# Keep MIUI's theme symlink chain pointing at the patched system_ext XMLs.
T=/data/system/fonts/theme_webview
mkdir -p "$T"
chmod 0755 "$T"
chcon u:object_r:theme_data_file:s0 "$T" 2>/dev/null
for pair in "fonts.xml:hyper_fonts.xml" "font_fallback.xml:hyper_font_fallback.xml"
do
    name=${pair%%:*}
    target=/system_ext/etc/${pair##*:}
    if [ ! -L "$T/$name" ] || [ "$(readlink "$T/$name")" != "$target" ]; then
        rm -f "$T/$name"
        ln -s "$target" "$T/$name"
        chcon u:object_r:theme_data_file:s0 "$T/$name" 2>/dev/null
    fi
done
echo "theme symlinks ready"

# If a theme font was selected, keep its real files on the iOS font as well.
TD=/data/system/theme/fonts
if [ -d "$TD" ] && [ -f "$OVL/PingFangSC-Regular.ttf" ]; then
    for f in "$TD"/*; do
        [ -f "$f" ] && [ ! -L "$f" ] || continue
        mount --bind "$OVL/PingFangSC-Regular.ttf" "$f"
        echo "theme font bind $f rc=$?"
    done
fi

echo "=== done ==="
