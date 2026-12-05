#!/system/bin/sh
# Restore MIUI's original theme symlinks and clear the /data staging area.
# The bind mounts themselves disappear on the next reboot.
T=/data/system/fonts/theme_webview
mkdir -p "$T"
rm -f "$T/fonts.xml" "$T/font_fallback.xml"
ln -s /system_ext/etc/hyper_fonts.xml "$T/fonts.xml"
ln -s /system_ext/etc/hyper_font_fallback.xml "$T/font_fallback.xml"
chmod 0755 "$T"
chcon u:object_r:theme_data_file:s0 "$T" "$T/fonts.xml" "$T/font_fallback.xml" 2>/dev/null

rm -f /data/fonts_public/product_fonts/* 2>/dev/null
rmdir /data/fonts_public/product_fonts 2>/dev/null
rm -f /data/fonts_public/.staged_prop /data/fonts_public/* 2>/dev/null
rmdir /data/fonts_public 2>/dev/null
rm -f /data/local/tmp/kpad_ios_fonts_boot.log /data/local/tmp/kpad_ios_fonts_boot.log.prev 2>/dev/null
exit 0
