# 局域网远程控制 · RustDesk LAN

基于 [RustDesk 1.5.5](https://github.com/rustdesk/rustdesk/releases/tag/1.5.5) 二次开发的局域网远程控制项目。目标是在没有互联网、没有固定服务器节点的环境下，让自己的设备直接连接、远程操作并互传文件。

**当前状态：源码开发与构建验收阶段。尚未生成经过验证的 Windows MSI 或 Android APK；不能把源码 ZIP 当作安装包。**

[使用指南](docs/lan/使用指南.zh-CN.md) · [上传 GitHub](docs/lan/GITHUB_UPLOAD.zh-CN.md) · [项目结构](docs/lan/项目结构.zh-CN.md) · [发布流程](docs/lan/发布流程.zh-CN.md) · [验证记录](docs/lan/IMPLEMENTATION_STATUS.zh-CN.md)

## 功能与目标

| 项目 | 说明 |
| --- | --- |
| 局域网直连 | 已加入独立 LAN 连接路径，使用设备发现或手动 IP，无需固定协调服务器。 |
| 离线运行 | 已加入公网注册、网络探测和更新请求的局域网模式限制，完整断网验收待执行。 |
| 配对与访问授权 | 现场核对被控端公钥并保存在本机，连接仍需访问密码或现场同意。 |
| 双向文件传输 | 复用上游实现，受操作系统文件权限限制，待设备互通验收。 |
| 高画质 | 提供文字、视频、游戏配置；2K／60 FPS 是待验证的性能目标。 |
| 输入释放 | 电脑主控支持右 Ctrl、F12 与工具栏释放操作，待真机验收。 |
| 设备管理 | 保存多台设备，桌面控制端按顺序切换控制会话。 |
| 无人值守 | 电脑通过安装后台服务实现；重启后登录界面控制仍需逐平台验证。 |

目标平台为 Windows、macOS、Android、Linux，主控与被控都在目标范围内。目前已接入四端构建入口，尚未完成四端编译、互通和真机验收。Windows／Android 另有分目录发布打包流程。

## Windows 和安卓分别用哪个文件

构建成功后，优先从 Actions 下载 **`lan-release-windows-android`**，解压后的版本目录为：

```text
1.5.5/
├─ Windows/
│  ├─ Installer/       Windows x64 MSI 安装包
│  ├─ Portable/        rustdesk.exe、DLL、data 等完整程序文件
│  ├─ 使用说明.txt
│  └─ LICENCE
├─ Android/            Android ARM64 正式签名 APK
├─ Source/             与本次构建对应的完整源码
├─ 使用指南.md
├─ release-manifest.json
└─ SHA256SUMS.txt
```

- **Windows：**双击 `Windows/Installer` 中的 MSI。临时运行可打开 `Windows/Portable/rustdesk.exe`，须保留整个程序目录。
- **安卓：**将 `Android` 中的 APK 传到手机安装。
- **源码 ZIP：**用于上传和构建，不是 Windows 或安卓 App。

该定制版沿用上游的应用和服务标识。Android 的测试包与正式包如果签名不同，不能直接覆盖升级。

## 连接设备

1. 两台设备接入允许互访的同一局域网，有线与 Wi-Fi 可以混用。
2. 被控端打开软件，查看本机局域网地址并复制完整配对公钥。
3. 主控端点击“配对并连接设备”，输入地址、公钥和设备备注。
4. 完成密码验证或被控端现场同意，再开始控制和文件传输。
5. 电脑主控使用右 Ctrl、F12 或工具栏释放输入。

默认控制端口为 TCP 21118，发现端口为 UDP 21119。网络隔离或防火墙可能阻止设备互访。

Windows 被控电脑需要无人值守时，应完成后台服务安装并设置访问密码。Android 被控设备需要现场确认屏幕采集授权，并按需要启用无障碍和文件访问权限；安卓仅作主控时不需要启动屏幕共享。

## 上传自己的 GitHub 并构建

1. 解压 `dist/source/lan-source-only-*.zip` 中的最新源码包。
2. 使用 GitHub Desktop 在新文件夹创建自己的仓库，例如 `lan-remote-control`，将解压后的全部内容复制到仓库根目录。保留 `.github`、图标资源、构建脚本和 `libs/hbb_common`。
3. 在新仓库根目录运行 `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\lan\prepare-github.ps1`，恢复构建脚本权限并准备本地提交，再回到 GitHub Desktop 提交和上传。
4. 在仓库的 Actions secrets 中配置四个固定安卓签名值：
   - `ANDROID_RELEASE_KEYSTORE_BASE64`
   - `ANDROID_RELEASE_STORE_PASSWORD`
   - `ANDROID_RELEASE_KEY_PASSWORD`
   - `ANDROID_RELEASE_KEY_ALIAS`
5. 打开 Actions → **LAN remote control - four platforms** → **Run workflow**，选择默认分支并勾选 `release`。
6. 相关构建与检查成功后，下载 **`lan-release-windows-android`**。

完整步骤见 [上传 GitHub 与发布安装包](docs/lan/GITHUB_UPLOAD.zh-CN.md)。仅验证源码编译时可以取消 `release`，这类输出不会生成正式总包。

维护者原开发目录中的固定签名材料保存在 `.tools/signing/android-release/`；`github-secrets.json` 的四项分别填入仓库的同名 secret。私钥和密码不在源码包中，须单独备份，不要作为仓库文件上传。从公开源码另建独立项目的开发者应创建自己的签名。

工作流使用只读仓库权限保存构建产物，不会自动创建 GitHub Release。需要向他人提供下载时，在构建与实际验收后手动创建 Release，附上安装包、校验表和对应源码。Windows 商业代码签名与 macOS 公证尚未配置。

## 项目目录

```text
src/                       Rust 运行时与局域网连接模块
flutter/                   共用界面及各平台工程
libs/                      屏幕采集、输入、协议、文件传输等基础库
scripts/lan/               环境准备、源码导出、签名与发布打包脚本
packaging/lan/             版本配置、源码执行权限清单和平台说明模板
docs/lan/                  定制版使用、架构、构建与验证记录
docs/upstream/             上游 README 归档
.github/workflows/         四平台构建与发布总包组装
.tools/                    本机工具、缓存和私有签名材料，不上传
.build/                    临时构建输入，不上传
dist/source/               可上传 GitHub 的源码 ZIP
dist/releases/<版本>/      Windows、Android、Source 发布文件夹
```

Cargo、Flutter 配套构建入口及许可证保留在根目录，以便沿用上游工具链。详细分层见 [项目结构](docs/lan/项目结构.zh-CN.md)。

## 本地开发

Windows 需要 Git、Python、Visual Studio C++ 工具链与 Windows SDK。建议使用英文构建路径；本机曾遇到中文路径传入 vcpkg／CMake 环境变量时的编码问题。

```powershell
.\scripts\lan\bootstrap-windows.ps1
.\scripts\lan\prepare-native-windows.ps1
```

按工程约定，原生桥接文件由 CI 生成。将同一源码版本的 `bridge-artifact` 解压到仓库根目录，再运行：

```powershell
.\scripts\lan\build-windows.ps1
```

单平台本地构建输出位于 `dist/build/Windows`；完整发布总包由工作流组装。更多说明见 [构建文档](docs/lan/README.zh-CN.md) 与 [发布流程](docs/lan/发布流程.zh-CN.md)。

## 验证进度

本机已通过两项配对 Flutter 测试、四项发布打包测试、相关 Dart 静态检查以及工作流检查。完整应用编译、MSI 安装／服务启动、签名 APK 和四端互通仍需执行 Actions 与真机验收。

首轮测试环境：两台 Windows 11，主控 1080p，被控 2K，一台网线、一台 Wi-Fi。重点验证断网配对、文件互传、输入释放、重启登录界面和实际帧率。Release 编译模式不代表这些验收已经完成。

当前记录和改动范围见 [实现与验证记录](docs/lan/IMPLEMENTATION_STATUS.zh-CN.md)。

## 上游与许可证

- 上游：[rustdesk/rustdesk](https://github.com/rustdesk/rustdesk)，基于 1.5.5，提交 `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`。
- 许可证：[AGPL-3.0](LICENCE)，保留上游版权和许可信息。
- 上游说明：[README 归档](docs/upstream/README.md)。

本项目是独立维护的定制版本，不是 RustDesk 官方发行版。分发与修改请遵守仓库中的许可证。
