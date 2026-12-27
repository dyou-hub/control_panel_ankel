# 实现与验证记录

## 交付状态

当前是待编译验收的 RustDesk 定制源码，尚未交付经过验证的四平台安装包。2K／60 FPS、四端互通、电脑重启后登录界面控制均是验收目标，不是已测得的结果。

已通过：两项新增 Flutter 配对单元测试、新增配对界面／输入策略／测试的 Dart 静态分析、新增 Rust 文件格式化、PowerShell 脚本语法检查、工作流 YAML 解析、actionlint 工作流检查和 `git diff --check`。另外检查了接入功能的六个现有 Dart 文件，没有分析错误；存在上游已有的提示和警告，没有扩大范围修改。

尚未通过：完整 Rust／Flutter 编译、Rust 会话握手测试、完整 Flutter 测试集、双机视频与文件传输、重启登录界面以及四平台真机互通。构建工具和依赖保存在 `.tools/`，不进入源码包。

本地 vcpkg 编译器探测和 AOM 媒体库编译已通过，其余原生依赖尚未全部构建完成；中文路径传入 CMake 环境变量有编码问题，构建时使用临时英文盘符。Flutter 依赖已经按锁文件补齐，桌面插件生成遇到 Windows 符号链接权限要求，配对测试通过 `flutter test --no-pub` 运行。完整 Flutter 本地构建还需要 CI 的 `bridge-artifact`；按工程 `AGENTS.md` 要求没有在本地运行桥接生成器。

## Windows／Android 发布整理

定制版文档已集中到 `docs/lan`，打包版本和平台说明集中到 `packaging/lan`，本地源码包集中到 `dist/source`，历史草稿集中到 `dist/archive`。正式输出采用 `dist/releases/<版本>/Windows`、`Android`、`Source` 三个目录。

已新增并通过四项发布打包测试：平台目录分离和源码／校验表、拒绝验证构建和不同提交、拒绝产物变化、拒绝 debuggable APK。只读 Actions 工作流已通过 actionlint，包含固定安卓签名、APK 验证、Windows MSI 构建与临时 runner 安装／服务启动测试，以及总包组装。

已经在本机私有目录创建固定安卓发布密钥，并通过加密 keystore 读回及证书／私钥匹配验证。私钥和密码不进入源码或发布包。发布版本、Cargo 版本和 Flutter 版本／versionCode 的一致性检查已通过。

**当前仍没有真实的 MSI 或 APK，也没有执行这次修改后的 GitHub Actions 发布构建工作流。** `dist/releases/pending` 只记录待构建状态。需要将最新源码上传到自己的 GitHub 仓库并配置签名 secrets，才能执行完整构建。安装／启动测试是工作流中待执行的步骤，不能写成已验收通过。

## 现有代码改动范围

GitHub 上传准备已另行检查：中文项目 README 已替换首页，上游 README 移至 `docs/upstream` 归档。修正过宽的忽略规则，避免从 ZIP 创建新仓库时丢失原有的图标与构建脚本；新增 `prepare-github.ps1` 在新仓库中暂存源码并恢复 30 个原始可执行文件模式。已使用 Windows PowerShell 在临时新仓库中完成实际导入检查，未创建远程仓库、提交或推送。这些调整不改变应用运行时行为。

已检查现有文件的改动，保留特性关闭时的原有路径，没有修改 `hbb_common` 子模块版本或源码。以下文件的现有运行路径因需求必须接入新功能：

| 文件 | 改动原因和影响路径 |
| --- | --- |
| `Cargo.toml`、`src/lib.rs`、`libs/base/src/config/keys.rs` | 默认启用局域网特性，注册独立模块和配置键。 |
| `src/client.rs` | 局域网模式在原联网连接路径前进入已配对 IP 的直接加密连接。 |
| `src/server.rs` | 局域网模式拒绝公网来源与未加密会话，沿用已有身份交换和后续访问授权。 |
| `src/rendezvous_mediator.rs` | 用独立启动函数运行直连服务与局域网发现，沿用停止服务、清理和媒体能力检查；跳过公网注册与更新任务。 |
| `src/common.rs` | 在局域网模式阻止公网 NAT／IPv6 探测、服务器测速和更新检查，停止提供在线 API 地址。 |
| `src/ipc.rs` | 本机就绪状态取自直连监听，避免依赖公网注册状态。 |
| `src/ui_interface.rs` | 通过现有配置接口提供局域网能力、地址解析和画质配置，无新增桥接接口。 |
| `src/keyboard.rs` | 原生键盘捕获路径加入右 Ctrl／F12 的本地释放事件。 |
| `flutter/lib/common.dart` | 连接前完成配对并使用规范化 IP；向界面提供局域网模式与释放键。 |
| `flutter/lib/desktop/pages/desktop_home_page.dart`、`flutter/lib/mobile/pages/connection_page.dart` | 增加设备地址、公钥和配对入口；桌面局域网模式以该入口替换公网 ID 展示，并提供适合该卡片的面板宽度和纵向滚动。 |
| `flutter/lib/models/input_model.dart`、`flutter/lib/models/model.dart` | Flutter 输入与原生事件接入释放操作，调用已有离开画面和相对鼠标退出逻辑。 |
| `flutter/lib/common/widgets/toolbar.dart`、`flutter/lib/desktop/pages/remote_tab_page.dart` | 提供释放操作并显示实际选中的释放键。 |
| `flutter/lib/utils/multi_window_manager.dart` | 桌面设备切换先关闭旧控制窗口再建立新窗口，文件传输窗口独立保留。 |
| `flutter/lib/utils/http_service.dart` | 局域网模式直接返回离线结果，阻止应用内在线请求。 |
| `.gitignore` | 排除项目本地工具和输出包，保留必需源码图片和脚本，避免新仓库初次导入时遗漏构建输入。 |
| `README.md` | 改为本项目的中文 GitHub 首页，说明功能目标、真实完成状态、使用和发布步骤；上游说明保留在 `docs/upstream`。 |
| `flutter/android/app/build.gradle` | 仅在签名属性显式提供 storeType 时采用该类型，使固定 PKCS12 发布密钥可用；原有未设置该属性的构建路径不变。 |

配对界面、直连逻辑、测试、构建脚本和只读四端工作流放在新增文件中。上游共用构建工作流保持原有内容；局域网工作流单独保留产物，只读仓库权限即可运行。正式安卓签名使用用户自己的私有密钥，不依赖上游发布凭据。本次发布整理没有扩大 Rust／Dart 运行时代码的改动范围；已有构建脚本只调整输出目录与源码导出保护。

## 需要实际验证的边界

- macOS 屏幕录制／辅助功能、Android 屏幕采集／无障碍、Linux X11／Wayland／登录管理器必须分别测试。
- 磁盘加密的开机前解锁界面不等同于操作系统登录界面。
- 设备 IP 变化后需要用新地址重新配对原公钥；目前配对按地址保存。
- 局域网地址限制不代表物理网络隔离，仍需正常的路由和防火墙配置；首次配对应现场核对公钥。
- 正式分发需要单独的应用标识、平台签名和安装升级策略；当前沿用上游标识作为测试定制版。
