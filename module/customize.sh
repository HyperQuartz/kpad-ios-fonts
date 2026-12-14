#!/system/bin/sh
# KernelSU extracts module files with mode 0644; boot scripts must be executable.
chmod 0755 "$MODPATH/post-fs-data.sh" "$MODPATH/uninstall.sh" "$MODPATH/bin/kpad_xml_patcher" 2>/dev/null
