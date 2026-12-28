# 实现与验证记录

## 第 6 次构建与复用发布

GitHub 第 6 次构建（run `52123477179`，提交 `a152c378d4906db959e079d3f41f298efee2d5eb`）的 Windows、Android 和总包任务均成功，MSI／APK／完整发布 ZIP／对应源码已经生成。该整轮显示取消是因为 Intel Mac 任务取消，不影响这些已成功的任务。此次发布范围仅 Windows x64 与 Android ARM64。

新增独立的已有产物发布入口，校验原始 Actions ZIP 摘要、构建任务、提交、清单、全部文件哈希、证书记录和完整总包内容，再在 GitHub 端上传和发布预览版。保留原安装包和 ZIP 字节，不重新编译或重导出源码，不在本机传输大文件。新增两项复用校验测试，合计八项打包测试通过。该次改动仅新增发布脚本、工作流与测试，并更新本记录；既有应用文件和运行路径未修改。正式发布结果以该发布任务和 Releases 页面为准。

## 交付状态

当前是待编译验收的 RustDesk 定制源码，尚未交付经过验证的四平台安装包。2K／60 FPS、四端互通、电脑重启后登录界面控制均是验收目标，不是已测得的结果。

已通过：两项新增 Flutter 配对单元测试、新增配对界面／输入策略／测试的 Dart 静态分析、新增 Rust 文件格式化、PowerShell 脚本语法检查、工作流 YAML 解析、actionlint 工作流检查和 `git diff --check`。另外检查了接入功能的六个现有 Dart 文件，没有分析错误；存在上游已有的提示和警告，没有扩大范围修改。

待完成：完整 Rust／Flutter 原生编译、Rust 会话握手测试、双机视频与文件传输、重启登录界面以及四平台真机互通。GitHub macOS ARM64 runner 上的完整 Flutter 测试步骤已通过；本地完整 Flutter 测试为 203 项通过、2 项跳过、1 项失败，失败项是已有的下载目录符号链接测试，原因是当前 Windows 账户缺少创建符号链接的权限。构建工具和依赖保存在 `.tools/`，不进入源码包。

本地 vcpkg 编译器探测和 AOM 媒体库编译已通过，其余原生依赖尚未全部构建完成；中文路径传入 CMake 环境变量有编码问题，构建时使用临时英文盘符。Flutter 依赖已经按锁文件补齐，桥接文件从本项目 CI 的 `bridge-artifact` 下载；按工程 `AGENTS.md` 要求没有在本地运行桥接生成器。使用真实生成类型完成接入文件的 Dart 分析，没有分析错误，上游已有警告仍保留。

## Windows／Android 发布整理

定制版文档已集中到 `docs/lan`，打包版本和平台说明集中到 `packaging/lan`，本地源码包集中到 `dist/source`，历史草稿集中到 `dist/archive`。正式输出采用 `dist/releases/<版本>/Windows`、`Android`、`Source` 三个目录。

已新增并通过四项发布打包测试：平台目录分离和源码／校验表、拒绝验证构建和不同提交、拒绝产物变化、拒绝 debuggable APK。只读 Actions 工作流已通过 actionlint，包含固定安卓签名、APK 验证、Windows MSI 构建与临时 runner 安装／服务启动测试，以及总包组装。

已经在本机私有目录创建固定安卓发布密钥，并通过加密 keystore 读回及证书／私钥匹配验证。私钥和密码不进入源码或发布包。发布版本、Cargo 版本和 Flutter 版本／versionCode 的一致性检查已通过。

**当前尚未发布真实 MSI 或 APK。** 最新源码已推送到 `dyou-hub/control_panel_ankel`，固定安卓签名 secrets 已加密配置到该仓库，四平台 Actions 构建正在执行。Release 仍为草稿；`dist/releases/pending` 只记录待构建状态。安装／服务启动测试必须等待 Windows 构建完成，不能写成已验收通过。

构建排障只修复了三处实际阻塞：Windows runner 缺少 `unzip` 时改用校验过哈希的 Flutter 官方 ZIP 与 PowerShell 解压；两个旧 Flutter 测试替身补充已有配置读取接口；局域网 IPv6 判断改用 Rust 1.75 可用的前缀判断。受影响的 28 项 Flutter 测试、本次 IPv6 判断的 Rust 1.75 边界测试和四项打包测试均已通过。没有修改原有符号链接测试，也没有升级工程 Rust 工具链。

随后安卓 Rust 核心和 Release APK 均已编译成功，发布校验在 ARM64 分包的 versionCode 上失败：Flutter 3.24.5 的 `--split-per-abi` 为 ARM64 加上 2000，实际应为 2073，原校验误用基础编号 73。已修正校验，并以一项测试覆盖正确编号与三个错误编号；当前五项打包测试均通过。新增只读 APK 打包恢复工作流，核对原构建 run／源码提交，复用该提交已编好的核心库和桥接文件，仅重做签名 APK 打包。它不重启正在运行的 Windows 构建，也不改变应用代码。

Linux x64 已构建通过，完整 Flutter 测试 205 项通过、1 项跳过。Windows 与 macOS Apple Silicon 应用已编译完成，Rust 测试仍在运行。安卓校验另补充 `Signer (minSdkVersion=…, maxSdkVersion=…)` 证书标签支持，仍要求签名工具验证成功且只存在一个不同的证书摘要；拒绝冲突证书的回归测试已加入，当前六项打包测试均通过。APK 恢复任务显式安装 Java 17，并在校验前保留诊断用候选包，防止校验脚本问题造成重复打包。

新增独立 GitHub 组装／发布工作流，以只读权限核对已完成任务、下载产物并组装。仅最后一个上传预览版的 job 使用 `contents: write`；该权限用于用户已要求的 GitHub Release 发布，不授予应用构建 job。默认仍只更新草稿，必须显式选择发布。这样可避免大型安装包经本地下载后再次上传；上传前后均核对 SHA-256。当前这条发布流程尚待运行验证。

实际 APK 日志使用 `V2 Signer` 标签，其证书 SHA-256 已与项目发布证书核对一致；解析器已增加该格式测试。保留的候选 APK 支持只重跑校验，无需重新编译。macOS ARM64 的完整 Rust 测试为 286 项通过、1 项失败：旧握手数量测试使用 `192.0.2.*` 公网示例地址，被局域网规则拒绝。仅将该测试的两个模拟地址改成 `10.255.0.*`，保持每个连接不同地址的原意，不放宽应用访问限制；这个测试修复也适用于 Windows。

新增独立桌面恢复流程：生产应用仍从原始提交编译，在应用编译后仅修正测试地址，再运行完整测试和安装器检查；候选二进制在测试前保留，依赖缓存不再受上游 master 分支名限制。发布流程可在 GitHub 后台等待指定任务，全部通过才组装和发布，失败或超时则停止。无需在聊天中持续等待或反复下载。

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
| `flutter/test/shortcut_model_test.dart`、`flutter/test/account_password_login_test.dart` | 只补全测试替身的配置读取接口，保持这些旧测试原先的非局域网模式；不改变应用运行时行为。 |
| `src/server/connection.rs` | 仅将握手数量测试中的两个公网示例地址换成局域网模拟地址，以适配默认启用的局域网来源限制；应用运行路径没有变化。 |

发布排障另修改新增模块 `src/lan_only.rs` 的 IPv6 私有／链路本地地址判断，保留原有允许范围并兼容 Rust 1.75；新增边界断言覆盖 `fc00`、`fe80`、`febf` 与相邻拒绝范围。新增工作流 `.github/workflows/lan-build.yml` 的 Windows SDK 安装及自定义引擎目标目录改用实际 Flutter 路径；新增打包脚本 `scripts/lan/release.py` 将英文安装说明纳入发布 ZIP。此次排障没有扩大已有共享运行路径或子模块的改动范围。

配对界面、直连逻辑、测试、构建脚本和只读四端工作流放在新增文件中。上游共用构建工作流保持原有内容；局域网工作流单独保留产物，只读仓库权限即可运行。正式安卓签名使用用户自己的私有密钥，不依赖上游发布凭据。本次发布整理没有扩大 Rust／Dart 运行时代码的改动范围；已有构建脚本只调整输出目录与源码导出保护。

## 需要实际验证的边界

- macOS 屏幕录制／辅助功能、Android 屏幕采集／无障碍、Linux X11／Wayland／登录管理器必须分别测试。
- 磁盘加密的开机前解锁界面不等同于操作系统登录界面。
- 设备 IP 变化后需要用新地址重新配对原公钥；目前配对按地址保存。
- 局域网地址限制不代表物理网络隔离，仍需正常的路由和防火墙配置；首次配对应现场核对公钥。
- 正式分发需要单独的应用标识、平台签名和安装升级策略；当前沿用上游标识作为测试定制版。
