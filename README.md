# kpad-ios-fonts

REDMI K Pad 2（HyperOS 4 / Android 16）iPadOS 字体改造模块：西文/数字使用 **SF Pro Text VF**，中文使用 **经典苹方 SC**（Light 300 / Regular 400 / Medium 500 / Semibold 600 四个静态字重），全量通过 `post-fs-data.sh` 无系统分区写入（bind mount）生效，禁用模块并重启即可完整恢复原厂 MiSans。

## 一键安装

从 GitHub Release 下载 `kpad-ios-fonts-v1.0.0.zip` 与 `install.sh`：

- **电脑端一键刷入**（需连接 `adb` 且已授权 Root）：

```bash
bash scripts/install.sh
```

- **手机端直接刷入**：在 SukiSU / KernelSU 管理器中选择 `kpad-ios-fonts-v1.0.0.zip` 安装并重启，或执行：

```sh
/data/adb/ksud module install /sdcard/Download/kpad-ios-fonts-v1.0.0.zip
reboot
```

## 目录结构

```
module/          KernelSU / SukiSU 模块脚本（module.prop、customize.sh、post-fs-data.sh、uninstall.sh）
etc/             已修补的 HyperOS 4 字体配置 XML（补齐 MiSans / mipro-* 真实家族以适配 Flutter/Skia）
scripts/         字体提取与元数据修补、XML 修补、打包与一键安装脚本
docs/            HyperOS 4 字体机制逆向过程与踩坑总结（EXPERIENCE.md）
testweb/         WebView 300–700 字重渲染验证页
```

## 从源码自行构建（需自备字体）

仓库源码本身不包含苹果字体二进制文件，如从源码重新打包：

1. 将字体放入 `src/sfpro/SF-Pro.ttf` 与 `src/pingfang-classic/PingFangSC-{Light,Regular,Medium,Semibold}.ttf`。
2. 准备设备原始 XML 备份于 `backup/xml/`（或直接使用仓库内的 `etc/*.xml`）。
3. 使用 `fontTools` 处理字体并打包：

```bash
python scripts/prepare_fonts.py
python scripts/prepare_classic_pingfang.py
python scripts/patch_xmls.py
python scripts/build_zip.py
```

输出产物位于 `dist/kpad-ios-fonts-v1.0.0.zip`。
