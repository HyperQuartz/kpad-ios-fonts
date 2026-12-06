# K Pad 2 iPadOS 字体改造：经验过程总结

2026-11-24 在 REDMI K Pad 2（HyperOS 4）上给系统换 iPadOS 字体（西文 SF Pro Text、中文经典苹方）的全过程，连同它牵出的桌面布局问题，以及当晚系统桌面更新造成的网格模块失效。

本文写于 2026-11-27，设备状态截至 2026-11-24 19:35，之后没有再连过设备。

写法约定：

- **已验证**：有设备读数或截图支撑。
- **推断**：对现象的解释，没有单独验证。
- **未解决**：集中在第 14 节。
- 6×5 桌面网格模块（`kpad_ipados_grid`）本身的逆向过程见 `kpad-ipados-grid/docs/FINDINGS.md`。本文只写它和字体交叉的部分，以及 11-24 晚上的新情况。

## 1. 结论速览

| 事项 | 状态 |
|---|---|
| 字体模块 `kpad_ios_fonts` | 已安装并生效。西文 SF Pro Text，中文经典苹方 4 字重，全部 systemless |
| 桌面图标标签是否变成苹方 | 未知。`mipro-*` 真实家族已经部署，但没有拿到解锁后的屏幕确认 |
| 「工具」文件夹放回第二行左 (0,1) | 数据库里是 (0,1)。19:15 的截图显示屏幕上没有渲染成文件夹，原因没查清 |
| 6×5 iPadOS 网格（`kpad_ipados_grid` v0.97） | 失效。系统桌面 19:19 更新到 8.01.03.308，补丁定位全部对不上 |
| `icon_size_scale` 实验 | 从 0.63 改成了 0.9，没验证，也没回退 |
| HyperLight | 没装。它不提供图标大小功能，官方也不支持平板 |

## 2. 目标与约束

目标：中文换苹方 SC，西文和数字换 SF Pro Text，字重层级按 iPadOS 默认。

用户逐项定下的选择：

- 中英混排，字重参考 iPadOS 默认。
- 字体从网上找现成的。
- 用 Magisk/KernelSU 模块注入。
- 西文用 SF Pro Text。
- 不需要系统「字体粗细」滑杆，默认字重对就行。
- 中文最终选经典苹方 SC（iOS 14–17 那一版）。
- 桌面上的「工具」文件夹重建成普通文件夹，放回第二行左 (0,1)。

必须遵守的约束：

- 不能用 `input` 拖动桌面图标，会让 `com.miui.home` 原生 SIGSEGV（`kpad_ipados_grid` 项目实测）。
- 桌面标签字号不可改。
- SukiSU 不会 overlay 模块的 `system/` 目录，字体只能靠 `post-fs-data.sh` 做 bind mount。
- 不写 `/system`、`/product` 分区。
- Apple 字体只在本机自用，不分发。
- fontTools 装在项目虚拟环境 `.venv`。

## 3. 环境

| 项目 | 值 |
|---|---|
| 设备 | REDMI K Pad 2（26048RP6AC，代号 yili），3008×1880 |
| 系统 | HyperOS 4.0.4.0.XAKCNXM.D02，Android 16（SDK 36） |
| Root | SukiSU 3.0（LKM），内核 6.12.69-android16 |
| 桌面 | `com.miui.home`。改造时是 RELEASE-8.01.02.8604（versionCode 801028604）；11-24 19:19:56 更新为 RELEASE-8.01.03.308（801030308） |
| 已装模块 | `kpad_ipados_grid`（桌面网格）、`kpad_ios_fonts`（字体） |
| Xposed 框架 | 没有。`pm list packages` 里查不到 LSPosed |
| PC 侧 | Git Bash；`adb`；`sqlite3` |

## 4. 时间线（2026-11-24）

时间取自文件时间戳和日志，带「约」的误差在几分钟内。

| 时间 | 事件 | 结果 |
|---|---|---|
| 17:24 | 备份设备上的字体 XML、字体清单、符号链接、主题目录 | `backup-20261124-172403/`。此时 adb shell 还看不到 `su` |
| 17:27 | 建项目、虚拟环境，装 fontTools；分析 XML 家族和每个字体文件的引用次数 | `scripts/analyze_xml.py` |
| 约 17:30 | 下载苹方 UI VF、SF Pro VF | `src/pingfang/`、`src/sfpro/` |
| 17:36 | 生成修补 XML，组装模块 | V1 |
| 约 17:37 | 首次安装并重启。`ksud` 把模块里的脚本都设成 0644，`post-fs-data.sh` 没有执行 | 加 `customize.sh`，安装时 `chmod 0755` |
| 17:42–17:43 | 截图看设置页、浏览器、WebView；用 `testweb/test.html` 看 300–700 字重 | 系统字体已换。`cmd font dump` 显示的还是 Roboto 和 MiSans，确认它不可信 |
| 17:46 | 用户反馈：图标、文件夹错位，大时钟、天气等标签字体异常 | 开始查桌面布局 |
| 17:49 | 查到 `favorites` 表有三处重复占格 | 移动三项（11.3） |
| 约 17:50 | 用户反馈：很多标签的粗细、字形不一致 | 开始查字重 |
| 17:59 | 把苹方 UI VF 的默认字重从 500 重基到 400 | 中文不再比西文粗 |
| 约 18:10 | XML 里的 `wght` 轴值改成标准的 100–900 | 用户：「字形看着有点奇怪，但是一致了」 |
| 约 18:30 | 换经典苹方静态 4 字重。先试了 `DroidSans*.ttf` 当槽位，一次卡在 bootanim | 禁用模块重启后恢复；改用另外四个槽位。V3 |
| 18:39、18:42 | 用户截了两张桌面图 | 6×5 网格下文件夹渲染正常 |
| 约 18:47 | 用户反馈「标签字体没有变」，发来「日历」标签的图 | 开始查 launcher 实际请求的字体名 |
| 18:51 | 改字体内部名：SF Pro 改回 `SF Pro`/`SFPro-Regular`，苹方静态改成 `MiSans`/`MiSansVF` | |
| 18:57 | XML 里新建四个 `mipro-*` 真实家族，删掉同名 alias；部署并重启 launcher | V4。launcher 进程看到的槽位文件大小与替换字体一致 |
| 19:04 | 查到布局库里多了分类文件夹 105 和第 4 页，`_id=1` 的文件夹行不见了 | 11.5 |
| 19:09 | 用 known-good 库整库替换 `launcher_rotatable5x6.db` | 加载日志 `screenIds=[1, 3]`，没有 `data error` |
| 19:11 | 发现本地 zip 的构建目录里还是旧的 XML（没有 `mipro-*`），同步后重新打包 | zip sha256 `12b4e3f2…` |
| 19:15 | 用户截图：「Maple检测」标签重影；同一张图里「工具」文件夹没有渲染成文件夹 | 未解决（11.7） |
| 19:19:56 | 系统桌面更新到 8.01.03.308 | 网格模块失效（第 12 节） |
| 19:21 | 重启。模块目录里装的是 v0.24-hyos-hc-spec，日志 `slots=0` | 用户：「更新了一个桌面模块，失效了」 |
| 19:23–19:24 | 装回 v0.97 并重启 | `dart census: no image with the stock prologue`，仍然 `slots=0` |
| 19:24 | 拉新版 APK，在新的 `libapp.so` 里搜补丁特征码 | 搜不到 |
| 19:28 | 把 `icon_size_scale` 从 0.63 改成 0.9，重启 launcher | 没拿到新日志，没验证，没回退 |
| 约 19:35 | 用户问能不能刷 HyperLight 放大图标 | 查证后不适用，没装（第 13 节） |

## 5. HyperOS 4 的字体机制

### 5.1 配置文件

设备上有 6 份字体配置，模块把它们全部整份替换。

| 文件 | 作用 |
|---|---|
| `/system_ext/etc/hyper_fonts.xml` | 主配置。`<familyset version="23">`，182 个 family、36 个 alias |
| `/system_ext/etc/hyper_font_fallback.xml` | fallback 配置，结构和主配置基本相同 |
| `/system_ext/etc/miui_fonts.xml`、`miui_font_fallback.xml` | MIUI 私有配置 |
| `/product/etc/mi_fonts_customization.xml` | `new-named-family`（`miuiex`、`misans-for-fallback` 等）和 `new-locale-family` |
| `/product/etc/misans_variable_fonts.xml` | MiSans 可变字体的 locale 家族 |

符号链接链（`backup-20261124-172403/` 下的 `xml_list.txt`、`fonts_list.txt`、`theme_dirs.txt`，已验证）：

```
/system/etc/fonts.xml
  -> /data/system/fonts/theme_webview/fonts.xml
  -> /system_ext/etc/hyper_fonts.xml
/system/etc/font_fallback.xml
  -> /data/system/fonts/theme_webview/font_fallback.xml
  -> /system_ext/etc/hyper_font_fallback.xml
/system/fonts/MiSansVF_Overlay.ttf
  -> /data/system/fonts/theme_webview/Roboto-Regular.ttf
  -> /system/fonts/MiSansVF.ttf
  -> /product/fonts/MiSansVF.ttf
```

两条要点：

- `theme_webview` 下的三个链接出厂时就指向 `/system_ext/etc/` 和 `/system/fonts/MiSansVF.ttf`。所以模块的 `post-fs-data.sh` 里「维护符号链接」那段在原厂状态下是空操作，WebView 跟着变是因为它顺着链接读到了被 bind 的文件。
- `sans-serif` 家族写的 `MiSansVF_Overlay.ttf` 和 `zh-Hans` 家族写的 `MiSansVF.ttf` 最后是同一个文件。实测只要 bind `/product/fonts/MiSansVF.ttf`，两个家族一起变。

主题字体目录 `/data/system/theme/fonts` 在本机不存在，这一层没有数据。

### 5.2 默认家族和 MiSans 的字重轴

原 `hyper_fonts.xml` 的前几个家族：

| 家族 | 文件 | PostScript 名 | `wght` 轴值 |
|---|---|---|---|
| `sans-serif` | `MiSansVF_Overlay.ttf` | `MiSansVF` | 见下 |
| 无名 fallback | `MiSansLatinVF.ttf` | `MiSansVF` | 见下 |
| `zh-Hans` | `MiSansVF.ttf` | `MiSansVF` | 见下 |
| 第二个 `zh-Hans` | `NotoSansCJK-Regular.ttc`（index 2） | `NotoSansCJKJP-Regular` | 标准 100–900 |

MiSans 的 `wght` 轴值不是标准值。weight 100、200、300、350、400、500、600、700、800、900、950 对应的轴值依次是：

```
150  200  250  305  330  380  450  450  520  630  700
```

Regular 是 330，Medium 是 380，600 和 700 都是 450。取设备上的 `MiSansTCVF.ttf` 实测，fvar 范围 150–700，默认 330；`MiSansVF.ttf` 没有单独测，XML 轴值和它一致。

### 5.3 两条渲染路径

- Android 原生文本走 minikin，按 XML 解析 family、alias 和 fallback。换 XML 就能换字体。
- 桌面 `com.miui.home` 是 Flutter 应用，文本走 Skia。

关于 Flutter 这一条，目前是**推断**，有间接证据：

- 对改造时的旧版 `libapp.so` 做字符串分析，里面的 fontFamily 是 `MiSans`、`mipro-regular`、`mipro-medium`、`mipro-demibold`、`mipro-semibold`。
- 原 XML 里 `mipro-regular` 连 alias 都没有，另外三个只是指向 `sans-serif` 的 alias。
- 改了系统字体之后，用户多次反馈桌面标签没有变。

据此判断 Flutter 按字体文件内部的 family 名找字体，XML 的 `<alias>` 对它不起作用。具体是哪一层忽略了 alias 没有查。给 `mipro-*` 建了真实家族之后标签有没有变，也没有屏幕确认（第 14 节）。

## 6. 最终方案

### 6.1 结构

全部 systemless。模块文件开机时复制到 `/data/fonts_public`，打上 SELinux 标签，再 bind 到原文件路径。系统分区不写，禁用模块重启即可还原。

```
/data/adb/modules/kpad_ios_fonts/
├── module.prop
├── customize.sh        安装时把两个脚本 chmod 0755
├── post-fs-data.sh     复制、打标签、bind
├── uninstall.sh
└── files/
    ├── fonts/          SFProText-VF.ttf、PingFangSC-{Light,Regular,Medium,Semibold}.ttf
    └── etc/            6 个修补后的 XML
```

标签：字体文件和 `/data/fonts_public` 目录用 `theme_data_file`，XML 用 `system_file`。

### 6.2 字体槽位

| bind 目标 | 原大小 | 换成 | 新大小 | 原本被谁引用 |
|---|---|---|---|---|
| `/product/fonts/MiSansVF.ttf` | 20,093,424 | `SFProText-VF.ttf` | 17,606,388 | `sans-serif`（经符号链接）、`zh-Hans`、`zh-Hans` locale 家族 |
| `/product/fonts/MiSansLatinVF.ttf` | 483,068 | `PingFangSC-Regular.ttf` | 10,968,052 | 无名 fallback、`misans-for-fallback`、`en` locale 家族 |
| `/product/fonts/MiSansLaoVF.ttf` | 51,476 | `PingFangSC-Light.ttf` | 11,004,340 | `und-Laoo`（老挝文）家族 |
| `/system/fonts/AndroidClock.ttf` | 4,540 | `PingFangSC-Medium.ttf` | 10,922,888 | 修补的 6 个 XML 里没有引用 |
| `/system/fonts/RobotoStatic-Regular.ttf` | 305,656 | `PingFangSC-Semibold.ttf` | 10,898,216 | 修补的 6 个 XML 里没有引用 |

不能用 `DroidSans.ttf`、`DroidSans-Bold.ttf`：它们是 18 字节的符号链接，指向 `Roboto-Regular.ttf`，bind 会跟着链接挂到 Roboto 上。

### 6.3 字体内部名

| 文件 | 内部 family | PostScript 名 | OS/2 字重 | 轴 |
|---|---|---|---|---|
| `SFProText-VF.ttf` | `SF Pro` | `SFPro-Regular` | 400 | `wght` 1–1000，默认 400；`wdth` 固定 100，`opsz` 固定 17 |
| `PingFangSC-Light.ttf` | `MiSans` | `MiSansVF` | 300 | 无 |
| `PingFangSC-Regular.ttf` | `MiSans` | `MiSansVF` | 400 | 无 |
| `PingFangSC-Medium.ttf` | `MiSans` | `MiSansVF` | 500 | 无 |
| `PingFangSC-Semibold.ttf` | `MiSans` | `MiSansVF` | 600 | 无 |

四个苹方静态字体的 family 名和 PostScript 名故意完全相同，只靠字重区分。目的是让桌面按 `MiSans` 查找时落到苹方上。

苹方每个 42,199 个字形，覆盖 20,910 个 CJK 统一汉字（U+4E00–U+9FFF），unitsPerEm 1000。SF Pro 35,707 个字形，unitsPerEm 2048。

### 6.4 XML 改动

由 `scripts/patch_xmls.py` 完成，输入是 `backup-20261124-172403/xml/` 下的原件。

| 改动 | 范围 | 内容 |
|---|---|---|
| 西文 | 6 个 XML | 引用 `MiSansVF.ttf`、`MiSansLatinVF.ttf` 的 `<font>` 改成 `MiSansVF_Overlay.ttf`，PostScript 名 `SFPro-Regular`，`wght` 轴值改成和 weight 相同的标准值 |
| 中文家族 | `hyper_*`、`miui_*` | 苹方静态 6 档：300 用 Light，400 用 Regular，500 用 Medium，600、700、900 都用 Semibold。`hyper_*` 里是替换原来的 MiSans `zh-Hans` 家族；`miui_*` 原本没有 `zh-Hans` 家族，是新插入的 |
| `MiSans` 家族 | 同上 | 新建，内容是上面 6 档苹方。原 `hyper_fonts.xml` 里没有这个名字 |
| `mipro-*` 家族 | 同上 | 新建 `mipro-regular`(400)、`mipro-medium`(500)、`mipro-demibold`(600)、`mipro-semibold`(600)，各含一个苹方静态字体；删掉原有的 `mipro-medium`、`mipro-demibold`、`mipro-semibold` 三个 alias |
| 别名 | 同上 | 追加 `MiSans VF`、`MiSansVF`，都指向 `MiSans` |
| `miuiex` | `mi_fonts_customization.xml` | weight 小于 700 用 Regular 槽位，700 及以上用 Semibold 槽位 |
| locale 家族 | 2 个 product XML | `en` 换成 SF Pro，`zh-Hans` 换成苹方 6 档 |
| `misans-for-fallback` | `mi_fonts_customization.xml` | 换成 SF Pro |

修补后的 `hyper_fonts.xml`：187 个 family、35 个 alias，117,619 字节，md5 `680f8eab68ce9bc3411472192217ccb7`。

### 6.5 没有覆盖的范围

- 繁体中文（`MiSansTCVF.ttf`）、日文、韩文还是原版 MiSans。
- `serif`、`monospace`、emoji 没动。
- 第二个 `zh-Hans` 家族（NotoSansCJK）没动，留作兜底。
- 自带字体的 App 不受影响。

### 6.6 已知副作用

以下都是文件替换带来的事实性后果，没有逐项看屏幕确认。

- 老挝文家族仍指向 `MiSansLaoVF.ttf`，这个文件现在是苹方 Light，没有老挝文字形。
- `sans-serif-condensed` 被换成 SF Pro，但 SF Pro 的 `wdth` 已经固定成 100，也没有斜体轴。XML 里保留的 `ital=1`、`wdth=75` 对它不起作用。
- 700 和 900 都落到苹方 Semibold，粗体没有更粗的字形。
- `mipro-demibold`、`mipro-semibold` 原来的 alias 是 700、800，现在是 600 的苹方。
- `AndroidClock.ttf`、`RobotoStatic-Regular.ttf` 在这 6 个 XML 里原本没有引用，但没有检查别处是否按文件名直接用它们。

## 7. 方案演进

一共四版。每一版被换掉的原因如下。

### V1（17:36）苹方 UI 可变字体 + SF Pro 可变字体

- 中文用 `PingFangUI.ttc` 的 SC 字面，固定 `wdth=100`，保留 `wght` 轴。它的默认字重是 500。
- XML 只换了文件名和 PostScript 名，`<axis>` 里的 `wght` 还是 MiSans 的 150–700。
- 结果：系统字体换成功，但字重全乱。新字体都按标准轴理解，400 的位置拿到的是 330，700 的位置拿到的是 450，整体偏细。苹方自己的默认字重又是 500，落到默认实例的地方就比西文粗。

### V2（17:59–18:10）修字重

- 用 fontTools 的 instancer 把苹方的默认字重重基到 400：`instantiateVariableFont(pf, {"wdth": 100, "wght": (100, 400, 900)})`。
- `normalize_axes()` 给 SF Pro 所在的每个 `<font>` 写入和 weight 相同的 `wght` 值。
- 结果：粗细一致了。18:04 的设置页截图里中文是苹方 UI，西文和数字是 SF Pro。用户觉得字形有点奇怪。苹方 UI 版和 iOS 上常见的经典苹方字形不同。

### V3（约 18:30）换经典苹方静态 4 字重

- 来源是 `refinec/PingFangSC`。网页版 TTF 的名字表是坏的：family 是「苹方_常规」这类名字，PostScript 名是 `_-`，OS/2 字重全是 400。`scripts/prepare_classic_pingfang.py` 把它们修成 family `PingFang SC`、PostScript 名 `PingFangSC-*`、字重 300–600。
- 静态字体需要 4 个独立槽位。先试 `DroidSans.ttf`、`DroidSans-Bold.ttf`，它们是符号链接，bind 挂到了 Roboto 上，加上 PostScript 名对不上，一次卡在 bootanim。禁用模块重启后恢复。之后改用 6.2 表里的四个槽位。
- 结果：系统中文换成经典苹方，桌面图标标签没变。

### V4（18:51–18:57）改内部名，建 `mipro-*` 真实家族

- V3 时 SF Pro 的内部名被改成了 `MiSans`。桌面按 `MiSans` 找到的是 SF Pro，中文落到 Noto。苹方的内部名是 `PingFang SC`，桌面不找这个名字。
- 调整：SF Pro 改回 `SF Pro`/`SFPro-Regular`；苹方静态改成 `MiSans`/`MiSansVF`；XML 里新建四个 `mipro-*` 真实家族。
- 结果：XML 和字体都已部署，launcher 进程映射到了苹方槽位。屏幕效果没有确认。

### 各版本的屏幕证据

| 版本 | 证据 |
|---|---|
| V1 | 17:42–17:49 的截图（`build/screen_*.png`）：设置页、浏览器、WebView、桌面 |
| V2 | 18:03–18:04 的设置页和桌面截图。轴值修正之后那张（18:15）是黑屏 |
| V3 | 用户 18:39、18:42 的两张桌面截图，能说明文件夹渲染情况，说明不了标签字体 |
| V4 | 只有用户 19:15 的一张截图 |

## 8. 构建与安装

### 8.1 字体来源

| 字体 | 来源 | 用途 |
|---|---|---|
| 经典苹方 SC | `refinec/PingFangSC`，`ttf/PingFangSC-{Light,Regular,Medium,Semibold}.ttf` | 中文 |
| SF Pro | `bradleyhodges/SFWindows` 的 `SF-Pro.ttf` | 西文 |
| 苹方 UI VF | `ACT-02/PingFangUI-VF` release 21.4d1e1 的 `PingFangUI.tahoe.26.4.1.wght.wdth.ttc` | V1、V2 用过，现在不进模块 |

GitHub 直连不稳时在原 URL 前面加 `https://gh-proxy.com/`。

### 8.2 构建

```bash
cd /d/Harness/kpad-ios-fonts
PY=.venv/Scripts/python.exe
$PY scripts/prepare_classic_pingfang.py    # build/fonts/PingFangSC-*.ttf
$PY scripts/prepare_fonts.py               # build/fonts/SFProText-VF.ttf
$PY scripts/patch_xmls.py                  # build/etc/*.xml
```

`build_zip.py` 只打包 `build/kpad_ios_fonts/` 目录里的文件，不会自己从 `build/etc`、`build/fonts` 取。改完 XML 或字体之后必须先同步，否则打出来的是旧文件。19:10 踩过一次：设备上的 XML 是新的，本地 zip 里还是没有 `mipro-*` 的旧版。

```bash
cp build/etc/*.xml build/kpad_ios_fonts/files/etc/
cp build/fonts/SFProText-VF.ttf build/fonts/PingFangSC-*.ttf build/kpad_ios_fonts/files/fonts/
$PY scripts/build_zip.py                   # dist/kpad_ios_fonts.zip
```

### 8.3 安装

```bash
ADB="adb"
export MSYS_NO_PATHCONV=1
"$ADB" push dist/kpad-ios-fonts-v1.0.0.zip /sdcard/Download/
"$ADB" shell "su -c 'ksud module install /sdcard/Download/kpad-ios-fonts-v1.0.0.zip'"
"$ADB" reboot
```

`ksud module install` 只写 `modules_update/`，必须重启才会合并到 `modules/`。

### 8.4 产物校验值

`dist/kpad_ios_fonts.zip`：61,771,231 字节，sha256 `12b4e3f253fb15bf8f02d02f91157dc605c6b3f49fa73fc3dd5c55c37442a824`

| 文件 | sha256 |
|---|---|
| `SFProText-VF.ttf` | `0a05be416c4f663402b9498e9326bc84c777850ad9c49b8b5f0edb7ac8cb3d67` |
| `PingFangSC-Light.ttf` | `ac06914e4882dbd947347fe5c27cdab5d5a26432ad1d7cd4fc782e8b95f003f4` |
| `PingFangSC-Regular.ttf` | `0fe49d4649dbb8512135964d6b41ca1fd3699e7d9b22d3368eca6509cae686d1` |
| `PingFangSC-Medium.ttf` | `1e689263d14e4254aefc310cc8837ba0b8496bf670eb8d196293f249c9befca9` |
| `PingFangSC-Semibold.ttf` | `47ca2d3f4fc6290911445bbff52a72ed9193a192f7dc77a6096dfd9fc34dc61e` |

## 9. 验证

### 9.1 可信的读数

```bash
ADB="adb"
PID=$("$ADB" shell pidof com.miui.home | tr -d '\r')

"$ADB" shell "cat /data/local/tmp/kpad_ios_fonts_boot.log"
"$ADB" shell "grep -c 'family name=\"mipro-' /system_ext/etc/hyper_fonts.xml"
"$ADB" shell "ls -la /product/fonts/MiSansVF.ttf"
"$ADB" shell "ls -la /proc/$PID/root/product/fonts/MiSansVF.ttf"
"$ADB" shell "grep -E 'AndroidClock|MiSansLatinVF|MiSansLaoVF|RobotoStatic' /proc/$PID/maps | sort -u"
"$ADB" shell "grep fonts /proc/mounts"
```

| 检查 | 期望 |
|---|---|
| 开机日志 | 每个 `font bind`、`xml bind` 都是 `rc=0` |
| `mipro-*` 家族数量 | 4 |
| `/product/fonts/MiSansVF.ttf` | 17,606,388（原版是 20,093,424） |
| launcher 进程看到的同一个文件 | 同上 |
| launcher 进程的 `maps` | 出现苹方所在的几个槽位路径 |
| `/proc/mounts` | 5 个字体文件和 6 个 XML |

### 9.2 不可信的读数

`cmd font dump` 输出的是 FontManagerService 的另一份缓存，替换之后仍显示 Roboto 和 MiSans。不要拿它判断字体有没有生效。

### 9.3 截图

- 设备锁屏或息屏时 `screencap` 只能得到黑屏（PNG 大约 26 KB）。`wm dismiss-keyguard` 对设了安全锁的设备无效。
- 用户发到会话里的图是 520×282 的缩略图。原图在设备的 `/sdcard/DCIM/Screenshots/`，3008×1880，用 `adb pull` 拉回来才能放大看细节。
- 抓图前先看 `dumpsys window | grep mCurrentFocus`，确认当前是哪个窗口。18:47 那次文件名叫 `screen_calendar_label.png`，实际抓到的是 QQ 界面。

## 10. 回滚

| 想回到 | 做法 | 验证情况 |
|---|---|---|
| 原版 MiSans | `su -c 'touch /data/adb/modules/kpad_ios_fonts/disable'`，然后重启 | 已验证，恢复 MiSans |
| 再启用 | 删掉 `disable` 文件，重启 | 已验证 |
| 彻底卸载 | 在 SukiSU 管理器里卸载。`uninstall.sh` 会删掉 `/data/fonts_public` | `uninstall.sh` 没有单独验证 |

adb 完全不可用时，开机第一屏连按 3 次音量下进入 SukiSU 安全模式，全部模块会被禁用。这条来自 `kpad_ipados_grid` 项目的验证。

## 11. 桌面布局问题

字体刷进去之后，用户同时反馈图标和文件夹错位。排查下来是独立的布局数据问题，和字体无关。两件事在同一晚纠缠在一起，也是后面判断出错的原因之一。

### 11.1 数据在哪

| 数据 | 路径 | 关键内容 |
|---|---|---|
| 桌面布局库（6×5） | `/data/user_de/0/com.miui.home/databases/launcher_rotatable5x6.db` | 网格模块生效时使用 |
| 桌面布局库（原厂） | 同目录 `launcher_rotatable4x6.db` | 桌面更新之后变回这个 |
| 应用分类库 | 同目录 `app_category_new.db` | 表 `category`、`favorites`、`repository`，本机全是 0 行 |
| 桌面 prefs | `shared_prefs/launcher_sharedpreference.xml` | `desktop_cell_count_in_db`、`is_vertical_data_in_db_on_desktop_mode`、`icon_size_scale` |
| 设置备份 prefs | `shared_prefs/backup.xml` | `miui_home_enable_auto_fill_empty_cells`、`miui_home_lock_screen_cells`、`screen_key_order` |
| MAML 配置 | `files/maml/config/config_-1` | 0 字节 |
| 系统设置 | `settings` | `app_category_enable` |

`favorites` 表的要点（已验证）：

- `container=-100` 是桌面，`-101` 是 Dock。
- 文件夹就是 `favorites` 里 `itemType=2` 的一行，没有单独的文件夹表。子项的 `container` 写文件夹的 `_id`，`screen=-1`。
- `cellX` 是列，`cellY` 是行。

### 11.2 只能改数据库

不能用 `input` 拖图标。流程是：PC 上用 sqlite3 改，`adb push` 到 `/sdcard`，设备上用 root 脚本替换，然后重启 launcher。

### 11.3 重复占格（17:49，已解决）

同一个 `(screen, cellX, cellY)` 出现两条桌面项，launcher 会把它们叠在一起。当时有三处：设置和酷安、平板管家和 SukiSU Nova、阅读和工具文件夹。

`scripts/repair_launcher_layout.py` 把三项挪到同屏空格，格式是 (screen, cellX, cellY)：

| 项目 | 原位置 | 新位置 |
|---|---|---|
| 酷安 | (1, 4, 0) | (1, 2, 1) |
| SukiSU Nova | (2, 4, 0) | (2, 0, 1) |
| 阅读 | (2, 4, 1) | (2, 1, 1) |

查重复的 SQL：

```sql
SELECT screen, cellX, cellY, COUNT(*), GROUP_CONCAT(title, '|')
FROM favorites WHERE container = -100
GROUP BY screen, cellX, cellY HAVING COUNT(*) > 1;
```

成因是 `miui_home_enable_auto_fill_empty_cells=true` 时 launcher 启动会把图标塞进空格。`backup.xml` 里改成 `false`。

### 11.4 页面编号和固定格

- 库里要用 screen 1 和 3，不能用 1 和 2。`screen_key_order="2 1 3"`，screen 2 会被合并掉。
- launcher 冷启动会把「工具」文件夹（`_id=1`）和 SukiSU Nova（`_id=96`）固定放到 (4,0)。当时用「预放在 (4,0)」的办法避开冲突，库备份是 `build/launcherdb/launcher_final_layout.db`。
- 试过新建一个 `_id=200` 的自定义文件夹放到 (0,1)，被 launcher 移除了。
- 19:09 整库替换之后，「固定放到 (4,0)」的现象在数据库里没有再出现，`_id=1` 一直留在 (0,1)。

### 11.5 分类文件夹（19:04，查清一半）

现象：库里出现三个标题是 `com.miui.home:string/app_category_*` 的文件夹（`_id` 103、104、105），还多出第 4 页，上面只有酷安。`_id=1` 的「工具」文件夹行不见了，但 `container=1` 的 9 个子项还在，成了孤儿。

来源是 launcher 自己。旧版 `libapp.so` 里有 `autoCategoryAllIcons`、`app_category_enable`、`assets/raw/app_category.txt` 这些字符串，APK 里确实有这个资源文件（252,865 字节）。

触发条件没有查清。`app_category_enable` 在 system、secure、global 三处都设成了 0，`app_category_new.db` 是空的，MAML 配置是空文件，分类文件夹照样出现过。

### 11.6 整库替换（19:09）

不再在原库上打补丁，直接换 known-good 库。步骤见 `build/launcherdb/fix_layout.sh`：

1. 把当前库备份到 `/sdcard/Download/`。
2. 循环 15 次 `pkill -9 -f com.miui.home` 和 `pkill -9 -f usap64`，每次间隔 0.2 秒。
3. 新库复制成 `.db.new`，`chown u0_a131:u0_a131`，`chmod 600`，`restorecon`。
4. 删掉 `-wal`、`-shm`。
5. `mv` 覆盖原库。
6. `am start -c android.intent.category.HOME` 拉起桌面。

`am force-stop com.miui.home` 常常杀不掉 launcher，进程会立刻被拉起，所以用 pkill。

新库的来源是修复后的备份库，里面包含桌面项、Dock 项和带子项的文件夹，只调整了文件夹与相邻图标的位置映射。产物是 `build/launcherdb/target_layout.db`。

数据库和日志层面的结果（已验证）：

- `LayoutInfo overview: totalPages=2, screenIds=[1, 3]`。
- screen 1 加载 20 项，screen 3 加载 9 项，没有 `LayoutInfo data error`。
- 重复占格查询为空，`_id=1` 在 (0,1)，带 9 个子项。
- 两分钟后复查没有变化。

### 11.7 屏幕上还是不对（19:15，未解决）

用户 19:15 的截图（`build/launcherdb/full_1915.jpg`）显示：

- 「Maple检测」的标签有两套字形叠在一起。放大看「未成年人模式」没有这个现象，缩略图里其它标签也看不出。
- 「工具」文件夹没有渲染成文件夹。第二行第一列是 Kazumi，文件夹里的计算器、时钟、录音机、AI扫描、下载管理、联系人、服务与反馈直接排在了桌面上。

同一时刻拉回的数据库里，`_id=1` 仍然是 (0,1) 的文件夹行，带着 9 个子项。也就是说数据库是干净的，launcher 渲染时用的是另一套排列。

19:12 我向用户报告「布局已修复」，依据只有数据库和加载日志，当时屏幕是黑的没法截图。这个结论对屏幕不成立。

对照：用户 18:39 和 18:42 的两张截图里，文件夹「系统工具」「实用工具」渲染正常，子项在文件夹里面。问题出现在 18:42 到 19:15 之间。这期间做过的操作是 V4 字体部署、launcher 重启、整库替换。还没来得及分离变量，桌面就更新了。

## 12. 桌面更新之后

### 12.1 发生了什么

- 19:19:56 `com.miui.home` 被更新到 RELEASE-8.01.03.308-261102-11171006-R（versionCode 801030308）。出厂版本在 `/product/priv-app/MiuiHome/MiuiHome.apk`（58,146,349 字节），是 RELEASE-8.01.02.8604（801028604）。系统里两个版本都在。
- 19:21 重启后，模块目录里装的是 v0.24-hyos-hc-spec（versionCode 24），日志 `slots=0`。
- 19:23 装回 v0.97（`dist/kpad-grid-hyos-hc-v74.zip`），19:24 重启。日志：

```
KPAD_HYOS: dart census: no image with the stock prologue
KPAD_HYOS: early census poller done base=0x0
KPAD_HYOS: report round=0 slots=0 cellshift=0/0
```

- 桌面回到原厂网格：横屏 `countCellX: 6, countCellY: 4`，竖屏 `countCellX: 4, countCellY: 6`。

### 12.2 为什么失效

模块的 Dart 补丁按旧版 `libapp.so` 的固定偏移和指令特征定位。两版的差别：

| | 旧版（改造时） | 新版（8.01.03.308） |
|---|---|---|
| `lib/arm64-v8a/libapp.so` | 30,385,608 字节，md5 `784d07f6…` | 31,124,752 字节，md5 `71f0f0c5…` |
| `lib/arm64-v8a/libapp_launcher.so` | 没有 | 16,756,112 字节 |
| cellshift 补丁点的 4 条指令 `f9403f40 f952b000 f9402370 6b10001f` | 文件偏移 `0x8aaf84` | 搜不到 |

模块靠「Dart 镜像序言」识别 `libapp.so`，新版连序言都对不上，所以一个补丁点都没挂上。这种二进制补丁和桌面版本强绑定，系统应用一更新就失效。失效是安全的：模块什么都不改，桌面按原厂运行。

新版 APK 和 so 已经拉到 `kpad-ipados-grid/build/newlauncher/`（`base.apk`、`libapp.so`、`libapp_launcher.so`、`Settings.apk`）。

### 12.3 连带变化

- 布局库换成了 `launcher_rotatable4x6.db`，`launcher_rotatable5x6.db` 和 `launcher_rotatable6x4.db` 都不在了。
- prefs 里 `is_vertical_data_in_db_on_desktop_mode` 变成了 `true`。按 `kpad_ipados_grid` 的 FINDINGS 第 17 节，这个值为 true 时 launcher 把库里的坐标按竖屏解释，回到横屏会按 4 列重排。`desktop_cell_count_in_db` 还是 `6x5`。

### 12.4 可选的后续路径

| 路径 | 做法 | 状态 |
|---|---|---|
| 回退桌面 | root 下执行 `pm uninstall-system-updates com.miui.home`，回到 8.01.02.8604。再恢复 v0.97、`desktop_cell_count_in_db=6x5`、`is_vertical_data_in_db_on_desktop_mode=false` 和 5×6 布局库 | 命令存在，没有执行。回退后布局库和 prefs 要重新处理，没有验证 |
| 适配新桌面 | 在新的 `libapp.so` 里重新定位 `CellLayout._buildChildren`、`GridOccupiedCellDelegate.performLayout` 等补丁点，重新编译模块 | 没有开始。新版多了一个 `libapp_launcher.so` |
| 只留字体 | 不动桌面，接受原厂 6×4 | 字体模块不受影响 |

走第一条的话，还要防止桌面再次自动更新，否则会再失效一次。

## 13. HyperLight、图标包和图标大小

用户先后问过三个办法，结论都是不行。

**刷更大的图标包。** 图标包换的是图标的图像，尺寸由 launcher 的 `iconSize` 和 `iconScaleProvider` 决定，图像画得再大也会被缩回同一个格子。这是根据 launcher 的 `gridConfig` 日志做的判断（横屏 `iconSize: 58.07`、`curScale: 1.0`，竖屏 `curScale: 0.63`），没有用图标包实测。

**改 `icon_size_scale`。** prefs 里这个值是 0.63，和日志里竖屏的 `curScale: 0.63` 对得上，看起来只管竖屏。19:28 改成 0.9 之后没有拿到新的 `gridConfig` 日志，也没有截图，实验没有结论。

作为参照：v0.97 生效时图标是 60.7 dp（174 px），原厂是 58.07 dp（约 167 px），只差 4% 左右。v0.97 带来的主要变化是 5 行网格和位置，不是图标大小。

**HyperLight。** 查了 GitHub 仓库 `KiminonawaResa/HyperLight` 和 README 原文：

- 它是 Xposed 模块，做通知栏、控制中心、锁屏的毛玻璃、高光、液态玻璃效果。
- README 的作用域列表里没有 `com.miui.home`，也没有桌面图标大小或网格的功能。它和图标有关的设置只有控制中心磁贴的图标颜色。
- 最新 release 是 `1.2.3(API_102)-LiquidGlass`，要求装了 LSPosed（README 写的是 Xposed API 101，release 标签是 API 102）。本机没有 LSPosed。
- README 写明「仅手机；平板不适配且不接受相关反馈」。

有一条搜索摘要说它支持自定义桌面图标大小，和 README 原文不符，以 README 为准。没有安装。

## 14. 未解决问题与遗留状态

### 14.1 设备状态（截至 2026-11-24 19:35）

- 桌面 8.01.03.308，原厂 6×4 网格。
- 模块：`kpad_ipados_grid` v0.97 已装，没有效果；`kpad_ios_fonts` 生效。字体在 19:21 那次重启后复查过，19:24 的第二次重启之后没有再查。
- `icon_size_scale=0.9`，原值 0.63。回退办法：停掉 launcher，把 `launcher_sharedpreference.xml` 里的值改回 `0.63`。备份在 `/sdcard/Download/prefs_before_iconscale.xml`。
- `is_vertical_data_in_db_on_desktop_mode=true`。
- `app_category_enable=0`（system、secure、global）。
- `miui_home_enable_auto_fill_empty_cells=false`。

### 14.2 没解决的问题

1. 桌面图标标签现在到底是不是苹方。
2. 「工具」文件夹在屏幕上没有渲染成文件夹。
3. 「Maple检测」标签重影。
4. launcher 自动建分类文件夹的触发条件。
5. 6×5 网格在新桌面上的适配。
6. `icon_size_scale` 能不能放大图标。

### 14.3 代码里的已知问题

1. `post-fs-data.sh` 第 104 行，主题字体分支 bind 的是 `PingFangUISC-VF.ttf`，zip 里没有这个文件。主题字体目录存在时这一步会 bind 失败，只影响主题字体，不影响其它步骤。
2. `post-fs-data.sh` 头部注释和 `module.prop` 的 description 还写着 PingFang UI SC VF，和实际不符。
3. `build_zip.py` 不会自动同步 `build/etc` 和 `build/fonts`（8.2）。
4. `patch_xmls.py` 的 `finish()` 打印里，`PF=` 和 `MiSansLatin=` 是同一个数。
5. `module.prop` 的版本一直是 v1.0，没有随内容更新。
6. `build/` 里有几十个中间布局库和截图，没有整理。`build/fonts/PingFangUISC-VF*.ttf` 三个文件约 136 MB，已经不进模块。

## 15. 设备操作技巧

- **adb**：使用系统 Android SDK `platform-tools` 中的 `adb`。
- **root**：SukiSU 的 `su` 是内核虚拟文件，adb shell（uid 2000）看不到。在 SukiSU 管理器里打开 ADB Root 之后，`adb shell` 直接是 uid 0，SELinux 域 `u:r:ksu:s0`。
- **Git Bash 调 adb**：设 `export MSYS_NO_PATHCONV=1`，防止远端 `/sdcard/...` 被 Git Bash 自动改写为本地路径。
- **复杂的 root 操作**：写成 `.sh` 文件 push 到 `/sdcard/Download/`，再 `adb shell "su -c 'sh /sdcard/Download/x.sh'"`。把脚本内嵌在双引号里时，`$(date …)` 和 `$VAR` 会被本地 shell 先展开。
- **重启 launcher**：循环 `pkill -9 -f com.miui.home` 和 `pkill -9 -f usap64`，再 `am start -c android.intent.category.HOME`。
- **拉 `/data/user_de` 下的文件**：adb 直接 pull 不了，先 `cp` 到 `/sdcard/Download/`。
- **重启之后**：`am`、`dumpsys`、`uiautomator dump` 有半分钟左右不可用。
- **设备会掉线**：19:18 掉过一次，`adb devices` 为空，过了几分钟自己回来。
- **Bash 工具**：前台 `sleep` 不到 25 秒才允许。把「复制文件」和「运行 `scripts/*.py`」写在同一条命令里会被 Mimosa 判成用 Bash 写源码并拒绝，拆成两条。

## 16. 经验教训

1. **先确认读数可信。** `cmd font dump` 显示没变，实际已经变了。字体是否生效要看目标进程的 `/proc/<pid>/root/` 和 `maps`。
2. **换字体要同时改三样：字体文件、XML、字体内部名。** 只改前两样，走 XML 的文本变了，Flutter 应用不变。
3. **可变字体的轴值是字体私有的。** 换字体就要把 XML 里所有轴值一起改，不能只改文件名。
4. **二进制补丁绑定系统应用的版本。** 桌面一更新，按偏移和特征码定位的补丁全部失效。模块能安全地什么都不做，但要在日志里把「签名不匹配」说得更明显。
5. **说「修好了」之前要有屏幕证据。** 数据库对、加载日志对，屏幕上仍然可能是另一回事。锁屏时让用户截图，再从 `DCIM/Screenshots` 拉原图。
6. **同一份产物有多个副本。** 本地的 `build/etc`、模块构建目录、zip、设备上的模块目录、`/data/fonts_public`、实际 bind 的文件，改完用 md5 对齐。
7. **字体和布局分开做。** 两个问题同时出现时，每次改动的效果都说不清是哪一项带来的。
8. **占用冷门槽位之前先查谁在引用它。** 这次把老挝文家族的字体文件换掉了，事后统计才发现。
9. **符号链接不能当 bind 槽位。** `mount --bind` 跟着链接走，会挂到链接的目标上。

## 17. 文件索引

### PC 上

| 路径 | 内容 |
|---|---|
| `scripts/analyze_xml.py` | 统计 XML 家族和每个字体文件的引用次数 |
| `scripts/prepare_fonts.py` | 生成 SF Pro Text VF，同时产出已经不用的苹方 UI VF |
| `scripts/prepare_classic_pingfang.py` | 修经典苹方 TTF 的名字表和字重 |
| `scripts/patch_xmls.py` | 从备份的原件生成 6 个修补 XML |
| `scripts/build_zip.py` | 把 `build/kpad_ios_fonts/` 打包成 zip |
| `scripts/repair_launcher_layout.py` | 第一次修重复占格 |
| `build/kpad_ios_fonts/` | 模块源目录 |
| `dist/kpad_ios_fonts.zip` | 模块包 |
| `backup-20261124-172403/` | 设备原始 XML、字体清单、符号链接、getprop、界面 dump |
| `build/launcherdb/target_layout.db` | known-good 布局库，文件夹在 (0,1) |
| `build/launcherdb/fix_layout.sh` | 整库替换脚本 |
| `build/launcherdb/set_iconscale.sh` | 改 `icon_size_scale` 的脚本 |
| `build/launcherdb/full_1915.jpg` | 用户 19:15 截图的原图 |
| `build/launcherdb/Screenshot_2026-11-24-18-39-31-169_com.miui.home.jpg`、同目录 `…18-42-11-590…jpg` | 用户 18:39、18:42 的截图，文件夹渲染正常 |
| `testweb/test.html` | 300–700 字重测试页 |
| `kpad-ipados-grid/build/newlauncher/` | 新版桌面的 APK 和 so |
| `kpad-ipados-grid/docs/FINDINGS.md` | 网格模块的逆向记录 |

`build/` 下的截图有的含个人信息，不要外传。

### 设备上

| 路径 | 内容 |
|---|---|
| `/data/adb/modules/kpad_ios_fonts/` | 已安装的字体模块 |
| `/data/fonts_public/` | bind 的源文件 |
| `/data/local/tmp/kpad_ios_fonts_boot.log` | 开机日志 |
| `/sdcard/Download/launcher_backup_20261124-175138/` | 17:51 的布局库和 prefs 备份 |
| `/sdcard/Download/launcher_pre_fix_*.db` | 19:09 替换之前的布局库 |
| `/sdcard/Download/target_layout.db` | 推上去的新布局库 |
| `/sdcard/Download/prefs_before_iconscale.xml`、`prefs_backup_icon.xml` | 改 `icon_size_scale` 之前的 prefs |

## 18. v1.1 维护与清理（2026-11-27）

- **修复 `post-fs-data.sh` 主题字体绑定**：主题字体目录 `/data/system/theme/fonts` 原先绑定到不存在的 `PingFangUISC-VF.ttf`，改为存在性校验后绑定到 `PingFangSC-Regular.ttf`。
- **修复 `patch_xmls.py` 汇总统计与相对路径**：`finish()` 汇总由单一文件改为统计 4 个 PingFang 槽位之和，脚本改用 `Path(__file__).resolve().parent.parent` 消除硬编码盘符路径。
- **修复 `build_zip.py` 打包同步**：打包前自动从 `build/etc/` 与 `build/fonts/` 同步到 `build/kpad_ios_fonts/files/`，并使用 `os.path.getsize()` 输出包体大小。
- **清理 `build/` 冗余调试文件**：删除约 269 MB 未再使用的 `PingFangUISC-VF*.ttf`、旧调试截图 `screen_*.png`、旧 `launcherdb*` 副本与 `app_category` 目录；并已将 `v1.1`（`versionCode=2`）同步到设备 `/data/adb/modules/kpad_ios_fonts/`。

## 19. v1.2.1 `/system/fonts` 符号链接镜像修复（2026-12-05）

- **问题现象**：v1.2.0 仅在 `/product/fonts/` 下通过 `tmpfs` Magic Mount 挂载 `SFProText-VF.ttf` 与 7 个 `PingFangSC-*.ttf`，未同步在 `/system/fonts/` 建立指向 `/product/fonts/` 的符号链接；导致 `com.miui.home`（Flutter/Skia `SkFontMgr_Android`）按 `/system/fonts/` 查找字体时 `ENOENT`，桌面及抽屉图标标签全部不可见（`skia: primarytypefaceWeight -1.000000`）。
- **根治方案**：在 `module/post-fs-data.sh` 中对 `/system/fonts/` 同步执行 `tmpfs` Magic Mount：保留原厂全部 206 个字体文件与 24 个符号链接（含 `MiSansVF.ttf -> /product/fonts/MiSansVF.ttf`），并补充 `SFProText-VF.ttf` 与 `PingFangSC-{Thin,Light,Regular,Medium,Semibold,Bold,Heavy}.ttf` 共 8 个指向 `/product/fonts/` 的符号链接；若 `/system/fonts/` 挂载失败则自动回滚 `/product/fonts/` 并保持原厂字体不变。

## 20. v1.2.2 SF Pro 纵向边界盒修复（2026-12-06）

- **问题现象**：`SF-Pro.ttf` 内置 8,517 个私有区（PUA）SF Symbols 图标字形（`.large` 字形 `head.yMin=-1291, yMax=2939`，总高比 `2.065`，原厂 `MiSans` 为 `1.326`）。Android `TextView` 默认 `includeFontPadding=true`，导致控制中心与通知中心所有 `SFProText-VF.ttf` 文本行框被拉高约 56%，通知中心大时间 `big_time` 偏移至 `top=-45`（高度 `279 px`）、`date_time` 高度 `78 px`、控制中心日期 `normal_control_center_date_view` 高度 `81 px`。
- **修复方案**：在 `scripts/prepare_fonts.py` 的 `instantiateVariableFont(opsz=17)` 之后通过 `BytesIO` 重载（规避内存 `gvar` 懒加载 `KeyError: 'emspace'`）并调用 `fontTools.subset.Subsetter` 剔除 PUA SF Symbols（保留 `U+F8FF` 及全部 1,764 个标准 Unicode 字形、`wdth`/`wght` 可变轴与 GSUB/GPOS 特性）；`SFProText-VF.ttf` 边界收敛至 `head=(-612, 1960)`（总高比 `1.256`），体积 `2,543,572` 字节；并在 `scripts/build_zip.py` 增加 `bbox_ratio < 1.4`、`ymax_ratio < 1.1` 与 `file_size > 1_000_000` 断言。
- **验证结果**：真机重启后 `dumpsys` 实测 `big_time` 恢复至 `73,95-423,266`（高度 `171 px`）、`date_time` 高度 `46 px`、`normal_control_center_date_view` 高度 `50 px`。

