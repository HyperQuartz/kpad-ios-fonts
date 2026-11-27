<div align="center">

# kpad-ios-fonts

**REDMI K Pad 2（HyperOS 4 / Android 16）iPadOS 系统级字体改造模块**

西文与数字采用 **SF Pro Text VF**，中文采用 **经典苹方 SC**（4 静态字重），全量通过 Systemless `bind mount` 注入，原生适配 Android 视图、WebView 与 HyperOS 桌面（Flutter/Skia）。

![Version](https://img.shields.io/badge/version-v1.0.0-blue)
![Platform](https://img.shields.io/badge/HyperOS-4%20(Android%2016)-orange)
![Mount](https://img.shields.io/badge/Systemless-bind%20mount-green)
![Root](https://img.shields.io/badge/Root-SukiSU%20%2F%20KernelSU-lightgrey)

</div>

---

## 📱 目标设备与适配环境

| 项目 | 实测规格 / 版本 |
|---|---|
| **目标机型** | **REDMI K Pad 2**（型号 `26048RP6AC`，代号 `yili`） |
| **屏幕参数** | `3008 × 1880`（横屏）/ `1880 × 3008`（竖屏），`403 ppi` |
| **系统版本** | `HyperOS 4.0.4.0.XAKCNXM.D02` · `Android 16`（SDK 36）· 内核 `6.12.69-android16` |
| **Root 环境** | `SukiSU v3.0.0 (LKM)`（无 Xposed 依赖） |
| **联动模块** | 推荐搭配 [kpad-ipados-grid](https://github.com/MakeHyperLikeIos/kpad-ipados-grid)（桌面标签 `12.0 dp / w600 Semibold` 将直接命中本模块的苹方 Semibold 与 SF Pro Text） |

---

## ✨ 已实现功能

### 1. 中英混排双字体精确配对
- **西文 & 数字**：使用从可变字体提取并固定轴值的 **SF Pro Text VF**（`wdth=100, opsz=17`，保留 `wght` 字重轴），覆盖 `sans-serif`、`sans-serif-condensed` 等西文主字体族。
- **中文（简体）**：使用 **经典苹方 SC** 四个独立静态字重，提供清晰干净的笔画层次：
  - `Light (300)` · `Regular (400)` · `Medium (500)` · `Semibold (600)`

### 2. 彻底解决 Flutter / Skia（HyperOS 桌面与 MIUIX）回退问题
HyperOS 4 桌面与部分系统应用直接通过 Skia 按名称查找 `MiSans` 及 `mipro-*`，普通换字体模块常在桌面失效。本项目实现了完整穿透：
- **字体元数据重命名**：用 `fontTools` 统一改写内部 `name` 表（`Family=MiSans`、`PostScript=MiSansVF`）与 `OS/2` 字重标志位，使 Flutter 引擎准确命中。
- **真实 `<family>` 补齐**：修补 `hyper_fonts.xml`、`miui_fonts.xml` 等 6 份系统配置，将原先仅作为 `<alias>` 的 `MiSans`、`mipro-regular`、`mipro-medium`、`mipro-demibold`、`mipro-semibold` 全部补齐为真实 `<family>`，避免 Skia 回退到 Noto Sans。

### 3. 全量 Systemless 挂载与无损还原
- **不改系统分区**：通过 `post-fs-data.sh` 将字体和 XML 复制到 `/data/fonts_public/`，使用 `mount --bind` 接管 `/product/fonts/`、`/system/fonts/`、`/system_ext/etc/` 与 `/product/etc/`。
- **冷门安全槽位复用**：仅占用系统中实际未被引用的字体槽位，不破坏其它语种回退。
- **一键无痕卸载**：禁用或卸载模块并重启后，`uninstall.sh` 自动清理暂存区并恢复 `/data/system/fonts/theme_webview/` 主题软链，系统完整还原为原厂 MiSans。

### 4. WebView 与主题链兼容
- 自动修正 `/data/system/fonts/theme_webview/` 软链指向修补后的 `hyper_fonts.xml` / `hyper_font_fallback.xml`，确保系统 WebView 与内置浏览器同步生效。
- 附带 [testweb/test.html](testweb/test.html)，可直观验证 `300–700` 各字重在中英文混排下的渲染表现。

---

## 📦 安装使用

前往 [Releases (v1.0.0)](https://github.com/MakeHyperLikeIos/kpad-ios-fonts/releases/tag/v1.0.0) 下载 `kpad-ios-fonts-v1.0.0.zip` 与 `install.sh`：

- **方式一：电脑端一键刷入**（需连接 `adb` 且已授权 Root）
  ```bash
  bash install.sh
  ```
- **方式二：手机端直接刷入**
  在 SukiSU / KernelSU 管理器中直接安装 `kpad-ios-fonts-v1.0.0.zip` 并重启，或命令行执行：
  ```sh
  /data/adb/ksud module install /sdcard/Download/kpad-ios-fonts-v1.0.0.zip
  reboot
  ```

---

## 🔍 生效验证

重启后可通过以下命令检查挂载与进程映射：

```sh
adb shell "cat /data/local/tmp/kpad_ios_fonts_boot.log"          # 所有 font bind / xml bind 应为 rc=0
adb shell "grep -c 'family name=\"mipro-' /system_ext/etc/hyper_fonts.xml"   # 应输出 4
```

---

## 📂 目录结构与文档

```text
module/              KernelSU / SukiSU 模块定义（module.prop、customize.sh、post-fs-data.sh、uninstall.sh）
etc/                 已修补完成的 6 份 HyperOS 4 字体配置 XML
scripts/             字体轴提取与元数据修补、XML 修补、打包与一键安装脚本
docs/EXPERIENCE.md   HyperOS 4 字体机制完整逆向过程、验证方法与踩坑总结
testweb/test.html    WebView 300–700 字重渲染验证页面
```

- 完整逆向记录与问题排查见：[docs/EXPERIENCE.md](docs/EXPERIENCE.md)

---

## 🛠️ 从源码自行构建（需自备字体）

仓库源码本身不包含苹果字体二进制文件，如需自行重打包：

1. 将字体放入 `src/sfpro/SF-Pro.ttf` 与 `src/pingfang-classic/PingFangSC-{Light,Regular,Medium,Semibold}.ttf`。
2. 确保设备原始 XML 位于 `backup-*/xml/`（或直接使用仓库内已生成好的 `etc/*.xml`）。
3. 运行构建与打包脚本（依赖 Python `fontTools`）：
   ```bash
   python scripts/prepare_fonts.py
   python scripts/prepare_classic_pingfang.py
   python scripts/patch_xmls.py
   python scripts/build_zip.py
   ```
   输出产物位于 `dist/kpad-ios-fonts-v1.0.0.zip`。
