#!/system/bin/sh
# iPadOS fonts for HyperOS 4: SF Pro Text VF (Latin) + classic PingFang SC (4 static weights).
# Everything is bind-mounted from /data; the system partitions are never written.
MODDIR=${0%/*}
PUB=/data/fonts_public
LOG=/data/local/tmp/kpad_ios_fonts_boot.log
exec >> "$LOG" 2>&1
echo "=== kpad_ios_fonts $(date) ==="

mkdir -p "$PUB"
chmod 0755 "$PUB"
chcon u:object_r:theme_data_file:s0 "$PUB" 2>/dev/null

install_file() {
    src="$1"
    dst="$2"
    label="$3"
    [ -f "$src" ] || { echo "missing source: $src"; return 1; }
    if [ -f "$dst" ] && cmp -s "$src" "$dst"; then
        return 0
    fi
    rm -f "$dst"
    cp -f "$src" "$dst" || return 1
    chmod 0644 "$dst"
    chcon "u:object_r:${label}:s0" "$dst" 2>/dev/null
    return 0
}

# Font files.  MiSansVF_Overlay.ttf and MiSansVF.ttf are symlinks to
# /product/fonts/MiSansVF.ttf, so one bind covers the primary sans-serif family.
# Chinese uses classic PingFang SC on four otherwise-unused /system/fonts slots.
for pair in \
    "/product/fonts/MiSansVF.ttf:SFProText-VF.ttf" \
    "/product/fonts/MiSansLaoVF.ttf:PingFangSC-Light.ttf" \
    "/product/fonts/MiSansLatinVF.ttf:PingFangSC-Regular.ttf" \
    "/system/fonts/AndroidClock.ttf:PingFangSC-Medium.ttf" \
    "/system/fonts/RobotoStatic-Regular.ttf:PingFangSC-Semibold.ttf"
do
    target=${pair%%:*}
    file=${pair##*:}
    src="$MODDIR/files/fonts/$file"
    [ -f "$src" ] || { echo "missing font: $src"; continue; }
    size=$(wc -c < "$src")
    [ "$size" -gt 1000000 ] || { echo "font too small: $src ($size)"; continue; }
    magic=$(od -An -tx1 -N4 "$src" | tr -d ' \n')
    case "$magic" in
        00010000|4f54544f|74727565) ;;
        *) echo "bad font magic: $src ($magic)"; continue ;;
    esac
    install_file "$src" "$PUB/$file" theme_data_file || continue
    if [ -e "$target" ]; then
        mount --bind "$PUB/$file" "$target"
        echo "font bind $target rc=$?"
    else
        echo "missing target: $target"
    fi
done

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
    src="$MODDIR/files/etc/$file"
    [ -f "$src" ] || { echo "missing xml: $src"; continue; }
    head -c 64 "$src" | grep -q '<' || { echo "bad xml: $src"; continue; }
    install_file "$src" "$PUB/$file" system_file || continue
    if [ -e "$target" ]; then
        mount --bind "$PUB/$file" "$target"
        echo "xml bind $target rc=$?"
    else
        echo "missing target: $target"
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
if [ -d "$TD" ] && [ -f "$PUB/PingFangSC-Regular.ttf" ]; then
    for f in "$TD"/*; do
        [ -f "$f" ] && [ ! -L "$f" ] || continue
        mount --bind "$PUB/PingFangSC-Regular.ttf" "$f"
        echo "theme font bind $f rc=$?"
    done
fi

echo "=== done ==="
