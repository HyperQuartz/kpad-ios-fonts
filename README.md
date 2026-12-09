<div align="center">

# kpad-ios-fonts

**REDMI K Pad 2（HyperOS 4 / Android 16）iPadOS 系统级字体改造模块**

西文与数字采用 **SF Pro Text VF**（保留 `wght` + `wdth`），中文采用 **苹方 SC**（`200–900` 全 7 档字重），通过 `tmpfs` Magic Mount 无劫持注入 `/product/fonts`，原生适配 Android 视图、WebView 与 HyperOS 桌面（Flutter/Skia）。

![Version](https://img.shields.io/badge/version-v2.0.0-blue)
![Platform](https://img.shields.io/badge/HyperOS-4%20(Android%2016)-orange)
![Mount](https://img.shields.io/badge/Systemless-tmpfs%20magic--mount-green)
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
- **西文 & 数字**：使用从可变字体提取的 **SF Pro Text VF**（固定 `opsz=17`，保留 `wght` 字重轴与 `wdth` 字宽轴，并剔除 PUA SF Symbols 图标字形使 `head` 纵向边界比收敛至 `1.256`，避免通知中心/控制中心时间行框溢出），覆盖 `sans-serif`、`sans-serif-condensed` 等西文主字体族（保留 `sans-serif-condensed` 的 `wdth` 压缩轴）。
- **中文（简体）**：使用 **苹方 SC** 全 7 档静态字重（`200–900`），并统一校准 `OS/2.fsSelection` 与 `head.macStyle`：
  - `Thin (200)` · `Light (300)` · `Regular (400)` · `Medium (500)` · `Semibold (600)` · `Bold (700)` · `Heavy (900)`

### 2. 彻底解决 Flutter / Skia（HyperOS 桌面与 MIUIX）回退问题
HyperOS 4 桌面与部分系统应用直接通过 Skia 按名称查找 `MiSans` 及 `mipro-*`，普通换字体模块常在桌面失效。本项目实现了完整穿透：
- **字体元数据重命名**：用 `fontTools` 统一改写内部 `name` 表（`Family=MiSans`、`PostScript=MiSansVF`）与 `OS/2` / `head` 字重标志位，使 Flutter 引擎准确命中。
- **真实 `<family>` 补齐**：修补 `hyper_fonts.xml`、`miui_fonts.xml` 等 6 份系统配置，将 `MiSans`、`mipro-regular`、`mipro-medium`、`mipro-demibold`、`mipro-semibold`、`mipro-bold` 与 `miuiex` 字重全部补齐为真实 `<family>`，避免 Skia 回退到 Noto Sans。

### 3. 零槽位劫持与 Systemless 挂载
- **不改系统分区**：通过 `post-fs-data.sh` 使用 `tmpfs` Magic Mount 接管 `/product/fonts/`（避免 `/data` fscrypt 下 `overlayfs` 报 `EINVAL`），并将修补后的 XML 挂载到 `/system_ext/etc/` 与 `/product/etc/`。
- **零冷门槽位劫持**：`v1.2.0` 起直接使用独立文件名 `PingFangSC-*.ttf` 与 `SFProText-VF.ttf`，不再借用 `MiSansLaoVF.ttf`、`AndroidClock.ttf` 或 `RobotoStatic-Regular.ttf` 等系统槽位。
- **v2.0.0 挂载安全加固**：`post-fs-data.sh` 采用递归 `mount --rbind` 与 `[ -s ]` 非空文件校验，防止多模块同时挂载时出现 0 字节文件失效。

### 4. WebView 与主题链兼容
- 自动修正 `/data/system/fonts/theme_webview/` 软链指向修补后的 `hyper_fonts.xml` / `hyper_font_fallback.xml`，确保系统 WebView 与内置浏览器同步生效。
- 附带 [testweb/test.html](testweb/test.html)，可直观验证 `300–700` 各字重在中英文混排下的渲染表现。

---

## 📦 安装使用

前往 [Releases (v2.0.0)](https://github.com/MakeHyperLikeIos/kpad-ios-fonts/releases/tag/v2.0.0) 下载 `kpad-ios-fonts-v2.0.0.zip` 与 `install.sh`：

- **方式一：电脑端一键刷入**（需连接 `adb` 且已授权 Root）
  ```bash
  bash install.sh
  ```
- **方式二：手机端直接刷入**
  在 SukiSU / KernelSU 管理器中直接安装 `kpad-ios-fonts-v2.0.0.zip` 并重启，或命令行执行：
  ```sh
  /data/adb/ksud module install /sdcard/Download/kpad-ios-fonts-v2.0.0.zip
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

## 🧩 MakeHyperLikeIos 全家桶联动生态

本系列共 5 个原生模块专为 **REDMI K Pad 2（HyperOS 4 / Android 16）** 协同设计，互不冲突；可前往组织主页 [MakeHyperLikeIos/.github](https://github.com/MakeHyperLikeIos/.github) 使用 `install-all.sh` 一键联装：

| 模块 | 版本 | 负责范围与联动说明 |
|---|---|---|
| [kpad-ipados-grid](https://github.com/MakeHyperLikeIos/kpad-ipados-grid) | `v2.0.0` | 横屏 `6×5` 居中收拢、竖屏 `5×6`、Dock 高度/间距/同心圆角、抽屉箭头隐藏、标签 `12 dp / w600` |
| [kpad-ios-glass](https://github.com/MakeHyperLikeIos/kpad-ios-glass) | `v2.0.0` | iPadOS 26 Liquid Glass 原生着色器（锁屏/控制中心/通知中心 HWUI + 桌面 Dock/文件夹 HyOS Vulkan） |
| **[kpad-ios-fonts](https://github.com/MakeHyperLikeIos/kpad-ios-fonts)** | `v2.0.0` | **（当前仓库）** SF Pro Text VF + 苹方 SC 全 7 档字重（为 `grid` 桌面标签与 `statusbar` 时间提供 `Semibold 600` 字体源） |
| [kpad-ios-statusbar](https://github.com/MakeHyperLikeIos/kpad-ios-statusbar) | `v2.0.0` | iOS 圆角胶囊电池 + 115 个同轴 SF Symbols 状态栏图标 + `Semibold 600` 时钟/日期 |
| [kpad-wallpaper-crop](https://github.com/MakeHyperLikeIos/kpad-wallpaper-crop) | `v2.0.0` | 竖屏 `1880×3008` 原生分辨率壁纸、横竖屏独立焦点/缩放与 `12 ms` 旋转零跳变 |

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
   输出产物位于 `dist/kpad-ios-fonts-v2.0.0.zip`。
