# 🐸 naiwa-deleter —— 召唤奶蛙吃掉文件

右键一个文件 → **「召唤奶蛙吃掉它」** → 常驻在后台的奶蛙才从离文件近的那一侧屏幕边跑出来，站到文件旁边：

1. 先捧腹大笑 **1~3 秒**；
2. 抬手指向文件、头往文件那边歪一点，问 **「是它吗？」**，下面弹出「是 / 不是」；
3. 点「是」→ 再大笑几秒 → 用 `drag.nwp` 的 0~18 帧张大嘴接住文件 → 闭嘴咀嚼 3 下 → 咽下去（进回收站）→ 打个嗝 → 跑出屏幕消失；
4. 点「不是」→ 用 `feed.nwp` 的发蔫表情停 1 秒，说一句「那算了～」→ 跑走，不删文件。

**常驻的是后台托盘进程，不是奶蛙本身**：双击 exe 只会出现托盘图标，不会让奶蛙跑到桌面上；只有右键文件选择菜单后，奶蛙才出现，演完就消失，托盘继续待命。

奶蛙的模型、走路、大笑、发蔫和指向姿势来自 `repo/naiwa-desktop-pet`（最主要）、`repo/naiwa-pet-v2.5.1` 和 `repo/NaiJia`；动作帧统一到 640×618 的透明画布，脚底锚点一致，切换姿势不会跳。吃的动作不是大笑帧：它是 `drag.nwp` 的 0~18 帧（闭嘴→张大嘴）；“不是”用 `feed.nwp` 的 1 秒发蔫，具体对照见 [`docs/repo-actions.md`](docs/repo-actions.md)。音效用 `naiwa-desktop-pet/原版笑声.wav`，它也是原版 C# `Assets.AudioPath` 指向的同一份文件。

## 安装与使用

### Windows

1. 拿到 `dist\NaiwaDeleter.exe`（自己打包见下文），**双击运行一次**：它只会缩到系统托盘常驻，并把右键菜单写进注册表；**不会**召唤奶蛙。托盘会弹一条「奶蛙已常驻后台」的提示。
2. 在桌面或任意文件夹里右键文件 → **召唤奶蛙吃掉它** → 奶蛙这时才跑出来。
   - Windows 11 默认把第三方菜单收进「显示更多选项」，点开后才能看到；Windows 10 会直接显示在右键菜单里。
3. 退出常驻进程：右键托盘图标 → **退出奶蛙**，或者运行 `NaiwaDeleter.exe --quit`。
4. 卸载右键菜单：`NaiwaDeleter.exe --unregister`（会同时让正在运行的常驻实例退出）。
5. 如果把 exe 挪到了别的文件夹：先退出旧的常驻实例，再双击新位置的 exe 一次，让菜单指向新路径（菜单里存的是绝对路径）。

### macOS

macOS 没有注册表，对应的是 Finder 的「快速操作」。

#### 直接下载 App（推荐）

[macOS 测试版下载](https://github.com/WeiMengXSss/naiwa-deleter/releases/tag/v2.0.0-macos-preview.1)目前发布在贡献者的 fork；后续正式版可在[本项目 Releases 页面](https://github.com/wmfan2002-cloud/naiwa-deleter/releases)下载。需要 macOS 14 Sonoma 或更新版本；M 系列芯片选择 `arm64`，Intel 芯片选择 `x86_64`。**不需要安装 Python、Git 或 Xcode。**

1. 解压 ZIP，把 `NaiwaDeleter.app` 拖入「应用程序」。
2. 双击安装包里的 `Install Finder Menu.command`，安装 Finder 右键菜单并启动 App。
3. 右键文件 → **快速操作 / 服务 → 召唤奶蛙吃掉它**。

首次打开如被系统拦截，先尝试打开，再到「系统设置 → 隐私与安全性」中选择「仍要打开」。App 使用本地临时签名，尚未经过 Apple 公证。卸载右键菜单可双击 `Uninstall Finder Menu.command`。完整说明也附在 ZIP 中。

#### 从源码打包

```bash
python3 -m venv .venv
source .venv/bin/activate
bash scripts/build_macos.sh                   # 产出 dist/NaiwaDeleter.app（不显示 Dock 图标）
bash scripts/install_macos_quick_action.sh    # 安装右键菜单，默认指向 dist/NaiwaDeleter.app
```

装好后右键文件 → **服务 / 快速操作 → 召唤奶蛙吃掉它**。第一次点会启动常驻实例（菜单栏出现奶蛙图标），之后每次右键都交给它；奶蛙演完消失，菜单栏图标还在。退出常驻：点菜单栏奶蛙图标 → **退出奶蛙**，或运行 `NaiwaDeleter.app/Contents/MacOS/NaiwaDeleter --quit`。如果菜单里没有：系统设置 → 隐私与安全性 → 扩展 → 访达，勾上它。

Mac 版使用鼠标位置确定奶蛙出现的位置；召唤时尽量让鼠标留在目标文件附近。它不需要请求控制 Finder 的自动化权限。若直接运行源码，也可在安装快速操作时用 `PYTHON=/绝对路径/.venv/bin/python` 指定已经安装依赖的解释器。

卸载：`bash scripts/uninstall_macos_quick_action.sh`。

> 打包脚本会进行本地临时签名。第一次打开自己打包的 App 仍可能被 macOS 拦（未经 Apple 公证），在「系统设置 → 隐私与安全性」里点「仍要打开」。快速操作的 `.workflow` 按 Automator 标准结构生成；如果没有正确出现，可以用 Automator 手动建一个：新建 → 快速操作 → 「工作流程收到」选「文件或文件夹」、位于「访达」→ 拖入「运行 Shell 脚本」→ 「传递输入」选「作为参数」→ 脚本写 `open -n -a "/路径/NaiwaDeleter.app" --args "$1"` → 保存为「召唤奶蛙吃掉它」。

## 从源码运行

需要 Python 3.9+。

```bash
pip install -r requirements.txt

python main.py                    # 常驻托盘，不召唤奶蛙
python main.py "某个文件.txt"      # 右键菜单的调用方式：交给常驻实例表演
python main.py --quit             # 让常驻实例退出
python main.py --demo             # 单次演示，不删文件，演完退出（调试用）
python main.py --demo --seed 3    # 固定随机种子，复现同一套节奏
python main.py --once "文件.txt"  # 单次表演，不常驻，演完退出（测试用）
python main.py --register         # 只注册 / 更新右键菜单（Windows）
python main.py --unregister       # 移除右键菜单，并让常驻实例退出
```

## 打包

```powershell
# Windows → dist\NaiwaDeleter.exe（单文件）
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

```bash
# macOS → dist/NaiwaDeleter.app + dist/NaiwaDeleter-macOS.zip
bash scripts/build_macos.sh
# 附上双击安装/卸载入口和使用说明 → dist/releases/NaiwaDeleter-macOS-{架构}.zip
bash scripts/package_macos_release.sh
```

GitHub Actions 的 `macOS release` 工作流程分别在 Intel 和 Apple Silicon 上原生打包、验证并运行演示。推送 `v*` 标签后，两个架构的 ZIP 和 SHA-256 校验文件会自动上传到该仓库的 GitHub Release；手动运行工作流程时，构建产物可从 Actions 页面下载。

单文件 exe 每次右键要先解压自己，大约 1~2 秒才出现奶蛙，属正常现象。打包只带入 `assets/naiwa/` 和笑声，不再带旧版精灵图，所以体积比 1.x 小。

## 项目结构

```
naiwa-deleter/
├── main.py                    # 入口：常驻/转发、--demo、--once、注册菜单
├── naiwa_deleter/
│   ├── app.py                 # 单次表演（跑近 → 大笑 → 指向问话 → 是/不是 → 吃掉 → 跑走）
│   ├── clips.py               # 从 assets/naiwa/ 按需读帧、缩放、镜像、缓存
│   ├── widgets.py             # 头顶气泡、「是 / 不是」按钮
│   ├── audio.py               # 奶蛙笑声（素材缺失时自动静音）
│   ├── locate.py              # Windows UIAutomation / macOS 鼠标位置
│   ├── platform_menu.py       # Windows 注册表 / macOS 快速操作
│   ├── resources.py           # 资源路径（兼容 PyInstaller 的 _MEIPASS）、安全日志
│   └── resident.py            # 常驻托盘：单实例、接收路径、排队表演
├── assets/
│   ├── naiwa/                 # 新的奶蛙帧序列 + manifest.json
│   ├── audio/naiwa_laugh.wav  # 原版笑声
│   └── icon.ico / .icns / .png
├── scripts/
│   ├── prepare_naiwa_assets.py   # 从 repo/ 重新生成 assets/naiwa/
│   ├── build_windows.ps1
│   ├── build_macos.sh
│   └── install/uninstall_macos_quick_action.sh
├── tests/demo_shots.py        # 跑一遍流程并在各阶段截图到 build/shots2/
├── docs/repo-actions.md       # repo 动作整理：每个 nwp 是什么、哪个能用来吃
└── repo/                      # 参考项目（本机保留，不纳入 git；运行时不需要）
```

> 仓库不包含 `dist/`、`build/`、`repo/`：克隆后按下面“打包”一节生成自己的 exe / app。

## 想改点什么

都在 `naiwa_deleter/app.py` 顶部：

- `PET_SCALE`：奶蛙大小（默认 0.243，人物约 150px 高，和 naiwa-pet 默认「中」号一样；改成 0.3 会更大，0.16 更小）。
- `WALK_SPEED`：走路速度（逻辑像素/秒）。
- `ASK_TEXTS / BYE_TEXTS / FULL_TEXTS / FAIL_TEXTS`：各阶段的台词。
- 大笑时长：`start_short_laugh` 里的 `rng.uniform(1.1, 2.7)`（第一次），`accept` 里的 `rng.uniform(2.6, 3.8)`（确认之后）。
- 歪头角度和指向虚线：`scripts/prepare_naiwa_assets.py` 的 `TILT_DEG`（负数是朝左文件的方向歪，镜像后自动朝右）。
- 右键菜单名在 `platform_menu.py` 的 `MENU_NAME`。
- 动画帧率在 `clips.py` / `app.py` 的 `pet.play(fps=...)`；`ClipView` 用的是 `PreciseTimer`，否则 Windows 默认粗计时器会把 30fps 拖到约 21fps。`CACHE_FRAMES` 已调到 200，足够缓存整段 136 帧大笑，不会播到一半反复读盘。

### 帧率说明

- 大笑：源素材就是 30fps，实际播放约 30fps，已经是原片上限。
- 走路：源 `walk.nwp` 是 10fps、8 帧；播放用 12fps（原版 C# 也是 12fps），循环约 0.67 秒。
- 吃：`eat_open` 是 `drag.nwp` 的 19 帧，按源 15fps 播，约 1.27 秒。
- 咀嚼：`eat_chew` 是 6 帧重组，12fps，约 0.5 秒。

没有强行把 15fps 的源帧插成 60fps：试过光流/交叉淡化插帧，角色边缘会出现明显重影，反而更假。要真正提高吃动作的帧率，需要重绘中间帧，不是调一个数字能解决的。

### 素材

`assets/naiwa/` 由 `python scripts/prepare_naiwa_assets.py` 生成：

- `walk/`：`repo/naiwa-desktop-pet/walk.nwp` 的 8 帧走路（10fps）。
- `laugh/`：`repo/naiwa-pet-v2.5.1/素材.nwp` 里第 25~160 帧（30fps，约 4.5 秒），第一次笑和确认后再笑都用它。
- `idle.png`：同一套素材的第 0 帧（吃完/拒绝后站着用）。
- `eat_open/`：`repo/naiwa-pet-v2.5.1/drag.nwp` 的 0~18 帧（15fps）。0 帧闭嘴，1~18 帧张大嘴，眼睛是正常的；原版悬停用的是 1~19，19 帧开始身体转向，所以这里在 18 帧停。
- `eat_chew/`：用 `drag/0018`（张嘴）和 `drag/0000`（闭嘴）交替 6 帧（12fps），做 3 次咀嚼。repo 本身没有咀嚼循环，这是用原包帧重组，不是新画的。
- `point.png / ask.png`：`repo/NaiJia/角色/奶蛙/定格.png` 的高清指向姿势；`ask.png` 是把这张图绕脚底旋转 8° 得到的歪头版（奶蛙没有脖子，整体微倾就是歪头）。
- 每帧都带 `manifest.json` 里的画布尺寸和脚底锚点，运行时按锚点站，不会因为换姿势上下跳。

`feed.nwp`（悬停结束后的发蔫表情）、`hold.nwp`（被抱）、`hunger.nwp`（乞讨）、`fat.nwp`（吃满 10 个后的胖袋鼠）都不是吃，不要拿来替 `eat_open`。完整动作表见 [`docs/repo-actions.md`](docs/repo-actions.md)。

旧的 `assets/naiwa_spritesheet@2x.png`、`explosion_spritesheet.png`、`audio/bgm.mp3` 等是 1.x 的素材，v2 不再使用，可以留着也可以删。

## 许可

仅供娱乐与学习。奶蛙形象版权归其权利人所有。
