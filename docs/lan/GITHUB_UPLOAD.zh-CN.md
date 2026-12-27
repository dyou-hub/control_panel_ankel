# 上传 GitHub、构建和发布安装包

这三个操作分开完成：先把源码放进自己的仓库，再运行 Actions 构建，最后把经过检查的安装包放到 GitHub Releases。现在可以上传源码，但当前还没有经过完整构建验证的 MSI 或 APK。

## 1. 准备最新源码

使用 `dist/source/lan-source-only-*.zip` 中时间最新的文件，解压到临时文件夹。包内已经包含中文 `README.md`、完整程序源码、图标、构建脚本、`libs/hbb_common` 和 `.github/workflows`。

不要只把 ZIP 当成一个文件上传：仓库根目录应直接显示 `README.md`、`Cargo.toml`、`flutter/`、`src/`、`libs/`、`.github/`。

签名材料仍留在**原开发目录**的 `.tools/signing/android-release/` 中，不会随源码 ZIP 复制。先备份该私有目录，后面配置安卓签名时会用到。

## 2. 用 GitHub Desktop 创建自己的仓库

1. 打开 GitHub Desktop，登录自己的 GitHub 账号。
2. 从菜单选择 **File → New repository**。
3. 名称填写 `lan-remote-control`，说明可填写“基于 RustDesk 的离线局域网远程控制与文件传输”。本地路径选择新的英文目录，例如 `D:\Projects`。
4. 不额外生成 README、忽略规则或许可证，这些已包含在源码中。创建仓库后，它会位于 `D:\Projects\lan-remote-control`。
5. 把第一步解压出来的**全部内容**复制到这个仓库根目录，保留新仓库自己的 `.git`。源码包本身不带 `.git`。

这是一个全新的个人仓库，不会使用开发目录里指向上游 RustDesk 的远程地址。操作方式见 [GitHub Desktop 官方创建仓库说明](https://docs.github.com/en/desktop/overview/creating-your-first-repository-using-github-desktop)。

## 3. 准备本地提交并上传

在新仓库根目录打开 PowerShell，执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\lan\prepare-github.ps1
```

这条命令只为本次 PowerShell 进程设置执行策略。准备脚本会检查目录、排除签名和生成物、暂存源码，并恢复 ZIP 在 Windows 导入时丢失的构建脚本可执行权限；不会创建提交或推送远程仓库。

回到 GitHub Desktop：

1. 查看文件变化，填写提交说明，例如 `Add LAN remote control source and release workflow`，提交到当前默认分支。
2. 点击 **Publish repository**，选择自己的账号和仓库可见性。希望公开源码时取消私有选项；个人测试也可以先使用私有仓库。
3. 完成上传后打开仓库网页。首页应显示中文 README。
4. 确认 `.github/workflows/lan-build.yml`、`flutter/ndk_arm64.sh`、安卓图标和 `libs/hbb_common/src/lib.rs` 都能在网页上看到。

源码包已排除 `.tools`、`.build`、`dist`、Git 历史和签名密码。原有过宽的图片与脚本忽略规则也已修正，避免新仓库漏传图标或安卓构建脚本。

## 4. 配置安卓正式签名

在仓库网页进入 **Settings → Secrets and variables → Actions**，选择新增仓库 secret，逐项添加下列名称和值。路径与操作见 [GitHub 官方 secrets 说明](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)。

| 名称 | 值从哪里取 |
| --- | --- |
| `ANDROID_RELEASE_KEYSTORE_BASE64` | 原开发目录 `.tools/signing/android-release/github-secrets.json` 的同名值 |
| `ANDROID_RELEASE_STORE_PASSWORD` | 同一 JSON 的同名值 |
| `ANDROID_RELEASE_KEY_PASSWORD` | 同一 JSON 的同名值 |
| `ANDROID_RELEASE_KEY_ALIAS` | 同一 JSON 的同名值 |

复制的是每项的值，不带 JSON 的引号、逗号和外层花括号。不要把整个 JSON 文件、私钥或密码当作仓库文件上传，也不要发到聊天中。后续更新 APK 必须继续使用同一签名。

从别人的源码重新开始独立项目时，不会拿到维护者的签名；应按 [发布流程](发布流程.zh-CN.md) 创建和保存自己的密钥。

## 5. 运行四平台构建

1. 打开仓库的 **Actions** 页面，启用该仓库的工作流。
2. 选择 **LAN remote control - four platforms**。
3. 点击 **Run workflow**，选择默认分支，保留 `release` 勾选，然后运行。
4. 等待构建和检查完成。首次需要下载 SDK、生成桥接文件和编译媒体库，耗时取决于 runner 和依赖网络。

手动运行要求工作流文件已存在于默认分支，见 [GitHub 官方手动运行说明](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)。只想检查编译而尚未配置签名时，取消 `release`；此时不会生成正式 Windows／Android 总包。

该工作流只需要只读仓库权限，不需要改成仓库读写权限，也不需要额外的个人访问令牌。

## 6. 下载 Windows 和安卓软件

相关任务成功后，在本次运行页面的 **Artifacts** 中下载 **`lan-release-windows-android`**。它包含版本目录和总 ZIP：

```text
1.5.5/
├─ Windows/
│  ├─ Installer/    Windows MSI 安装包
│  └─ Portable/     完整 Windows 程序目录
├─ Android/         正式签名 APK
├─ Source/          对应源码 ZIP
├─ 使用指南.md
├─ release-manifest.json
└─ SHA256SUMS.txt
```

单独的 `lan-windows-x86_64`、`lan-windows-installer-x86_64`、`lan-android-aarch64` 是原始平台产物；优先下载总包更容易区分。

macOS 和 Linux 仍保留在各自 artifact 中。`bridge-artifact` 是本地继续编译使用的桥接源码，不是 App。

## 7. 放到 GitHub Releases 供别人下载

先实际检查两台 Windows 电脑的连接、配对、文件互传和输入释放，再按 Android 的现场授权流程检查互通。2K／60 FPS、重启登录界面和其余平台的测试结果要如实记录。

1. 在仓库页面进入 **Releases**，起草一个新版本。
2. 使用自己的标签，例如 `v1.5.5-lan.1-preview`，确保标签对应本次构建的源码提交。
3. 标题填写“RustDesk LAN 1.5.5 预览版”，版本说明中记录实际完成的测试与已知限制。
4. 附上 `RustDesk-LAN-1.5.5-release.zip`、`SHA256SUMS.txt` 和对应源码 ZIP；也可附上单独的 MSI 与 APK。
5. 首次真机验收未完成时选择预发布标记，先保存草稿核对附件，再发布。

这一步由你手动完成，Actions 不会自动替你对外发布。界面操作见 [GitHub 官方 Release 说明](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)。

GitHub 自动生成的 Source code 下载项是源码，Windows 和 Android 用户应下载你附加的安装包或总包。

## 常见情况

- **没有手动运行按钮：**检查默认分支中是否有 `.github/workflows/lan-build.yml`，不要把源码多套一层目录。
- **准备脚本拒绝上游仓库：**应在新建的个人仓库中放入导出的源码，而不是在原开发目录运行该脚本。
- **签名预检查失败：**核对四个 secret 的名称和值；没有签名时先取消 `release` 进行验证构建。
- **构建失败：**保留本次运行链接和失败步骤日志；不要把失败的构建写成已完成的正式版。
- **Windows 本地构建路径问题：**建议使用英文目录。本机曾遇到中文路径传入 vcpkg／CMake 环境变量的编码问题。

本定制版基于 RustDesk，保留 `LICENCE`、版权及上游来源说明。更多功能和构建边界见 [项目首页](../../README.md)、[发布流程](发布流程.zh-CN.md) 和 [验证记录](IMPLEMENTATION_STATUS.zh-CN.md)。
